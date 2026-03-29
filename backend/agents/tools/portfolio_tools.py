import datetime

def check_portfolio_overlap(ticker: str, portfolio: list) -> dict:
    """
    Checks if the user holds the queried ticker in their mock portfolio.
    Returns a dict with exposure details, source_url (local), and fetched_at.
    """
    timestamp = datetime.datetime.now().isoformat() + "Z"
    
    if not portfolio:
        return {
            "status": "No portfolio provided by user.",
            "held": False,
            "quantity": 0,
            "avg_price": 0.0,
            "source_url": "user_portfolio",
            "fetched_at": timestamp
        }
        
    for item in portfolio:
        # Handle both dict and Pydantic model syntaxes gracefully
        item_ticker = getattr(item, 'ticker', None)
        if item_ticker is None and isinstance(item, dict):
            item_ticker = item.get('ticker')
            
        if item_ticker and str(item_ticker).strip().upper() == str(ticker).strip().upper():
            qty = getattr(item, 'quantity', None)
            avg = getattr(item, 'avg_price', None)
            if qty is None and isinstance(item, dict):
                qty = item.get('quantity', 0)
                avg = item.get('avg_price', 0.0)
                
            return {
                "status": f"User currently holds {qty} shares of {ticker} at ₹{avg} average price.",
                "held": True,
                "quantity": qty,
                "avg_price": avg,
                "source_url": "user_portfolio",
                "fetched_at": timestamp
            }
            
    return {
        "status": f"User does NOT hold {ticker} in their portfolio.",
        "held": False,
        "quantity": 0,
        "avg_price": 0.0,
        "source_url": "user_portfolio",
        "fetched_at": timestamp
    }
