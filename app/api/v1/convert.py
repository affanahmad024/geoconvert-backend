import io
import threading
from datetime import datetime, timedelta

import pandas as pd
from fastapi import UploadFile, File, APIRouter, Depends, HTTPException, BackgroundTasks, Request
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.api import deps
from app.core.config import settings
from app.core.limiter import limiter
from app.db.models import User, ConversionJob, JobStatus
from app.schemas.job import Job
from app.services.file_service import process_file
from app.services.usage_service import check_usage_limit, track_usage

ALLOWED_CONTENT_TYPES = {
    "text/csv",
    "text/plain",
    "application/csv",
    "application/vnd.ms-excel",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "application/octet-stream",  # generic fallback some clients send
}

router = APIRouter()

# ---------------------------------------------------------------------------
# In-memory result cache (large file jobs only)
# ---------------------------------------------------------------------------
_result_cache: dict = {}
_cache_lock = threading.Lock()


def _store_result(job_id: int, data: bytes, filename: str):
    with _cache_lock:
        _result_cache[job_id] = {
            "data": data,
            "filename": filename,
            "expires_at": datetime.utcnow() + timedelta(minutes=settings.RESULT_CACHE_TTL_MINUTES),
        }
    _cleanup_cache()


def _get_result(job_id: int):
    with _cache_lock:
        entry = _result_cache.get(job_id)
        if entry and entry["expires_at"] > datetime.utcnow():
            return entry
        return None


def _purge_result(job_id: int):
    with _cache_lock:
        _result_cache.pop(job_id, None)


def _cleanup_cache():
    now = datetime.utcnow()
    with _cache_lock:
        expired = [k for k, v in list(_result_cache.items()) if v["expires_at"] <= now]
        for k in expired:
            del _result_cache[k]


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _df_to_bytes(df: pd.DataFrame, filename: str) -> bytes:
    buf = io.BytesIO()
    if filename.endswith('.csv'):
        df.to_csv(buf, index=False)
    else:
        df.to_excel(buf, index=False)
    return buf.getvalue()


def _media_type(filename: str) -> str:
    if filename.endswith('.csv'):
        return "text/csv"
    return "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


# ---------------------------------------------------------------------------
# Background task for large files
# ---------------------------------------------------------------------------

def _process_large_file_bg(
    job_id: int,
    file_bytes: bytes,
    filename: str,
    x_col: str,
    y_col: str,
    source_crs: str,
    target_crs: str,
    user_id: int,
):
    from app.core.database import SessionLocal
    db = SessionLocal()
    job = None
    try:
        job = db.query(ConversionJob).filter(ConversionJob.id == job_id).first()
        job.status = JobStatus.PROCESSING
        db.commit()

        df = process_file(file_bytes, filename, x_col, y_col, source_crs, target_crs)
        _store_result(job_id, _df_to_bytes(df, filename), f"converted_{filename}")

        job.status = JobStatus.COMPLETED
        job.row_count = len(df)
        db.commit()

        track_usage(db, user_id, len(df))
        db.commit()
    except Exception as e:
        if job:
            job.status = JobStatus.FAILED
            job.error_message = str(e)
            db.commit()
    finally:
        db.close()


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@router.post("/upload")
@limiter.limit("30/minute")
async def upload_file(
    request: Request,
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    source_crs: str = "4326",
    target_crs: str = "3857",
    x_col: str = "Longitude",
    y_col: str = "Latitude",
    db: Session = Depends(deps.get_db),
    current_user: User = Depends(deps.get_verified_user),
):
    # Extension check
    if not file.filename.endswith(('.csv', '.xlsx', '.xls')):
        raise HTTPException(status_code=400, detail="Invalid file format. Only CSV and Excel are supported.")

    # MIME type check
    if file.content_type and file.content_type not in ALLOWED_CONTENT_TYPES:
        raise HTTPException(status_code=400, detail=f"Invalid content type: {file.content_type}")

    file_bytes = await file.read()

    # File size check
    max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    if len(file_bytes) > max_bytes:
        raise HTTPException(status_code=413, detail=f"File too large. Maximum size is {settings.MAX_UPLOAD_SIZE_MB}MB.")

    # Parse once to count rows (no disk write)
    try:
        buf = io.BytesIO(file_bytes)
        df_check = pd.read_csv(buf) if file.filename.endswith('.csv') else pd.read_excel(buf)
        row_count = len(df_check)
        del df_check
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to read file: {str(e)}")

    can_process, message = check_usage_limit(db, current_user, row_count)
    if not can_process:
        raise HTTPException(status_code=403, detail=message)

    if row_count <= settings.SMALL_FILE_THRESHOLD:
        # ── Small file: process inline, stream result back immediately ──
        try:
            df = process_file(file_bytes, file.filename, x_col, y_col, source_crs, target_crs)
        except ValueError as e:
            raise HTTPException(status_code=400, detail=str(e))
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Processing failed: {str(e)}")

        job = ConversionJob(
            user_id=current_user.id,
            file_name=file.filename,
            source_crs=source_crs,
            target_crs=target_crs,
            status=JobStatus.COMPLETED,
            row_count=len(df),
        )
        db.add(job)
        track_usage(db, current_user.id, len(df))
        db.commit()

        return StreamingResponse(
            io.BytesIO(_df_to_bytes(df, file.filename)),
            media_type=_media_type(file.filename),
            headers={"Content-Disposition": f"attachment; filename=converted_{file.filename}"},
        )

    else:
        # ── Large file: queue background task, return job_id ──
        job = ConversionJob(
            user_id=current_user.id,
            file_name=file.filename,
            source_crs=source_crs,
            target_crs=target_crs,
            status=JobStatus.PENDING,
            row_count=row_count,
        )
        db.add(job)
        db.commit()
        db.refresh(job)

        background_tasks.add_task(
            _process_large_file_bg,
            job_id=job.id,
            file_bytes=file_bytes,
            filename=file.filename,
            x_col=x_col,
            y_col=y_col,
            source_crs=source_crs,
            target_crs=target_crs,
            user_id=current_user.id,
        )

        return {
            "job_id": job.id,
            "status": "processing",
            "row_count": row_count,
            "message": f"Large file queued. Poll /status/{job.id} for progress, then GET /{job.id}/download when ready.",
        }


