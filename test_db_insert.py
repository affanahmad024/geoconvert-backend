from app.core.database import SessionLocal
from app.crud.user import create_user
from app.schemas.user import UserCreate
from app.db.models import User
import sys

def test_create_user():
    db = SessionLocal()
    try:
        user_in = UserCreate(
            email="debug_user@example.com",
            password="password",
            full_name="Debug User"
        )
        print("Attempting to create user...")
        user = create_user(db, user_in)
        print(f"User created: {user.id} - {user.email}")
    except Exception as e:
        print(f"Error creating user: {e}")
        import traceback
        traceback.print_exc()
    finally:
        db.close()

if __name__ == "__main__":
    test_create_user()
