# Architecture

This section explains how the backend is built, without getting too technical.

## Core structure

- `app/main.py` — starts the FastAPI application and connects the routers.
- `app/api/v1/` — contains the main API endpoints, grouped by feature.
- `app/core/` — holds shared settings, security helpers, database setup, and rate limiting.
- `app/db/` — stores the database models and schema definitions.
- `app/crud/` — contains simple database operations for users and other records.
- `app/schemas/` — defines the input and output shapes for API requests.
- `app/services/` — contains reusable services for email, file handling, usage tracking, and payments.
- `app/scripts/` — contains maintenance scripts such as the monthly usage reset.

## How requests flow

1. A client sends a request to a route like `/api/v1/convert/upload`.
2. The API layer validates the request and checks the user's token.
3. The services layer handles the work, such as transforming a file or sending an email.
4. The database stores users, conversion jobs, payment records, and usage totals.

## Conversion handling

- Small files are converted immediately and returned in the same request.
- Large files are accepted and processed in the background, with results cached briefly for download.
- The system tracks row usage to enforce tier limits.

## Payment handling

- Payment orders are created using Razorpay.
- Completed payments update the user tier and send confirmation emails.
- A webhook endpoint accepts notifications from Razorpay to keep records in sync.

## Why this matters

This codebase is designed so that the backend is mostly a service layer: it accepts requests, validates them, uses a few shared helpers, and keeps data in the database.
That makes it easy to add new routes, change how conversions work, or update membership tiers without changing everything at once.
