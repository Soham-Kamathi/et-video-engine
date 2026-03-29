import json
from typing import List, Optional
from fastapi import APIRouter, Header, HTTPException
from pydantic import BaseModel
from sse_starlette.sse import EventSourceResponse

from agents.marketgpt_agent import run_marketgpt_loop
from schemas import MistralModel

router = APIRouter(prefix="/api/marketgpt", tags=["MarketGPT"])

class PortfolioItem(BaseModel):
    ticker: str
    quantity: float
    avg_price: float

class ChatRequest(BaseModel):
    messages: List[dict]
    portfolio: Optional[List[PortfolioItem]] = None

@router.post("/chat")
async def marketgpt_chat(
    req: ChatRequest,
    x_mistral_api_key: str = Header(...)
):
    """
    Streams the Mistral tool-calling loop and the final citation-enriched response.
    """
    if not x_mistral_api_key:
        raise HTTPException(status_code=401, detail="Missing x-mistral-api-key header")
        
    # We pass the portfolio directly to the generator
    return EventSourceResponse(
        run_marketgpt_loop(
            messages=req.messages,
            portfolio=req.portfolio,
            api_key=x_mistral_api_key
        )
    )
