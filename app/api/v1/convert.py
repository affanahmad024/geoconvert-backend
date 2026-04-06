import shutil
import os
from datetime import datetime
from fastapi import UploadFile, File, APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.api import deps
from app.core.config import settings
from app.db.models import User, ConversionJob, JobStatus
from app.schemas.job import JobCreate, Job

router = APIRouter()

@router.post("/upload", response_model=Job)
def upload_file(
    file: UploadFile = File(...),
    source_crs: str = "4326",
    target_crs: str = "3857",
    x_col: str = "Longitude",
    y_col: str = "Latitude",
    db: Session = Depends(deps.get_db),
    current_user: User = Depends(deps.get_verified_user),
):
    # Validate file type
    if not file.filename.endswith(('.csv', '.xlsx', '.xls')):
        raise HTTPException(status_code=400, detail="Invalid file format. Only CSV and Excel are supported.")

    # Save file temporarily to check row count
    timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
    temp_filename = f"temp_{timestamp}_{file.filename}"
    temp_file_path = os.path.join(settings.UPLOAD_DIR, temp_filename)

    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    with open(temp_file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    # Check file row count
    try:
        import pandas as pd
        if temp_file_path.endswith('.csv'):
            df_check = pd.read_csv(temp_file_path)
        else:
            df_check = pd.read_excel(temp_file_path)
        row_count = len(df_check)
    except Exception as e:
        if os.path.exists(temp_file_path):
            os.remove(temp_file_path)
        raise HTTPException(status_code=400, detail=f"Failed to read file: {str(e)}")

    # Check usage limits
    from app.services.usage_service import check_usage_limit
    can_process, message = check_usage_limit(db, current_user, row_count)

    if not can_process:
        if os.path.exists(temp_file_path):
            os.remove(temp_file_path)
        raise HTTPException(status_code=403, detail=message)

    # Create job entry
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

    # Rename temp file to final filename
    safe_filename = f"{job.id}_{timestamp}_{file.filename}"
    file_path = os.path.join(settings.UPLOAD_DIR, safe_filename)
    os.rename(temp_file_path, file_path)

    job.file_path = file_path
    job.status = JobStatus.PROCESSING
    db.commit()

    # Process immediately (for MVP)
    preview_data = []
    try:
        from app.services.file_service import process_file

        df, success, error = process_file(file_path, x_col, y_col, source_crs, target_crs)

        # Save result
        result_filename = f"converted_{safe_filename}"
        result_path = os.path.join(settings.PROCESSED_DIR, result_filename)
        os.makedirs(settings.PROCESSED_DIR, exist_ok=True)

        if file_path.endswith('.csv'):
            df.to_csv(result_path, index=False)
        else:
            df.to_excel(result_path, index=False)

        job.result_path = result_path
        job.status = JobStatus.COMPLETED
        job.row_count = len(df)
        db.commit()

        # Track usage after successful processing
        from app.services.usage_service import track_usage
        track_usage(db, current_user.id, len(df))

        # Generate preview data
        preview_df = df.head(50).fillna("") # Get first 50 rows, handle NaNs
        preview_data = preview_df.to_dict(orient="records")

    except Exception as e:
        job.status = JobStatus.FAILED
        job.error_message = str(e)
        db.commit()

    # Convert SQLAlchemy model to Pydantic schema and attach preview_data
    job_response = Job.from_orm(job)
    job_response.preview_data = preview_data
    return job_response

@router.get("/history", response_model=list[Job])
def get_conversion_history(
    skip: int = 0,
    limit: int = 20,
    db: Session = Depends(deps.get_db),
    current_user: User = Depends(deps.get_verified_user),
):
    jobs = db.query(ConversionJob).filter(ConversionJob.user_id == current_user.id).order_by(ConversionJob.created_at.desc()).offset(skip).limit(limit).all()
    return jobs

@router.get("/{job_id}/download")
def download_conversion_result(
    job_id: int,
    db: Session = Depends(deps.get_db),
    current_user: User = Depends(deps.get_verified_user),
):
    job = db.query(ConversionJob).filter(ConversionJob.id == job_id, ConversionJob.user_id == current_user.id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    
    if job.status != JobStatus.COMPLETED:
        raise HTTPException(status_code=400, detail="Job not completed")
        
    if not job.result_path or not os.path.exists(job.result_path):
        raise HTTPException(status_code=404, detail="Result file not found")
    
    from fastapi.responses import FileResponse
    return FileResponse(job.result_path, filename=os.path.basename(job.result_path))

@router.get("/usage")
def get_usage_statistics(
    db: Session = Depends(deps.get_db),
    current_user: User = Depends(deps.get_verified_user),
):
    """Get current user's usage statistics."""
    from app.services.usage_service import get_usage_stats
    return get_usage_stats(db, current_user)

@router.get("/crs")
def search_crs(q: str = ""):
    """Search for Coordinate Reference Systems (CRS) using pyproj."""
    import pyproj

    # This is a basic implementation. pyproj 3.0+ has a query capabilty but it relies on PROJ database location.
    # Alternatively, we can use a hardcoded list or query pyproj.database.

    # For robust search, we use pyproj.database.query_crs_info
    from pyproj.database import query_crs_info
    from pyproj.enums import PJType

    if not q:
        return []

    try:
        # Search for projected and geographic CRS
        results_proj = query_crs_info(database=None, auth_name="EPSG", pj_types=[PJType.PROJECTED_CRS], keywords=q)
        results_geo = query_crs_info(database=None, auth_name="EPSG", pj_types=[PJType.GEOGRAPHIC_2D_CRS], keywords=q)

        combined = list(results_proj) + list(results_geo)

        # Limit results
        combined = combined[:20]

        formated_results = []
        for res in combined:
            formated_results.append({
                "code": res.code,
                "name": res.name,
                "area": res.area_of_use.name if res.area_of_use else "Unknown",
                "type": str(res.type).split('.')[-1], # e.g. PROJECTED_CRS -> PROJECTED_CRS
                "unit": "meters" if res.type == PJType.PROJECTED_CRS else "degrees" # Simplified assumption
            })

        return formated_results
    except Exception as e:
        print(f"Error searching CRS: {e}")
        return []
