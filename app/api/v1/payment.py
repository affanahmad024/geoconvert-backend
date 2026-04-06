import razorpay
import hmac
import hashlib
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.api import deps
from app.core.config import settings
from app.db.models import User, Payment, PaymentStatus, UserTier
from app.schemas.payment import OrderCreate, OrderResponse, PaymentVerification, PaymentResponse

router = APIRouter()

# Initialize Razorpay client
razorpay_client = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))

def get_tier_price(tier: str) -> int:
    """Get price for a tier in paise (INR * 100)"""
    prices = {
        UserTier.BASIC.value: settings.BASIC_TIER_PRICE * 100,
        UserTier.PRO.value: settings.PRO_TIER_PRICE * 100,
        UserTier.PREMIUM.value: settings.PREMIUM_TIER_PRICE * 100,
    }
    return prices.get(tier.lower(), 0)

@router.get("/config")
def get_payment_config():
    """Get Razorpay public key for frontend"""
    return {
        "razorpay_key_id": settings.RAZORPAY_KEY_ID,
        "currency": settings.PAYMENT_CURRENCY,
        "tiers": {
            UserTier.BASIC.value: {"price": settings.BASIC_TIER_PRICE, "limit": settings.BASIC_TIER_LIMIT},
            UserTier.PRO.value: {"price": settings.PRO_TIER_PRICE, "limit": settings.PRO_TIER_LIMIT},
            UserTier.PREMIUM.value: {"price": settings.PREMIUM_TIER_PRICE, "limit": "Unlimited"},
        }
    }

@router.post("/create-order", response_model=OrderResponse)
def create_order(
    order_data: OrderCreate,
    db: Session = Depends(deps.get_db),
    current_user: User = Depends(deps.get_verified_user)
):
    """Create a Razorpay order for subscription"""

    # Validate tier
    tier = order_data.tier.lower()
    if tier not in [UserTier.BASIC.value, UserTier.PRO.value, UserTier.PREMIUM.value]:
        raise HTTPException(status_code=400, detail="Invalid tier selected")

    # Get price
    amount = get_tier_price(tier)
    if amount == 0:
        raise HTTPException(status_code=400, detail="Invalid tier price")

    try:
        # Create Razorpay order
        razorpay_order = razorpay_client.order.create({
            "amount": amount,
            "currency": settings.PAYMENT_CURRENCY,
            "notes": {
                "user_id": current_user.id,
                "tier": tier,
                "email": current_user.email
            }
        })

        # Save payment record in database
        payment = Payment(
            user_id=current_user.id,
            razorpay_order_id=razorpay_order['id'],
            amount=amount,
            currency=settings.PAYMENT_CURRENCY,
            tier=tier,
            status=PaymentStatus.PENDING
        )
        db.add(payment)
        db.commit()
        db.refresh(payment)

        return OrderResponse(
            order_id=razorpay_order['id'],
            amount=amount,
            currency=settings.PAYMENT_CURRENCY,
            tier=tier,
            razorpay_key_id=settings.RAZORPAY_KEY_ID
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to create order: {str(e)}")

@router.post("/verify-payment", response_model=PaymentResponse)
def verify_payment(
    verification: PaymentVerification,
    db: Session = Depends(deps.get_db),
    current_user: User = Depends(deps.get_verified_user)
):
    """Verify Razorpay payment and upgrade user tier"""

    # Get payment from database
    payment = db.query(Payment).filter(
        Payment.razorpay_order_id == verification.razorpay_order_id,
        Payment.user_id == current_user.id
    ).first()

    if not payment:
        raise HTTPException(status_code=404, detail="Payment not found")

    # Verify signature
    try:
        # Create signature verification string
        message = f"{verification.razorpay_order_id}|{verification.razorpay_payment_id}"
        expected_signature = hmac.new(
            settings.RAZORPAY_KEY_SECRET.encode(),
            message.encode(),
            hashlib.sha256
        ).hexdigest()

        if expected_signature != verification.razorpay_signature:
            raise HTTPException(status_code=400, detail="Invalid payment signature")

        # Update payment record
        payment.razorpay_payment_id = verification.razorpay_payment_id
        payment.razorpay_signature = verification.razorpay_signature
        payment.status = PaymentStatus.COMPLETED

        # Upgrade user tier
        current_user.tier = payment.tier

        db.commit()
        db.refresh(payment)

        # Send confirmation email
        from app.services.email_service import send_tier_upgrade_confirmation
        send_tier_upgrade_confirmation(
            to_email=current_user.email,
            to_name=current_user.full_name or current_user.email,
            tier=payment.tier
        )

        return payment

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Payment verification failed: {str(e)}")

@router.post("/webhook")
async def razorpay_webhook(request: Request, db: Session = Depends(deps.get_db)):
    """Handle Razorpay webhook events"""

    # Get webhook body and signature
    body = await request.body()
    signature = request.headers.get("X-Razorpay-Signature", "")

    # Verify webhook signature
    try:
        expected_signature = hmac.new(
            settings.RAZORPAY_WEBHOOK_SECRET.encode(),
            body,
            hashlib.sha256
        ).hexdigest()

        if expected_signature != signature:
            raise HTTPException(status_code=400, detail="Invalid webhook signature")

        # Parse webhook data
        import json
        webhook_data = json.loads(body)
        event = webhook_data.get("event")
        payload = webhook_data.get("payload", {}).get("payment", {}).get("entity", {})

        # Handle payment captured event
        if event == "payment.captured":
            order_id = payload.get("order_id")
            payment_id = payload.get("id")

            # Find payment in database
            payment = db.query(Payment).filter(Payment.razorpay_order_id == order_id).first()
            if payment:
                payment.razorpay_payment_id = payment_id
                payment.status = PaymentStatus.COMPLETED

                # Upgrade user tier
                user = db.query(User).filter(User.id == payment.user_id).first()
                if user:
                    user.tier = payment.tier

                    # Send confirmation email
                    from app.services.email_service import send_tier_upgrade_confirmation
                    send_tier_upgrade_confirmation(
                        to_email=user.email,
                        to_name=user.full_name or user.email,
                        tier=payment.tier
                    )

                db.commit()

        # Handle payment failed event
        elif event == "payment.failed":
            order_id = payload.get("order_id")

            payment = db.query(Payment).filter(Payment.razorpay_order_id == order_id).first()
            if payment:
                payment.status = PaymentStatus.FAILED
                db.commit()

        return {"status": "success"}

    except Exception as e:
        print(f"Webhook error: {str(e)}")
        raise HTTPException(status_code=500, detail="Webhook processing failed")

@router.get("/history", response_model=list[PaymentResponse])
def get_payment_history(
    db: Session = Depends(deps.get_db),
    current_user: User = Depends(deps.get_verified_user)
):
    """Get user's payment history"""
    payments = db.query(Payment).filter(
        Payment.user_id == current_user.id
    ).order_by(Payment.created_at.desc()).all()

    return payments
