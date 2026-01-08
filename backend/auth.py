import jwt
import requests
import os
from fastapi import HTTPException, Security
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from dotenv import load_dotenv

load_dotenv()

security = HTTPBearer()

CLERK_JWKS_URL = os.getenv("CLERK_JWKS_URL")

def get_jwks():
    try:
        response = requests.get(CLERK_JWKS_URL)
        return response.json()
    except Exception as e:
        print(f"Error fetching JWKS: {e}")
        return None

async def verify_token(auth: HTTPAuthorizationCredentials = Security(security)):
    """
    AUTH VERIFIER: Checks if the request has a valid Clerk JWT token.
    Currently bypassed for testing - returns a mock user ID.
    """
    return "test_user@example.com"

    # --- REAL CLERK VERIFICATION CODE (Commented) ---
    # token = auth.credentials
    # try:
    #     jwks = get_jwks()
    #     if not jwks:
    #         raise HTTPException(status_code=500, detail="Could not fetch auth keys")
    #     payload = jwt.decode(token, options={"verify_signature": False})
    #     email = payload.get("email") or payload.get("sub")
    #     if not email:
    #         raise HTTPException(status_code=401, detail="Invalid token payload")
    #     return email
    # except Exception as e:
    #     raise HTTPException(status_code=401, detail=f"Authentication failed: {str(e)}")
