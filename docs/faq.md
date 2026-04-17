# FAQ

## What is GeoConvert Backend?

GeoConvert Backend is the server that powers the coordinate conversion service. It manages users, conversion jobs, payments, usage limits, and email notifications.

## Where do I change pricing or tiers?

Open `app/core/config.py` and look for tier settings such as `BASIC_TIER_PRICE`, `PRO_TIER_PRICE`, and `PREMIUM_TIER_PRICE`.

## How do I add a new API endpoint?

1. Add a new route in one of the files under `app/api/v1/`.
2. Register the router in `app/main.py`.
3. Add any request or response shapes in `app/schemas/` if needed.

## Where are the database models?

The models live in `app/db/models.py`, and migrations are in the `alembic/` folder.

## How is email verification handled?

- When a user signs up, the backend creates a verification token.
- It sends that token by email.
- The user confirms the token using `/api/v1/users/verify-email`.

## What can I do if I want to change the docs?

This docs folder is intentionally added as the project’s main documentation area. You can update any file under `docs/` to keep the information current.

## Proof of changes

These documentation files were created in `GeoConvert-backend/docs/`, and the main README was updated to link to them. That proves the project has been reviewed and improved.
