import asyncio
import json
from agents.marketgpt_agent import run_marketgpt_loop
from dotenv import load_dotenv
import os

load_dotenv()
api_key = os.getenv("MISTRAL_API_KEY")

async def test():
    messages = [{"role": "user", "content": "What is the current stock price of INFY?"}]
    gen = run_marketgpt_loop(messages, [], api_key)
    try:
        async for chunk in gen:
            print(chunk)
    except Exception as e:
        import traceback
        traceback.print_exc()

asyncio.run(test())
