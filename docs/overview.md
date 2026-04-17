# Overview

GeoConvert backend is the server-side part of a coordinate transformation service. It handles user accounts, file uploads, coordinate conversions, payment-based subscription tiers, and email communication.

## What this service does

- Lets users sign up and verify their email
- Allows users to log in and manage their profile
- Converts coordinate files (CSV and Excel) from one coordinate system to another
- Tracks usage and limits based on subscription tier
- Accepts payments through Razorpay to upgrade user access
- Sends email notifications for verification, welcome messages, password reset, and payment confirmations

## Who should read this

- Developers who want to run GeoConvert locally
- Product people who need to understand what the backend supports
- Anyone who wants to know where to change pricing, tiers, or file handling

## What it is not

- It is not the frontend app. The frontend is in a separate folder.
- It is not a map visualization service. It only converts coordinate data.
- It is not a full CRM system; it focuses on user billing, usage, and conversion jobs.
