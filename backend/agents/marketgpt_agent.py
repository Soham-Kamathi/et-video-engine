import json
import asyncio
from typing import AsyncGenerator, List, Dict, Any, Optional
from mistralai.client import MistralClient
from mistralai.models.chat_completion import ChatMessage

from agents.tools.market_data import get_stock_quote, get_company_fundamentals
from agents.tools.news_scraper import get_recent_news
from agents.tools.filing_fetcher import get_filing
from agents.tools.portfolio_tools import check_portfolio_overlap

# Defining the mistral tools
pythonTOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_stock_quote",
            "description": "Fetch live NSE/BSE price, volume, 52w high/low for a ticker",
            "parameters": {
                "type": "object",
                "properties": {
                    "ticker": {"type": "string", "description": "NSE symbol e.g. RELIANCE, INFY"}
                },
                "required": ["ticker"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_company_fundamentals",
            "description": "Fetch fundamental valuation metrics like PE, PB, ROE, debt-to-equity for a ticker",
            "parameters": {
                "type": "object",
                "properties": {
                    "ticker": {"type": "string", "description": "NSE symbol e.g. RELIANCE"}
                },
                "required": ["ticker"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_recent_news",
            "description": "Scrapes ET Markets search results for the top 3 headlines about a company or sector",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Company name or sector to search"}
                },
                "required": ["query"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_filing",
            "description": "Fetches the latest quarterly result or corporate announcement from BSE India API",
            "parameters": {
                "type": "object",
                "properties": {
                    "ticker": {"type": "string", "description": "NSE/BSE symbol"}
                },
                "required": ["ticker"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "check_portfolio_overlap",
            "description": "Checks the user's holdings to see if they already own a specific ticker and how much they are exposed to it",
            "parameters": {
                "type": "object",
                "properties": {
                    "ticker": {"type": "string", "description": "The stock to check against the portfolio"}
                },
                "required": ["ticker"]
            }
        }
    }
]

SYSTEM_PROMPT = """
You are a financial analyst AI for Indian retail investors.
You must use your provided tools to gather accurate, live market data before answering any user question.
If the user asks about a specific stock, ALWAYS check if they hold it in their portfolio using check_portfolio_overlap.
When you use a piece of data from a tool result, cite it inline as [src_N], where N is the index of the source.
Never make a buy/sell recommendation — explain the signal, let the user decide.
Always end your final answer with a structured block containing:
**Signal:** (Bullish/Bearish/Neutral)
**Why:** (2 short sentences)
**Risk:** (1 short sentence)
**Your Position:** (Acknowledge user's portfolio holding or lack thereof)
"""

async def handle_tool_call(tool_call, portfolio: Optional[list], source_registry: dict) -> dict:
    func_name = tool_call.function.name
    func_args = json.loads(tool_call.function.arguments)
    
    result_data = {}
    
    if func_name == "get_stock_quote":
        result_data = await get_stock_quote(func_args.get("ticker"))
    elif func_name == "get_company_fundamentals":
        result_data = await get_company_fundamentals(func_args.get("ticker"))
    elif func_name == "get_recent_news":
        result_data = await get_recent_news(func_args.get("query"))
    elif func_name == "get_filing":
        result_data = await get_filing(func_args.get("ticker"))
    elif func_name == "check_portfolio_overlap":
        result_data = check_portfolio_overlap(func_args.get("ticker"), portfolio)
        
    # Map the tool result to the source_registry for frontend citation tracking
    src_id = f"src_{len(source_registry) + 1}"
    source_registry[src_id] = {
        "id": src_id,
        "type": func_name,
        "ticker_or_query": func_args.get("ticker") or func_args.get("query"),
        "source_url": result_data.get("source_url", ""),
        "fetched_at": result_data.get("fetched_at", "")
    }
    
    # Inject the src_id inside the data so mistral knows the citation label!
    result_data["_citation_label"] = f"[{src_id}]"

    return {
        "role": "tool",
        "name": func_name,
        "content": json.dumps(result_data),
        "tool_call_id": tool_call.id
    }


async def run_marketgpt_loop(messages: List[dict], portfolio: Optional[list], api_key: str) -> AsyncGenerator[dict, None]:
    """
    Main SSE generator loop for MarketGPT chat.
    Outputs:
    { "type": "step", "content": "Analysing portfolio exposure..." } -> for StepIndicator
    { "type": "source", "source": {...} } -> for right-side Source Panel
    { "type": "chunk", "text": "..." } -> parts of final streaming answer
    { "type": "done" }
    """
    
    client = MistralClient(api_key=api_key)
    
    chat_history = [ChatMessage(role="system", content=SYSTEM_PROMPT)]
    for m in messages:
        chat_history.append(ChatMessage(role=m["role"], content=m["content"]))
        
    source_registry = {}
    
    MAX_ITERATIONS = 5
    iters = 0
    
    while iters < MAX_ITERATIONS:
        iters += 1
        
        import httpx
        from mistralai.models.chat_completion import ToolCall, FunctionCall
        
        # Serialize history for raw HTTP call
        raw_msgs = []
        for m in chat_history:
            msg = {"role": m.role, "content": m.content if m.content else ""}
            if m.role == "tool":
                msg["name"] = getattr(m, "name", None)
                msg["tool_call_id"] = getattr(m, "tool_call_id", None)
            if hasattr(m, "tool_calls") and m.tool_calls:
                msg["tool_calls"] = [{"id": tc.id, "type": "function", "function": {"name": tc.function.name, "arguments": tc.function.arguments}} for tc in m.tool_calls]
            raw_msgs.append({k: v for k, v in msg.items() if v is not None})

        async with httpx.AsyncClient(timeout=60.0) as http_client:
            res = await http_client.post(
                "https://api.mistral.ai/v1/chat/completions",
                headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
                json={
                    "model": "mistral-small-latest",
                    "messages": raw_msgs,
                    "tools": pythonTOOLS,
                    "tool_choice": "auto"
                }
            )
            raw_response = res.json()
            if "choices" not in raw_response:
                yield {"data": json.dumps({"type": "step", "content": f"API Error: {raw_response}"})}
                yield {"data": json.dumps({"type": "done"})}
                return
            
        resp_msg_dict = raw_response["choices"][0]["message"]
        
        # CRITICAL FIX: Convert API's new 'content' array back to a simple string
        raw_content = resp_msg_dict.get("content")
        if isinstance(raw_content, list):
            resp_msg_dict["content"] = "\\n".join([b.get("text", "") for b in raw_content if isinstance(b, dict) and "text" in b])
        elif raw_content is None:
            resp_msg_dict["content"] = ""
            
        # Reconstruct Pydantic object
        if resp_msg_dict.get("tool_calls"):
            tcs = [ToolCall(id=tc["id"], function=FunctionCall(name=tc["function"]["name"], arguments=tc["function"]["arguments"])) for tc in resp_msg_dict["tool_calls"]]
            resp_msg = ChatMessage(role=resp_msg_dict["role"], content=resp_msg_dict["content"], tool_calls=tcs)
        else:
            resp_msg = ChatMessage(role=resp_msg_dict["role"], content=resp_msg_dict["content"])
        
        if resp_msg.tool_calls:
            # We have tool calls
            chat_history.append(resp_msg) # append the assistant call
            
            for tool_call in resp_msg.tool_calls:
                func_name = tool_call.function.name
                
                # Yield a friendly status back to UI!
                step_text = f"Calling internal network: {func_name}..."
                if func_name == "get_stock_quote": step_text = "Fetching live price..."
                elif func_name == "get_recent_news": step_text = "Scanning latest headlines..."
                elif func_name == "check_portfolio_overlap": step_text = "Analysing portfolio exposure..."
                elif func_name == "get_filing": step_text = "Checking BSE India regulatory filings..."
                elif func_name == "get_company_fundamentals": step_text = "Fetching valuation metrics..."
                
                yield {"data": json.dumps({"type": "step", "content": step_text})}
                
                tool_msg = await handle_tool_call(tool_call, portfolio, source_registry)
                
                # Convert our custom tool_msg dict back into what Mistral SDK expects
                chat_history.append(ChatMessage(
                    role="tool", 
                    name=tool_msg["name"], 
                    content=tool_msg["content"], 
                    tool_call_id=tool_msg["tool_call_id"]
                ))
                
                # Find the latest registered source and stream it to frontend
                latest_src_id = f"src_{len(source_registry)}"
                if latest_src_id in source_registry:
                    yield {"data": json.dumps({"type": "source", "source": source_registry[latest_src_id]})}
        else:
            # Mistral is ready to stream the final answer
            break
            
    yield {"data": json.dumps({"type": "step", "content": "Generating structured response..."})}
    
    # We now call Mistral ONE last time with streaming enabled to get the final text token by token!
    stream_response = await asyncio.to_thread(
        client.chat_stream,
        model="mistral-small-latest",
        messages=chat_history
    )
    
    for chunk in stream_response:
        content = chunk.choices[0].delta.content
        if content:
            yield {"data": json.dumps({"type": "chunk", "text": content})}
            
    yield {"data": json.dumps({"type": "done"})}
