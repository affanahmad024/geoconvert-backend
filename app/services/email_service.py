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
    html_content = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <style>
            body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
            .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
            .header {{ background-color: #4F46E5; color: white; padding: 20px; text-align: center; }}
            .content {{ background-color: #f9f9f9; padding: 30px; }}
            .button {{ display: inline-block; padding: 12px 30px; background-color: #4F46E5; color: white; text-decoration: none; border-radius: 5px; margin: 20px 0; }}
            .footer {{ text-align: center; padding: 20px; font-size: 12px; color: #666; }}
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h1>Welcome to GeoConvert!</h1>
            </div>
            <div class="content">
                <h2>Hello {to_name},</h2>
                <p>Thank you for signing up for GeoConvert. Please verify your email address to get started.</p>
                <p>Click the button below to verify your email:</p>
                <a href="{verification_link}" class="button">Verify Email Address</a>
                <p>Or copy and paste this link in your browser:</p>
                <p style="word-break: break-all; color: #4F46E5;">{verification_link}</p>
                <p>This link will expire in 24 hours.</p>
                <p>If you didn't create an account with GeoConvert, you can safely ignore this email.</p>
            </div>
            <div class="footer">
                <p>© 2026 GeoConvert. All rights reserved.</p>
            </div>
        </div>
    </body>
    </html>
    """

    text_content = f"""
    Welcome to GeoConvert!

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
    html_content = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <style>
            body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
            .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
            .header {{ background-color: #4F46E5; color: white; padding: 20px; text-align: center; }}
            .content {{ background-color: #f9f9f9; padding: 30px; }}
            .button {{ display: inline-block; padding: 12px 30px; background-color: #4F46E5; color: white; text-decoration: none; border-radius: 5px; margin: 20px 0; }}
            .footer {{ text-align: center; padding: 20px; font-size: 12px; color: #666; }}
            .warning {{ background-color: #FEF3C7; padding: 15px; border-radius: 5px; margin: 20px 0; }}
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h1>Password Reset Request</h1>
            </div>
            <div class="content">
                <h2>Hello {to_name},</h2>
                <p>We received a request to reset your password for your GeoConvert account.</p>
                <p>Click the button below to reset your password:</p>
                <a href="{reset_link}" class="button">Reset Password</a>
                <p>Or copy and paste this link in your browser:</p>
                <p style="word-break: break-all; color: #4F46E5;">{reset_link}</p>
                <div class="warning">
                    <strong>⚠️ Security Notice:</strong>
                    <p>This link will expire in 1 hour for security reasons.</p>
                    <p>If you didn't request a password reset, please ignore this email and your password will remain unchanged.</p>
                </div>
            </div>
            <div class="footer">
                <p>© 2026 GeoConvert. All rights reserved.</p>
            </div>
        </div>
    </body>
    </html>
    """

    text_content = f"""
    Password Reset Request - GeoConvert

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
    html_content = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <style>
            body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
            .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
            .header {{ background-color: #4F46E5; color: white; padding: 20px; text-align: center; }}
            .content {{ background-color: #f9f9f9; padding: 30px; }}
            .feature {{ padding: 15px; margin: 10px 0; background: white; border-left: 4px solid #4F46E5; }}
            .button {{ display: inline-block; padding: 12px 30px; background-color: #4F46E5; color: white; text-decoration: none; border-radius: 5px; margin: 20px 0; }}
            .footer {{ text-align: center; padding: 20px; font-size: 12px; color: #666; }}
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h1>🎉 Welcome to GeoConvert!</h1>
            </div>
            <div class="content">
                <h2>Hello {to_name},</h2>
                <p>Your email has been verified! You're all set to start converting coordinate systems.</p>

                <h3>What you can do with GeoConvert:</h3>
                <div class="feature">
                    <strong>🗺️ Convert Coordinates</strong>
                    <p>Transform between different coordinate reference systems with ease</p>
                </div>
                <div class="feature">
                    <strong>📊 Batch Processing</strong>
                    <p>Upload CSV or Excel files and convert thousands of coordinates at once</p>
                </div>
                <div class="feature">
                    <strong>💾 Download Results</strong>
                    <p>Get your converted data in the same format you uploaded</p>
                </div>

                <p>Your FREE tier includes {settings.FREE_TIER_LIMIT} rows per month.</p>
                <p>Ready to get started?</p>
                <a href="{settings.FRONTEND_URL}" class="button">Start Converting</a>
            </div>
            <div class="footer">
                <p>© 2026 GeoConvert. All rights reserved.</p>
                <p>Need help? Contact us at support@geoconvert.com</p>
            </div>
        </div>
    </body>
    </html>
    """

    text_content = f"""
    Welcome to GeoConvert!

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
    html_content = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <style>
            body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
            .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
            .header {{ background-color: #10B981; color: white; padding: 20px; text-align: center; }}
            .content {{ background-color: #f9f9f9; padding: 30px; }}
            .button {{ display: inline-block; padding: 12px 30px; background-color: #4F46E5; color: white; text-decoration: none; border-radius: 5px; margin: 20px 0; }}
            .footer {{ text-align: center; padding: 20px; font-size: 12px; color: #666; }}
            .highlight {{ background-color: #DBEAFE; padding: 20px; border-radius: 5px; margin: 20px 0; text-align: center; }}
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h1>✅ Payment Successful!</h1>
            </div>
            <div class="content">
                <h2>Hello {to_name},</h2>
                <p>Thank you for upgrading to the <strong>{tier.upper()}</strong> plan!</p>

                <div class="highlight">
                    <h3>Your New Limit</h3>
                    <p style="font-size: 32px; font-weight: bold; color: #4F46E5; margin: 10px 0;">{limit}</p>
                    <p>rows per month</p>
                </div>

                <p>Your subscription is now active and you can start using your increased conversion limits immediately.</p>

                <a href="{settings.FRONTEND_URL}" class="button">Start Converting</a>

                <p>Thank you for choosing GeoConvert!</p>
            </div>
            <div class="footer">
                <p>© 2026 GeoConvert. All rights reserved.</p>
            </div>
        </div>
    </body>
    </html>
    """

    return send_email(to_email, to_name, subject, html_content, text_content="")
