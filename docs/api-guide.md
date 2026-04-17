# API Guide

The backend exposes a clean API for authentication, user management, conversion jobs, and payment processing.

## Main API groups

### Authentication

- `POST /api/v1/auth/login` — login with email and password
- `GET /api/v1/auth/google/login` — begin Google sign-in
- `GET /api/v1/auth/google/callback` — complete Google sign-in

### Users

- `POST /api/v1/users/` — register a new user
- `POST /api/v1/users/verify-email?token=...` — verify email
- `POST /api/v1/users/resend-verification` — resend email verification
- `POST /api/v1/users/request-password-reset` — request password reset
- `POST /api/v1/users/reset-password` — reset password with token
- `GET /api/v1/users/me` — fetch current user profile
- `POST /api/v1/users/me/change-password` — change password
- `PATCH /api/v1/users/me` — update profile fields like name or company

### Conversion

- `POST /api/v1/convert/upload` — upload a CSV or Excel file and convert coordinates
- `GET /api/v1/convert/history` — view recent conversion jobs
- `GET /api/v1/convert/{job_id}/download` — download completed result file
- `GET /api/v1/convert/usage` — check current usage and monthly limits
- `GET /api/v1/convert/crs?q=search` — search supported coordinate systems

### Payment

- `GET /api/v1/payment/config` — read available tiers and Razorpay settings
- `POST /api/v1/payment/create-order` — start a Razorpay payment order
- `POST /api/v1/payment/verify-payment` — verify payment and activate a tier
- `POST /api/v1/payment/webhook` — receive Razorpay webhook events
- `GET /api/v1/payment/history` — get user payment records

## Typical workflow

1. Register a user and verify the email.
2. Log in to get a bearer token.
3. Upload a file to convert coordinates.
4. If needed, choose a subscription tier and pay.
5. Track usage and download converted results.

## Notes

- The server uses JWT bearer tokens for protected routes.
- File uploads are limited to CSV and Excel formats.
- Free-tier users are limited to a monthly row quota; paid tiers increase that quota.
