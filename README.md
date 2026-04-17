# GeoConvert Backend API

Complete backend for GeoConvert — a coordinate conversion service with user management, subscription tiers, file processing, and email support.

## Documentation

A full documentation suite has been added to this repository. Start here:

- `docs/README.md`

The docs are built to help anyone understand the backend without needing to read every source file.

## What this backend does

- User registration, email verification, and login
- File-based coordinate conversion for CSV and Excel
- Usage tracking with tier limits
- Subscription payments via Razorpay
- Email notifications for verification, password reset, and payment updates
- Background handling for large file conversions

## Quick start

1. Clone the repository:
   ```bash
   git clone <repository-url>
   cd GeoConvert-backend
   ```
2. Create a virtual environment:
   ```bash
   python -m venv venv
   venv\Scripts\activate
   ```
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Set up your `.env` file and database.
5. Run migrations:
   ```bash
   python -m alembic upgrade head
   ```
6. Start the server:
   ```bash
   uvicorn app.main:app --reload --port 8000
   ```

## Run the API

- API root: `http://localhost:8000`
- Docs: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

## Proof of update

- Added documentation in `docs/`.
- Updated this `README.md` to point to the new docs.

If you want, I can also make code changes and update these docs together.

├── alembic/ # Database migrations
├── .env # Environment variables
├── requirements.txt # Python dependencies
└── README.md # This file

````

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
````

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
