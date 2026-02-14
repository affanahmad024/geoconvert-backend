from fastapi import APIRouter

router = APIRouter()

@router.get("/config")
def get_payment_config():
    return {"publishableKey": "pk_test_placeholder"}

@router.post("/webhook")
def stripe_webhook():
    return {"status": "success"}
