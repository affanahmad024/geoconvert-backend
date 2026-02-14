from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, Enum, Float
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import enum
from app.core.database import Base

class UserTier(str, enum.Enum):
    FREE = "free"
    BASIC = "basic"
    PRO = "pro"
    PREMIUM = "premium"

class JobStatus(str, enum.Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    full_name = Column(String)
    company = Column(String)
    tier = Column(String, default=UserTier.FREE.value) # Using String to avoid enum issues for simplicity, but could use Enum type
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    usage = relationship("UserUsage", back_populates="user", uselist=False)
    jobs = relationship("ConversionJob", back_populates="user")

class UserUsage(Base):
    __tablename__ = "user_usage"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    rows_used_this_month = Column(Integer, default=0)
    reset_date = Column(DateTime)
    
    user = relationship("User", back_populates="usage")

class ConversionJob(Base):
    __tablename__ = "conversion_jobs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    file_name = Column(String)
    source_crs = Column(String)
    target_crs = Column(String)
    row_count = Column(Integer, default=0)
    status = Column(String, default=JobStatus.PENDING)
    file_path = Column(String) # Path to original upload
    result_path = Column(String) # Path to processed file
    error_message = Column(String, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    user = relationship("User", back_populates="jobs")
