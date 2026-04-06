"""
Monthly Usage Reset Script

Run this script on the 1st of each month to reset usage limits for all users.
Can be scheduled using:
- Windows Task Scheduler
- Linux cron job: 0 0 1 * * /path/to/python /path/to/reset_usage.py
- Cloud scheduler (AWS EventBridge, GCP Cloud Scheduler, etc.)
"""

import sys
import os
from datetime import datetime

# Add parent directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

from app.core.database import SessionLocal
from app.services.usage_service import reset_all_users_usage

def main():
    """Reset usage for all users."""
    print(f"[{datetime.now()}] Starting monthly usage reset...")

    db = SessionLocal()
    try:
        count = reset_all_users_usage(db)
        print(f"[{datetime.now()}] Successfully reset usage for {count} users")
        return 0
    except Exception as e:
        print(f"[{datetime.now()}] Error resetting usage: {str(e)}")
        return 1
    finally:
        db.close()

if __name__ == "__main__":
    exit(main())
