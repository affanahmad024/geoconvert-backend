# Getting Started

This guide explains how to run the GeoConvert backend on your machine.

## Requirements

- Python 3.10 or newer
- PostgreSQL database
- A Python virtual environment
- Razorpay account for payments (optional for local testing)
- Mailjet account for email sending (optional for local testing)

## Quick Setup

1. Open a terminal in `GeoConvert-backend`
2. Create and activate a virtual environment:
   ```bash
   python -m venv venv
   venv\Scripts\activate
   ```
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Create a PostgreSQL database, for example:
   ```bash
   createdb geoconvert
   ```

## Configuration

Copy or create an `.env` file in the project root. Add the main settings:

```env
PROJECT_NAME=GeoConvert
API_V1_STR=/api/v1
SECRET_KEY=change-this-to-a-secure-value
ACCESS_TOKEN_EXPIRE_MINUTES=10080

POSTGRES_SERVER=localhost
POSTGRES_USER=postgres
POSTGRES_PASSWORD=your_password
POSTGRES_DB=geoconvert

BACKEND_CORS_ORIGINS=["http://localhost:5173"]

RAZORPAY_KEY_ID=your_key_id
RAZORPAY_KEY_SECRET=your_key_secret
RAZORPAY_WEBHOOK_SECRET=your_webhook_secret

MAILJET_API_KEY=your_mailjet_api_key
MAILJET_SECRET_KEY=your_mailjet_secret_key
MAILJET_FROM_EMAIL=noreply@geoconvert.com
MAILJET_FROM_NAME=GeoConvert

FRONTEND_URL=http://localhost:5173
```

## Run migrations

The backend uses Alembic for database migrations.

```bash
python -m alembic upgrade head
```

## Start the server

Use Uvicorn to run the FastAPI app:

```bash
uvicorn app.main:app --reload --port 8000
```

Open the service in your browser:

- API root: `http://localhost:8000`
- Swagger docs: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

## Notes

- If you do not have Razorpay or Mailjet credentials yet, the app will still run for most paths, but payment and email flows may require working keys.
- For development, you can use a local SMTP test service or skip email validation by disabling email-related settings.
