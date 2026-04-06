# GeoConvert Backend API

Complete backend for GeoConvert - A coordinate transformation service with user management, payment processing, and usage tracking.

## Features

- ✅ **User Authentication** - JWT-based authentication with email verification
- ✅ **Coordinate Conversion** - Transform coordinates between different CRS systems
- ✅ **Usage Tracking** - Tier-based usage limits with monthly resets
- ✅ **Payment Integration** - Razorpay payment gateway for subscriptions
- ✅ **Email Service** - Mailjet integration for verification & notifications
- ✅ **Batch Processing** - CSV/Excel file upload and conversion
- ✅ **Payment History** - Track all user transactions
- ✅ **Password Reset** - Secure token-based password recovery

## Prerequisites

- Python 3.10+
- PostgreSQL database
- Razorpay account (for payments)
- Mailjet account (for emails)

## Installation

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd GeoConvert-backend
   ```

2. **Create virtual environment**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

## Configuration

### 1. Database Setup

Create a PostgreSQL database:
```bash
createdb geoconvert
```

### 2. Environment Variables

Update `.env` file with your credentials:

```env
# Project Settings
PROJECT_NAME=GeoConvert
API_V1_STR=/api/v1
SECRET_KEY=your_secure_secret_key_here_min_32_chars
ACCESS_TOKEN_EXPIRE_MINUTES=10080  # 7 days

# Database
POSTGRES_SERVER=localhost
POSTGRES_USER=postgres
POSTGRES_PASSWORD=your_password
POSTGRES_DB=geoconvert

# CORS (add your frontend URLs)
BACKEND_CORS_ORIGINS=["http://localhost:5173","http://localhost:3000"]

# Razorpay Payment Gateway
RAZORPAY_KEY_ID=your_razorpay_key_id
RAZORPAY_KEY_SECRET=your_razorpay_key_secret
RAZORPAY_WEBHOOK_SECRET=your_webhook_secret

# Email Service (Mailjet)
MAILJET_API_KEY=your_mailjet_api_key
MAILJET_SECRET_KEY=your_mailjet_secret_key
MAILJET_FROM_EMAIL=noreply@geoconvert.com
MAILJET_FROM_NAME=GeoConvert

# Frontend URL (for email links)
FRONTEND_URL=http://localhost:5173
```

**Important:** Replace all placeholder values with your actual credentials!

### 3. Database Migration

Run Alembic migrations to create database tables:

```bash
# Generate migration
python -m alembic revision --autogenerate -m "Add all models"

# Apply migration
python -m alembic upgrade head
```

## Running the Server

### Development Mode
```bash
uvicorn app.main:app --reload --port 8000
```

### Production Mode
```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4
```

The API will be available at:
- API: http://localhost:8000
- Interactive docs: http://localhost:8000/docs
- Alternative docs: http://localhost:8000/redoc

## API Endpoints

### Authentication (`/api/v1/auth`)
- `POST /login` - Login with email and password

### Users (`/api/v1/users`)
- `POST /` - Register new user (sends verification email)
- `GET /me` - Get current user profile
- `POST /verify-email?token=xxx` - Verify email address
- `POST /resend-verification` - Resend verification email
- `POST /request-password-reset` - Request password reset
- `POST /reset-password` - Reset password with token

### Conversion (`/api/v1/convert`)
- `POST /upload` - Upload and convert coordinate file
- `GET /history` - Get conversion history
- `GET /{job_id}/download` - Download converted file
- `GET /usage` - Get usage statistics
- `GET /crs?q=search` - Search for CRS systems

### Payment (`/api/v1/payment`)
- `GET /config` - Get payment configuration
- `POST /create-order` - Create Razorpay order
- `POST /verify-payment` - Verify payment and upgrade tier
- `POST /webhook` - Razorpay webhook handler
- `GET /history` - Get payment history

## Usage Limits

| Tier | Rows/Month | Price (INR) |
|------|------------|-------------|
| FREE | 500 | ₹0 |
| BASIC | 10,000 | ₹299/month |
| PRO | 100,000 | ₹999/month |
| PREMIUM | Unlimited | ₹2,999/month |

## Scheduled Tasks

### Monthly Usage Reset

Run this script on the 1st of each month to reset usage limits:

```bash
python app/scripts/reset_usage.py
```

**Cron Job Setup (Linux):**
```bash
0 0 1 * * /path/to/venv/bin/python /path/to/GeoConvert-backend/app/scripts/reset_usage.py
```

**Windows Task Scheduler:**
- Create a task that runs `python app/scripts/reset_usage.py`
- Schedule: Monthly, on day 1 at 00:00

## Project Structure

```
GeoConvert-backend/
├── app/
│   ├── api/
│   │   ├── v1/
│   │   │   ├── auth.py         # Authentication endpoints
│   │   │   ├── users.py        # User management
│   │   │   ├── convert.py      # Conversion endpoints
│   │   │   └── payment.py      # Payment endpoints
│   │   └── deps.py             # Dependencies
│   ├── core/
│   │   ├── config.py           # Configuration
│   │   ├── security.py         # Password hashing, JWT
│   │   └── database.py         # Database connection
│   ├── crud/
│   │   └── user.py             # User CRUD operations
│   ├── db/
│   │   └── models.py           # SQLAlchemy models
│   ├── schemas/                # Pydantic schemas
│   ├── services/
│   │   ├── email_service.py    # Email sending
│   │   ├── usage_service.py    # Usage tracking
│   │   ├── file_service.py     # File processing
│   │   └── transform_service.py # Coordinate transformation
│   ├── scripts/
│   │   └── reset_usage.py      # Monthly reset script
│   └── main.py                 # FastAPI application
├── alembic/                    # Database migrations
├── .env                        # Environment variables
├── requirements.txt            # Python dependencies
└── README.md                   # This file
```

## Testing

Access the interactive API documentation at http://localhost:8000/docs to test all endpoints.

### Example: Register and Login

1. **Register a new user:**
   ```bash
   curl -X POST "http://localhost:8000/api/v1/users/" \
     -H "Content-Type: application/json" \
     -d '{
       "email": "user@example.com",
       "password": "securepassword",
       "full_name": "John Doe"
     }'
   ```

2. **Verify email** (check email for token)

3. **Login:**
   ```bash
   curl -X POST "http://localhost:8000/api/v1/auth/login" \
     -H "Content-Type: application/x-www-form-urlencoded" \
     -d "username=user@example.com&password=securepassword"
   ```

## Troubleshooting

### Database Connection Issues
- Ensure PostgreSQL is running
- Check credentials in `.env`
- Verify database exists: `psql -l`

### Email Not Sending
- Verify Mailjet credentials in `.env`
- Check Mailjet dashboard for errors
- Ensure sender email is verified in Mailjet

### Payment Issues
- Ensure Razorpay is in test mode during development
- Check webhook URL is configured in Razorpay dashboard
- Verify webhook secret matches `.env`

## Security Notes

- Change `SECRET_KEY` in `.env` to a secure random string
- Never commit `.env` file to version control
- Use HTTPS in production
- Keep dependencies updated
- Enable CORS only for trusted domains

## License

[Your License Here]

## Support

For issues and questions, please open an issue on GitHub.