@router.get("/history", response_model=list[Job])
def get_conversion_history(
    skip: int = 0,
    limit: int = 20,
    db: Session = Depends(deps.get_db),
    current_user: User = Depends(deps.get_verified_user),
):
    return (
        db.query(ConversionJob)
        .filter(ConversionJob.user_id == current_user.id)
        .order_by(ConversionJob.created_at.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )


@router.get("/usage")
def get_usage_statistics(
    db: Session = Depends(deps.get_db),
    current_user: User = Depends(deps.get_verified_user),
):
    from app.services.usage_service import get_usage_stats
    return get_usage_stats(db, current_user)


@router.get("/crs")
def search_crs(q: str = ""):
    from pyproj.database import query_crs_info
    from pyproj.enums import PJType

    if not q or len(q.strip()) < 2:
        return []

    try:
        pj_types = [PJType.PROJECTED_CRS, PJType.GEOGRAPHIC_2D_CRS]
        all_results = []
        for pj_type in pj_types:
            all_results.extend(query_crs_info(auth_name="EPSG", pj_types=[pj_type]))

        q_lower = q.strip().lower()

        def matches(r):
            code = str(r.code or "").lower()
            name = str(r.name or "").lower()
            authority = getattr(r, "auth_name", "EPSG")
            full_code = f"{authority}:{code}".lower() if code else code
            return q_lower in code or q_lower in name or q_lower in full_code

        def get_crs_type(r):
            if hasattr(r, "type"):
                return r.type
            if hasattr(r, "type_"):
                return r.type_
            return None

        filtered = [r for r in all_results if matches(r)]

        return [
            {
                "code": r.code,
                "name": r.name or "Unknown",
                "area": r.area_of_use.name if r.area_of_use else "Unknown",
                "type": str(get_crs_type(r)).split('.')[-1],
                "unit": "meters" if get_crs_type(r) == PJType.PROJECTED_CRS else "degrees",
            }
            for r in filtered[:20]
        ]
    except Exception as e:
        print(f"Error searching CRS: {e}")
        raise HTTPException(status_code=500, detail="Unable to search CRS at this time.")


@router.get("/status/{job_id}")
def get_job_status(
    job_id: int,
    db: Session = Depends(deps.get_db),
    current_user: User = Depends(deps.get_verified_user),
):
    job = db.query(ConversionJob).filter(
        ConversionJob.id == job_id,
        ConversionJob.user_id == current_user.id,
    ).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    return {
        "job_id": job.id,
        "status": job.status,
        "row_count": job.row_count,
        "file_name": job.file_name,
        "created_at": job.created_at,
        "error_message": job.error_message,
        "download_ready": _get_result(job_id) is not None,
    }


@router.get("/{job_id}/download")
def download_result(
    job_id: int,
    db: Session = Depends(deps.get_db),
    current_user: User = Depends(deps.get_verified_user),
):
    job = db.query(ConversionJob).filter(
        ConversionJob.id == job_id,
        ConversionJob.user_id == current_user.id,
    ).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    if job.status != JobStatus.COMPLETED:
        raise HTTPException(status_code=400, detail="Job not completed yet")

    result = _get_result(job_id)
    if not result:
        raise HTTPException(
            status_code=404,
            detail=f"Result expired ({settings.RESULT_CACHE_TTL_MINUTES} min window) or already downloaded. Please re-upload.",
        )

    _purge_result(job_id)
    return StreamingResponse(
        io.BytesIO(result["data"]),
        media_type=_media_type(result["filename"]),
        headers={"Content-Disposition": f"attachment; filename={result['filename']}"},
    )
