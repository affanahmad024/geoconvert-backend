from mailjet_rest import Client
from app.core.config import settings
import logging

logger = logging.getLogger(__name__)

# Initialize Mailjet client
mailjet = Client(auth=(settings.MAILJET_API_KEY, settings.MAILJET_SECRET_KEY), version='v3.1')

def send_email(to_email: str, to_name: str, subject: str, html_content: str, text_content: str = ""):
    """
    Send an email using Mailjet

    Args:
        to_email: Recipient email address
        to_name: Recipient name
        subject: Email subject
        html_content: HTML body of the email
        text_content: Plain text version (optional)
    """
    try:
        data = {
            'Messages': [
                {
                    "From": {
                        "Email": settings.MAILJET_FROM_EMAIL,
                        "Name": settings.MAILJET_FROM_NAME
                    },
                    "To": [
                        {
                            "Email": to_email,
                            "Name": to_name
                        }
                    ],
                    "Subject": subject,
                    "TextPart": text_content or subject,
                    "HTMLPart": html_content
                }
            ]
        }

        result = mailjet.send.create(data=data)

        if result.status_code == 200:
            logger.info(f"Email sent successfully to {to_email}")
            return True
        else:
            logger.error(f"Failed to send email: {result.status_code} - {result.json()}")
            return False

    except Exception as e:
        logger.error(f"Error sending email: {str(e)}")
        return False

def send_verification_email(to_email: str, to_name: str, verification_token: str):
    """Send email verification link"""
    verification_link = f"{settings.FRONTEND_URL}/verify-email?token={verification_token}"

    subject = "Verify Your Email - GeoConvert"
    html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width,initial-scale=1.0">
  <title>Verify Your Email</title>
  <style>@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');</style>
</head>
<body style="margin:0;padding:0;background-color:#0f172a;font-family:'Inter',Arial,sans-serif;">
  <table width="100%" cellpadding="0" cellspacing="0" style="background-color:#0f172a;padding:40px 20px;">
    <tr><td align="center">
      <table width="100%" cellpadding="0" cellspacing="0" style="max-width:580px;">

        <!-- Header -->
        <tr><td style="background:linear-gradient(135deg,#4f46e5 0%,#6366f1 60%,#06b6d4 100%);border-radius:16px 16px 0 0;padding:36px 40px;text-align:center;">
          <div style="display:inline-block;background:rgba(255,255,255,0.15);border-radius:14px;padding:10px 14px;font-size:26px;margin-bottom:14px;">🌍</div>
          <h1 style="margin:0;color:#ffffff;font-size:22px;font-weight:700;letter-spacing:-0.3px;">GeoConvert</h1>
          <p style="margin:6px 0 0;color:rgba(255,255,255,0.7);font-size:13px;">Coordinate System Conversion</p>
        </td></tr>

        <!-- Body -->
        <tr><td style="background:#1e293b;padding:40px;border:1px solid rgba(99,102,241,0.2);border-top:none;border-radius:0 0 16px 16px;">

          <div style="text-align:center;margin-bottom:24px;">
            <div style="display:inline-block;background:rgba(99,102,241,0.1);border:1px solid rgba(99,102,241,0.25);border-radius:50%;width:60px;height:60px;line-height:60px;font-size:26px;">✉️</div>
          </div>

          <h2 style="margin:0 0 10px;color:#f1f5f9;font-size:20px;font-weight:700;text-align:center;">Verify your email address</h2>
          <p style="margin:0 0 28px;color:#94a3b8;font-size:15px;text-align:center;line-height:1.6;">
            Hi <span style="color:#e2e8f0;font-weight:600;">{to_name}</span>, thanks for signing up!<br>
            Click the button below to activate your account.
          </p>

          <div style="text-align:center;margin:28px 0;">
            <a href="{verification_link}"
               style="display:inline-block;padding:14px 36px;background:linear-gradient(135deg,#6366f1,#4f46e5);color:#ffffff;text-decoration:none;border-radius:12px;font-size:15px;font-weight:600;letter-spacing:0.2px;box-shadow:0 4px 20px rgba(99,102,241,0.4);">
              Verify Email Address
            </a>
          </div>

          <div style="border-top:1px solid rgba(99,102,241,0.12);margin:28px 0;"></div>

          <p style="margin:0 0 8px;color:#64748b;font-size:13px;text-align:center;">Or copy and paste this link in your browser:</p>
          <p style="margin:0 0 28px;word-break:break-all;text-align:center;font-size:12px;">
            <a href="{verification_link}" style="color:#818cf8;text-decoration:none;">{verification_link}</a>
          </p>

          <div style="background:rgba(99,102,241,0.07);border:1px solid rgba(99,102,241,0.15);border-radius:10px;padding:16px 20px;">
            <p style="margin:0;color:#94a3b8;font-size:13px;text-align:center;line-height:1.6;">
              ⏱ This link expires in <strong style="color:#e2e8f0;">24 hours</strong>.<br>
              If you didn't create an account, you can safely ignore this email.
            </p>
          </div>

        </td></tr>

        <!-- Footer -->
        <tr><td style="padding:24px 40px;text-align:center;">
          <p style="margin:0 0 6px;color:#475569;font-size:12px;">© 2026 GeoConvert. All rights reserved.</p>
          <p style="margin:0;color:#334155;font-size:12px;">Need help? <a href="mailto:support@geoconvert.com" style="color:#6366f1;text-decoration:none;">support@geoconvert.com</a></p>
        </td></tr>

      </table>
    </td></tr>
  </table>
