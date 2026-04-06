from typing import Optional
from datetime import datetime
from pydantic import BaseModel

class OrderCreate(BaseModel):
    tier: str  # BASIC, PRO, PREMIUM

class OrderResponse(BaseModel):
    order_id: str
    amount: int
    currency: str
    tier: str
    razorpay_key_id: str

class PaymentVerification(BaseModel):
    razorpay_order_id: str
    razorpay_payment_id: str
    razorpay_signature: str

class PaymentResponse(BaseModel):
    id: int
    razorpay_order_id: str
    razorpay_payment_id: Optional[str]
    amount: int
    currency: str
    tier: str
    status: str
    created_at: datetime

    class Config:
        from_attributes = True

class PaymentWebhook(BaseModel):
    """Razorpay webhook payload structure"""
    event: str
    payload: dict
