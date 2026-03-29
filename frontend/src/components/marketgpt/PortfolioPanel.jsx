import React, { useState, useEffect } from 'react';

export default function PortfolioPanel({ portfolio, setPortfolio }) {
  const [ticker, setTicker] = useState('');
  const [qty, setQty] = useState('');
  const [price, setPrice] = useState('');

  // Load from local storage on mount
  useEffect(() => {
    const saved = localStorage.getItem('marketgpt_portfolio');
    if (saved) {
      try {
        setPortfolio(JSON.parse(saved));
      } catch(e) {}
    }
  }, [setPortfolio]);

  // Save to local storage on change
  useEffect(() => {
    localStorage.setItem('marketgpt_portfolio', JSON.stringify(portfolio));
  }, [portfolio]);

  const handleAdd = (e) => {
    e.preventDefault();
    if (!ticker || !qty || !price) return;
    
    setPortfolio(prev => [...prev, {
      ticker: ticker.toUpperCase(),
      quantity: parseFloat(qty),
      avg_price: parseFloat(price)
    }]);
    
    setTicker(''); setQty(''); setPrice('');
  };

  const removeHolding = (idx) => {
    setPortfolio(prev => prev.filter((_, i) => i !== idx));
  };

  return (
    <div className="flex flex-col h-full bg-bg">
      <div className="p-4 border-b border-border">
        <h2 className="text-[14px] font-medium text-text mb-1">Your Portfolio Scope</h2>
        <p className="text-[11px] text-muted leading-relaxed">
          MarketGPT automatically checks the holdings provided here before making suggestions.
        </p>
      </div>
      
      <div className="flex-1 overflow-y-auto p-4 space-y-3">
        {portfolio.map((item, idx) => (
          <div key={idx} className="flex flex-col gap-1 p-3 border border-border rounded-md bg-subtle">
            <div className="flex items-center justify-between">
              <span className="font-mono text-[13px] font-bold text-amber">{item.ticker}</span>
              <button onClick={() => removeHolding(idx)} className="text-[10px] text-muted hover:text-red-400">Remove</button>
            </div>
            <div className="flex items-center justify-between mt-1 pt-1 border-t border-border border-dashed">
              <span className="text-[11px] text-muted">{item.quantity} Qty</span>
              <span className="text-[11px] text-text">Avg: ₹{item.avg_price}</span>
            </div>
          </div>
        ))}
        {portfolio.length === 0 && (
          <div className="text-[12px] text-muted italic text-center py-4">
            No holdings added yet.
          </div>
        )}
      </div>

      <div className="p-4 border-t border-border bg-subtle/50">
        <form onSubmit={handleAdd} className="flex flex-col gap-2">
          <input 
            type="text" 
            placeholder="Ticker (e.g. INFY)" 
            value={ticker} 
            onChange={e => setTicker(e.target.value.toUpperCase())}
            className="w-full bg-bg border border-border rounded-[4px] px-3 py-2 text-[12px] text-text
                       focus:outline-none focus:border-amber transition-colors"
          />
          <div className="flex gap-2">
            <input 
              type="number" 
              placeholder="Qty" 
              value={qty} 
              onChange={e => setQty(e.target.value)}
              className="w-full bg-bg border border-border rounded-[4px] px-3 py-2 text-[12px] text-text
                        focus:outline-none focus:border-amber transition-colors"
            />
            <input 
              type="number" 
              placeholder="Avg Price" 
              value={price} 
              onChange={e => setPrice(e.target.value)}
              className="w-full bg-bg border border-border rounded-[4px] px-3 py-2 text-[12px] text-text
                        focus:outline-none focus:border-amber transition-colors"
            />
          </div>
          <button 
            type="submit" 
            className="mt-2 w-full flex items-center justify-center h-[34px] rounded-[4px]
                       font-medium text-[12px] transition-all bg-[#0e1116] border border-border
                       text-text hover:bg-subtle hover:border-amber"
          >
            Add Holding
          </button>
        </form>
      </div>
    </div>
  );
}
