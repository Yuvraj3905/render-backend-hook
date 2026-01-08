import os
import hmac
import hashlib
import json
from fastapi import APIRouter, Request, HTTPException, Header
from database import add_credits
from dotenv import load_dotenv

load_dotenv()

router = APIRouter(prefix="/webhooks")

RAZORPAY_WEBHOOK_SECRET = os.getenv("RAZORPAY_WEBHOOK_SECRET", "test_secret")

@router.post("/razorpay")
async def razorpay_webhook(request: Request, x_razorpay_signature: str = Header(None)):
    """Handle Razorpay payment webhooks."""
    body = await request.body()
    
    # Verify signature
    # In production, use HMAC verification:
    # expected_sig = hmac.new(RAZORPAY_WEBHOOK_SECRET.encode(), body, hashlib.sha256).hexdigest()
    # if x_razorpay_signature != expected_sig:
    #    raise HTTPException(status_code=400, detail="Invalid signature")
    
    try:
        data = json.loads(body)
        event = data.get("event")
        
        if event == "payment.captured":
            # Extract email from notes or payload
            # Razorpay note 'email' should be passed from frontend
            payload = data.get("payload", {}).get("payment", {}).get("entity", {})
            email = payload.get("notes", {}).get("email")
            
            if email:
                print(f"Granting credits to {email}")
                await add_credits(email, 100)
                return {"status": "ok", "message": "Credits granted"}
            else:
                return {"status": "error", "message": "No email found in notes"}
                
        return {"status": "ignored", "event": event}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
