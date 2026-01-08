import os
from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv

load_dotenv()

MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017")
DB_NAME = "reachout_ai"

# --- MONGODB INTEGRATION (Commented for testing) ---
# client = AsyncIOMotorClient(MONGO_URI)
# db = client[DB_NAME]

async def get_user(email: str):
    """
    FETCHER: Retrieves a user by email.
    Normally connects to MongoDB. Currently returns a mock user with unlimited credits.
    """
    # MOCK USER for testing without MongoDB
    return {
        "email": email,
        "credits": 999, 
        "is_pro": True
    }

async def deduct_credit(email: str):
    """
    DEDUCTOR: Decreases user credit by 1 per research.
    Normally updates MongoDB. Currently disabled for testing.
    """
    print(f"DEBUG: 1 credit would be deducted from {email}")
    pass

async def add_credits(email: str, amount: int):
    """
    ADDER: Increases credits upon successful payment via Razorpay.
    Normally updates MongoDB. Currently disabled for testing.
    """
    print(f"DEBUG: {amount} credits would be added to {email}")
    pass

async def save_search_history(email: str, url: str, result_data: dict):
    """
    LOGGER: Saves history of research for user.
    Normally inserts into MongoDB. Currently disabled for testing.
    """
    print(f"DEBUG: Research history for {url} would be saved for {email}")
    pass
