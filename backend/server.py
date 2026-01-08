from fastapi import FastAPI, HTTPException, Depends, Request, Header
from pydantic import BaseModel
from typing import List, Optional
import asyncio
from agent import app as agent_app
from fastapi.middleware.cors import CORSMiddleware
from auth import verify_token
from database import get_user, deduct_credit, save_search_history
from webhooks import router as webhook_router

app = FastAPI(title="Cold Outreach Researcher API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(webhook_router)

class ResearchRequest(BaseModel):
    url: str
    company_url: Optional[str] = ""
    product_name: Optional[str] = "N/A"
    product_description: Optional[str] = "N/A"
    product_url: Optional[str] = "N/A"

class ResearchResponse(BaseModel):
    url: str
    name: str
    opening_lines: List[str]
    research_summary: str
    credits_remaining: int

@app.get("/research/credits")
async def get_credits_endpoint(email: str = Depends(verify_token)):
    user = await get_user(email)
    return {"credits": user["credits"]}

@app.post("/research", response_model=ResearchResponse)
async def research_endpoint(request: ResearchRequest, email: str = Depends(verify_token)):
    try:
        # 1. Check credits
        user = await get_user(email)
        if user["credits"] <= 0:
            raise HTTPException(status_code=403, detail="Insufficient credits. Please buy more.")
        
        inputs = {
            "url": request.url,
            "company_url": request.company_url,
            "product_name": request.product_name,
            "product_description": request.product_description,
            "product_url": request.product_url,
            "retry_count": 0
        }
        
        # 2. Run the agent graph
        def run_agent():
            return agent_app.invoke(inputs, config={"recursion_limit": 20})
        
        result = await asyncio.to_thread(run_agent)
        
        # 3. Deduct credit and save history
        await deduct_credit(email)
        await save_search_history(email, request.url, result)
        
        # Fetch updated user for credits remaining
        updated_user = await get_user(email)
        
        return ResearchResponse(
            url=request.url,
            name=result.get("name") or "the lead",
            opening_lines=result.get("opening_lines", []),
            research_summary=result.get("research_summary", ""),
            credits_remaining=updated_user["credits"]
        )
    except HTTPException as he:
        raise he
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