</body>
</html>"""

    text_content = f"""Welcome to GeoConvert!

Hello {to_name},

Thank you for signing up. Please verify your email address by clicking the link below:
{verification_link}

This link will expire in 24 hours.

If you didn't create an account, you can safely ignore this email.
"""

    return send_email(to_email, to_name, subject, html_content, text_content)

def send_password_reset_email(to_email: str, to_name: str, reset_token: str):
    """Send password reset link"""
    reset_link = f"{settings.FRONTEND_URL}/reset-password?token={reset_token}"

    subject = "Reset Your Password - GeoConvert"
    html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width,initial-scale=1.0">
  <title>Reset Your Password</title>
  <style>@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');</style>
</head>
<body style="margin:0;padding:0;background-color:#0f172a;font-family:'Inter',Arial,sans-serif;">
  <table width="100%" cellpadding="0" cellspacing="0" style="background-color:#0f172a;padding:40px 20px;">
    <tr><td align="center">
      <table width="100%" cellpadding="0" cellspacing="0" style="max-width:580px;">

        <!-- Header -->
        <tr><td style="background:linear-gradient(135deg,#4f46e5 0%,#6366f1 60%,#06b6d4 100%);border-radius:16px 16px 0 0;padding:36px 40px;text-align:center;">
          <div style="display:inline-block;background:rgba(255,255,255,0.15);border-radius:14px;padding:10px 14px;font-size:26px;margin-bottom:14px;">🌍</div>
          <h1 style="margin:0;color:#ffffff;font-size:22px;font-weight:700;letter-spacing:-0.3px;">GeoConvert</h1>
          <p style="margin:6px 0 0;color:rgba(255,255,255,0.7);font-size:13px;">Coordinate System Conversion</p>
        </td></tr>

        <!-- Body -->
        <tr><td style="background:#1e293b;padding:40px;border:1px solid rgba(99,102,241,0.2);border-top:none;border-radius:0 0 16px 16px;">

          <div style="text-align:center;margin-bottom:24px;">
            <div style="display:inline-block;background:rgba(245,158,11,0.1);border:1px solid rgba(245,158,11,0.25);border-radius:50%;width:60px;height:60px;line-height:60px;font-size:26px;">🔐</div>
          </div>

          <h2 style="margin:0 0 10px;color:#f1f5f9;font-size:20px;font-weight:700;text-align:center;">Password reset request</h2>
          <p style="margin:0 0 28px;color:#94a3b8;font-size:15px;text-align:center;line-height:1.6;">
            Hi <span style="color:#e2e8f0;font-weight:600;">{to_name}</span>,<br>
            We received a request to reset your GeoConvert password.
          </p>

          <div style="text-align:center;margin:28px 0;">
            <a href="{reset_link}"
               style="display:inline-block;padding:14px 36px;background:linear-gradient(135deg,#6366f1,#4f46e5);color:#ffffff;text-decoration:none;border-radius:12px;font-size:15px;font-weight:600;letter-spacing:0.2px;box-shadow:0 4px 20px rgba(99,102,241,0.4);">
              Reset Password
            </a>
          </div>

          <div style="border-top:1px solid rgba(99,102,241,0.12);margin:28px 0;"></div>

          <p style="margin:0 0 8px;color:#64748b;font-size:13px;text-align:center;">Or copy and paste this link in your browser:</p>
          <p style="margin:0 0 28px;word-break:break-all;text-align:center;font-size:12px;">
            <a href="{reset_link}" style="color:#818cf8;text-decoration:none;">{reset_link}</a>
          </p>

          <div style="background:rgba(245,158,11,0.07);border:1px solid rgba(245,158,11,0.2);border-radius:10px;padding:16px 20px;">
            <p style="margin:0;color:#94a3b8;font-size:13px;text-align:center;line-height:1.6;">
              ⚠️ This link expires in <strong style="color:#fbbf24;">1 hour</strong> for security reasons.<br>
              If you didn't request this, your password will remain unchanged.
            </p>
          </div>

        </td></tr>

        <!-- Footer -->
        <tr><td style="padding:24px 40px;text-align:center;">
          <p style="margin:0 0 6px;color:#475569;font-size:12px;">© 2026 GeoConvert. All rights reserved.</p>
          <p style="margin:0;color:#334155;font-size:12px;">Need help? <a href="mailto:support@geoconvert.com" style="color:#6366f1;text-decoration:none;">support@geoconvert.com</a></p>
        </td></tr>

      </table>
    </td></tr>
  </table>
</body>
</html>"""

    text_content = f"""Password Reset Request - GeoConvert

Hello {to_name},

We received a request to reset your password. Click the link below to reset it:
{reset_link}

This link will expire in 1 hour.

If you didn't request this, you can safely ignore this email.
"""

    return send_email(to_email, to_name, subject, html_content, text_content)

