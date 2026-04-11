from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from app.db.models import User, UserUsage, UserTier
from app.core.config import settings

def get_tier_limit(tier: str) -> int:
    """Get the row limit for a given tier."""
    tier_limits = {
        UserTier.FREE.value: settings.FREE_TIER_LIMIT,
        UserTier.BASIC.value: settings.BASIC_TIER_LIMIT,
        UserTier.PRO.value: settings.PRO_TIER_LIMIT,
        UserTier.PREMIUM.value: settings.PREMIUM_TIER_LIMIT,
    }
    return tier_limits.get(tier, settings.FREE_TIER_LIMIT)

def initialize_user_usage(db: Session, user_id: int):
    """Initialize usage tracking for a new user."""
    usage = db.query(UserUsage).filter(UserUsage.user_id == user_id).first()
    if not usage:
        usage = UserUsage(
            user_id=user_id,
            rows_used_this_month=0,
            reset_date=get_next_reset_date()
        )
        db.add(usage)
        db.commit()
        db.refresh(usage)
    return usage

def get_next_reset_date() -> datetime:
    """Calculate the next monthly reset date (1st of next month)."""
    now = datetime.utcnow()
    if now.month == 12:
        return datetime(now.year + 1, 1, 1)
    else:
        return datetime(now.year, now.month + 1, 1)

def check_usage_limit(db: Session, user: User, rows_to_process: int) -> tuple[bool, str]:
    """
    Check if user can process the given number of rows.
    Returns (can_process, message)
    """
    # Initialize usage if not exists
    usage = initialize_user_usage(db, user.id)

    # Check if reset is needed
    if usage.reset_date and datetime.utcnow() >= usage.reset_date:
        reset_user_usage(db, user.id)
        usage = db.query(UserUsage).filter(UserUsage.user_id == user.id).first()

    # Get tier limit
    tier_limit = get_tier_limit(user.tier)

    # Unlimited tier
    if tier_limit == -1:
        return True, "Unlimited usage"

    # Check if adding rows would exceed limit
    new_total = usage.rows_used_this_month + rows_to_process
    if new_total > tier_limit:
        remaining = tier_limit - usage.rows_used_this_month
        return False, f"Usage limit exceeded. You have {remaining} rows remaining this month. Upgrade your plan for more capacity."

    return True, "Usage within limits"

def track_usage(db: Session, user_id: int, rows_processed: int):
    """Track the number of rows processed by a user."""
    usage = db.query(UserUsage).filter(UserUsage.user_id == user_id).first()
    if not usage:
        usage = initialize_user_usage(db, user_id)

    usage.rows_used_this_month += rows_processed
    usage.rows_used_total += rows_processed
    db.commit()
    db.refresh(usage)
    return usage

def reset_user_usage(db: Session, user_id: int):
    """Reset usage for a specific user."""
    usage = db.query(UserUsage).filter(UserUsage.user_id == user_id).first()
    if usage:
        usage.rows_used_this_month = 0
        usage.reset_date = get_next_reset_date()
        db.commit()

def reset_all_users_usage(db: Session):
    """Reset usage for all users (called by scheduler on 1st of each month)."""
    usages = db.query(UserUsage).all()
    next_reset = get_next_reset_date()

    for usage in usages:
        usage.rows_used_this_month = 0
        usage.reset_date = next_reset

    db.commit()
    return len(usages)

def get_usage_stats(db: Session, user: User) -> dict:
    """Get usage statistics for a user."""
    usage = db.query(UserUsage).filter(UserUsage.user_id == user.id).first()
    if not usage:
        usage = initialize_user_usage(db, user.id)

    tier_limit = get_tier_limit(user.tier)

    return {
        "rows_used_this_month": usage.rows_used_this_month,
        "rows_used_total": usage.rows_used_total,
        "tier_limit": tier_limit if tier_limit != -1 else "Unlimited",
        "remaining": tier_limit - usage.rows_used_this_month if tier_limit != -1 else "Unlimited",
        "reset_date": usage.reset_date.isoformat() if usage.reset_date else None,
        "tier": user.tier
    }
