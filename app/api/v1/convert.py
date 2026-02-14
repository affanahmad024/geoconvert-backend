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
    db: Session = Depends(deps.get_db),
    current_user: User = Depends(deps.get_current_user),
):
    # Validate file type
    if not file.filename.endswith(('.csv', '.xlsx', '.xls')):
        raise HTTPException(status_code=400, detail="Invalid file format. Only CSV and Excel are supported.")
    
    # Create job entry
    job = ConversionJob(
        user_id=current_user.id,
        file_name=file.filename,
        source_crs=source_crs,
        target_crs=target_crs,
        status=JobStatus.PENDING,
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    
    
    # Save file
    timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
    safe_filename = f"{job.id}_{timestamp}_{file.filename}"
    file_path = os.path.join(settings.UPLOAD_DIR, safe_filename)
    
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    
    job.file_path = file_path
    job.status = JobStatus.PROCESSING
    db.commit()
    
    # Process immediately (for MVP)
    try:
        # TODO: Get column names from request or auto-detect
        # For now, defaulting to X/Y or Longitude/Latitude if found, else error
        # In a real app, we'd inspect the file first and ask user to map columns
        # effectively doing the parsing in a separate step or validating here.
        # Assuming defaults for now.
        from app.services.file_service import process_file
        
        # This is a simplification. In the real app, we need to know the column names.
        # We can try to guess them or require them in the upload form.
        # Let's assume they are passed in the form data or we use defaults.
        x_col = "Longitude" # Default
        y_col = "Latitude"  # Default
        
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
        # job.success_count = success # If we add this field
        # job.error_count = error     # If we add this field
        db.commit()
        
    except Exception as e:
        job.status = JobStatus.FAILED
        job.error_message = str(e)
        db.commit()
    
    return job

@router.get("/history", response_model=list[Job])
def get_conversion_history(
    skip: int = 0,
    limit: int = 20,
    db: Session = Depends(deps.get_db),
    current_user: User = Depends(deps.get_current_user),
):
    jobs = db.query(ConversionJob).filter(ConversionJob.user_id == current_user.id).order_by(ConversionJob.created_at.desc()).offset(skip).limit(limit).all()
    return jobs

@router.get("/{job_id}/download")
def download_conversion_result(
    job_id: int,
    db: Session = Depends(deps.get_db),
    current_user: User = Depends(deps.get_current_user),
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