def send_welcome_email(to_email: str, to_name: str):
    """Send welcome email after email verification"""
    subject = "Welcome to GeoConvert!"
    html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width,initial-scale=1.0">
  <title>Welcome to GeoConvert!</title>
  <style>@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');</style>
</head>
<body style="margin:0;padding:0;background-color:#0f172a;font-family:'Inter',Arial,sans-serif;">
  <table width="100%" cellpadding="0" cellspacing="0" style="background-color:#0f172a;padding:40px 20px;">
    <tr><td align="center">
      <table width="100%" cellpadding="0" cellspacing="0" style="max-width:580px;">

        <!-- Header -->
        <tr><td style="background:linear-gradient(135deg,#4f46e5 0%,#6366f1 60%,#06b6d4 100%);border-radius:16px 16px 0 0;padding:36px 40px;text-align:center;">
          <div style="display:inline-block;background:rgba(255,255,255,0.15);border-radius:14px;padding:10px 14px;font-size:26px;margin-bottom:14px;">🌍</div>
          <h1 style="margin:0;color:#ffffff;font-size:22px;font-weight:700;letter-spacing:-0.3px;">GeoConvert</h1>
          <p style="margin:6px 0 0;color:rgba(255,255,255,0.7);font-size:13px;">Coordinate System Conversion</p>
        </td></tr>

        <!-- Body -->
        <tr><td style="background:#1e293b;padding:40px;border:1px solid rgba(99,102,241,0.2);border-top:none;border-radius:0 0 16px 16px;">

          <div style="text-align:center;margin-bottom:24px;">
            <div style="display:inline-block;background:rgba(16,185,129,0.1);border:1px solid rgba(16,185,129,0.25);border-radius:50%;width:60px;height:60px;line-height:60px;font-size:26px;">🎉</div>
          </div>

          <h2 style="margin:0 0 10px;color:#f1f5f9;font-size:20px;font-weight:700;text-align:center;">You're all set, {to_name}!</h2>
          <p style="margin:0 0 32px;color:#94a3b8;font-size:15px;text-align:center;line-height:1.6;">
            Your email has been verified. Welcome to GeoConvert —<br>start transforming coordinates in seconds.
          </p>

          <!-- Feature cards -->
          <table width="100%" cellpadding="0" cellspacing="0" style="margin-bottom:28px;">
            <tr><td style="background:rgba(99,102,241,0.07);border:1px solid rgba(99,102,241,0.15);border-radius:10px;padding:14px 18px;margin-bottom:10px;">
              <p style="margin:0;color:#e2e8f0;font-size:14px;font-weight:600;">🗺️ Convert Coordinates</p>
              <p style="margin:4px 0 0;color:#64748b;font-size:13px;">Transform between coordinate reference systems with ease.</p>
            </td></tr>
          </table>
          <table width="100%" cellpadding="0" cellspacing="0" style="margin-bottom:10px;">
            <tr><td style="background:rgba(99,102,241,0.07);border:1px solid rgba(99,102,241,0.15);border-radius:10px;padding:14px 18px;">
              <p style="margin:0;color:#e2e8f0;font-size:14px;font-weight:600;">📊 Batch Processing</p>
              <p style="margin:4px 0 0;color:#64748b;font-size:13px;">Upload CSV or Excel files and convert thousands of rows at once.</p>
            </td></tr>
          </table>
          <table width="100%" cellpadding="0" cellspacing="0" style="margin-bottom:32px;">
            <tr><td style="background:rgba(99,102,241,0.07);border:1px solid rgba(99,102,241,0.15);border-radius:10px;padding:14px 18px;">
              <p style="margin:0;color:#e2e8f0;font-size:14px;font-weight:600;">💾 Download Results</p>
              <p style="margin:4px 0 0;color:#64748b;font-size:13px;">Get your converted data back in the same format you uploaded.</p>
            </td></tr>
          </table>

          <div style="background:rgba(16,185,129,0.07);border:1px solid rgba(16,185,129,0.2);border-radius:10px;padding:14px 20px;margin-bottom:28px;text-align:center;">
            <p style="margin:0;color:#94a3b8;font-size:13px;">Your <strong style="color:#34d399;">FREE</strong> tier includes <strong style="color:#34d399;">{settings.FREE_TIER_LIMIT} rows</strong> per month.</p>
          </div>

          <div style="text-align:center;">
            <a href="{settings.FRONTEND_URL}"
               style="display:inline-block;padding:14px 36px;background:linear-gradient(135deg,#6366f1,#4f46e5);color:#ffffff;text-decoration:none;border-radius:12px;font-size:15px;font-weight:600;letter-spacing:0.2px;box-shadow:0 4px 20px rgba(99,102,241,0.4);">
              Start Converting
            </a>
          </div>

        </td></tr>

        <!-- Footer -->
        <tr><td style="padding:24px 40px;text-align:center;">
          <p style="margin:0 0 6px;color:#475569;font-size:12px;">© 2026 GeoConvert. All rights reserved.</p>
          <p style="margin:0;color:#334155;font-size:12px;">Need help? <a href="mailto:support@geoconvert.com" style="color:#6366f1;text-decoration:none;">support@geoconvert.com</a></p>
        </td></tr>

      </table>
    </td></tr>
  </table>
</body>
</html>"""

    text_content = f"""Welcome to GeoConvert!

Hello {to_name},

Your email has been verified! You're all set to start converting coordinate systems.

Your FREE tier includes {settings.FREE_TIER_LIMIT} rows per month.

Visit {settings.FRONTEND_URL} to get started!
"""

    return send_email(to_email, to_name, subject, html_content, text_content)

def send_tier_upgrade_confirmation(to_email: str, to_name: str, tier: str):
    """Send confirmation email after tier upgrade"""
    tier_limits = {
        "basic": settings.BASIC_TIER_LIMIT,
        "pro": settings.PRO_TIER_LIMIT,
        "premium": "Unlimited"
    }

    limit = tier_limits.get(tier.lower(), "Unknown")

    subject = f"Subscription Confirmed - {tier.upper()} Plan"
    html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width,initial-scale=1.0">
  <title>Subscription Confirmed</title>
  <style>@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');</style>
</head>
<body style="margin:0;padding:0;background-color:#0f172a;font-family:'Inter',Arial,sans-serif;">
  <table width="100%" cellpadding="0" cellspacing="0" style="background-color:#0f172a;padding:40px 20px;">
    <tr><td align="center">
      <table width="100%" cellpadding="0" cellspacing="0" style="max-width:580px;">

        <!-- Header -->
        <tr><td style="background:linear-gradient(135deg,#4f46e5 0%,#6366f1 60%,#06b6d4 100%);border-radius:16px 16px 0 0;padding:36px 40px;text-align:center;">
          <div style="display:inline-block;background:rgba(255,255,255,0.15);border-radius:14px;padding:10px 14px;font-size:26px;margin-bottom:14px;">🌍</div>
          <h1 style="margin:0;color:#ffffff;font-size:22px;font-weight:700;letter-spacing:-0.3px;">GeoConvert</h1>
          <p style="margin:6px 0 0;color:rgba(255,255,255,0.7);font-size:13px;">Coordinate System Conversion</p>
        </td></tr>

        <!-- Body -->
        <tr><td style="background:#1e293b;padding:40px;border:1px solid rgba(99,102,241,0.2);border-top:none;border-radius:0 0 16px 16px;">

          <div style="text-align:center;margin-bottom:24px;">
            <div style="display:inline-block;background:rgba(16,185,129,0.1);border:1px solid rgba(16,185,129,0.25);border-radius:50%;width:60px;height:60px;line-height:60px;font-size:26px;">✅</div>
          </div>

          <h2 style="margin:0 0 10px;color:#f1f5f9;font-size:20px;font-weight:700;text-align:center;">Payment successful!</h2>
          <p style="margin:0 0 28px;color:#94a3b8;font-size:15px;text-align:center;line-height:1.6;">
            Hi <span style="color:#e2e8f0;font-weight:600;">{to_name}</span>, you're now on the<br>
            <span style="color:#34d399;font-weight:700;">{tier.upper()}</span> plan.
          </p>

          <div style="background:rgba(99,102,241,0.07);border:1px solid rgba(99,102,241,0.2);border-radius:12px;padding:24px;margin-bottom:28px;text-align:center;">
            <p style="margin:0 0 4px;color:#64748b;font-size:13px;text-transform:uppercase;letter-spacing:0.05em;font-weight:600;">Your monthly limit</p>
            <p style="margin:0;color:#818cf8;font-size:40px;font-weight:700;line-height:1.2;">{limit}</p>
            <p style="margin:4px 0 0;color:#64748b;font-size:13px;">rows per month</p>
          </div>

          <p style="margin:0 0 28px;color:#94a3b8;font-size:14px;text-align:center;line-height:1.6;">
            Your subscription is active and increased limits apply immediately.
          </p>

          <div style="text-align:center;">
            <a href="{settings.FRONTEND_URL}"
               style="display:inline-block;padding:14px 36px;background:linear-gradient(135deg,#6366f1,#4f46e5);color:#ffffff;text-decoration:none;border-radius:12px;font-size:15px;font-weight:600;letter-spacing:0.2px;box-shadow:0 4px 20px rgba(99,102,241,0.4);">
              Start Converting
            </a>
          </div>

        </td></tr>

        <!-- Footer -->
        <tr><td style="padding:24px 40px;text-align:center;">
          <p style="margin:0 0 6px;color:#475569;font-size:12px;">© 2026 GeoConvert. All rights reserved.</p>
          <p style="margin:0;color:#334155;font-size:12px;">Need help? <a href="mailto:support@geoconvert.com" style="color:#6366f1;text-decoration:none;">support@geoconvert.com</a></p>
        </td></tr>

      </table>
    </td></tr>
  </table>
</body>
</html>"""

    return send_email(to_email, to_name, subject, html_content, text_content="")
