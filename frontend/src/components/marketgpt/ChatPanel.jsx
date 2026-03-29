import React, { useEffect, useRef, useState } from 'react';
import StepIndicator from './StepIndicator';

const renderTextWithSources = (text) => {
  if (!text) return null;
  // Splits text around [src_N] tags
  const parts = text.split(/(\[src_\d+\])/g);
  
  return parts.map((part, i) => {
    const match = part.match(/\[src_(\d+)\]/);
    if (match) {
      return (
        <span key={i} className="inline-block mx-1 px-1.5 py-0.5 bg-amber/20 text-amber 
                                 border border-amber/30 text-[10px] font-mono rounded cursor-pointer
                                 hover:bg-amber hover:text-bg transition-colors"
                title={`Reference source ${match[1]}`}>
          {match[1]}
        </span>
      );
    }
    
    // Naively handle basic bolding **text**
    const boldParts = part.split(/(\*\*.*?\*\*)/g);
    return boldParts.map((bPart, j) => {
        if (bPart.startsWith('**') && bPart.endsWith('**')) {
            return <strong key={`${i}-${j}`} className="font-semibold text-white">{bPart.replace(/\*\*/g, '')}</strong>;
        }
        return <span key={`${i}-${j}`}>{bPart}</span>;
    });
  });
};

export default function ChatPanel({ messages, currentStep, loading, onSendMessage, clearChat }) {
  const [input, setInput] = useState('');
  const endRef = useRef(null);

  // Auto-scroll logic
  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, currentStep]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!input.trim() || loading) return;
    const success = await onSendMessage(input);
    if (success !== false) {
      setInput('');
    }
  };

  return (
    <div className="flex flex-col h-full bg-bg relative">
      <div className="flex-1 overflow-y-auto p-4 md:p-8 space-y-6">
        
        {messages.length === 0 && (
          <div className="flex flex-col items-center justify-center h-full text-center space-y-4">
            <div className="w-16 h-16 rounded-full bg-subtle/50 flex items-center justify-center border border-border">
              <span className="text-2xl">📈</span>
            </div>
            <div>
              <h2 className="text-white text-lg font-display tracking-wide uppercase">MarketGPT</h2>
              <p className="text-muted text-[13px] max-w-sm mx-auto mt-2">
                Ask about stocks, request fundamental analysis, or cross-check your portfolio against breaking news.
              </p>
            </div>
          </div>
        )}

        {messages.map((m, idx) => (
          <div key={idx} className={`flex ${m.role === 'user' ? 'justify-end' : 'justify-start'}`}>
            <div className={`max-w-[85%] rounded-[8px] p-4 text-[13px] leading-relaxed
              ${m.role === 'user' 
                ? 'bg-subtle text-text border border-border shadow-sm' 
                : 'bg-transparent text-[#e8eaf0]'}`}
            >
              {m.role === 'assistant' ? (
                <div className="whitespace-pre-wrap font-sans">
                  {renderTextWithSources(m.content)}
                </div>
              ) : (
                <div className="whitespace-pre-wrap">{m.content}</div>
              )}
            </div>
          </div>
        ))}
        
        {currentStep && (
          <div className="flex justify-start pt-2">
            <StepIndicator currentStep={currentStep} />
          </div>
        )}
        
        <div ref={endRef} className="h-4" />
      </div>

      <div className="p-4 border-t border-border bg-bg/95 backdrop-blur">
        <form onSubmit={handleSubmit} className="flex gap-2 max-w-3xl mx-auto relative">
          {messages.length > 0 && (
             <button 
                type="button" 
                onClick={clearChat}
                className="absolute -top-10 right-2 text-[10px] text-muted hover:text-white bg-subtle px-2 py-1 rounded"
              >
               Clear Chat
             </button>
          )}
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            disabled={loading && !currentStep} // Only disable if completely stuck, but allow while streaming if they wanna queue (or just disable!)
            placeholder="E.g. What's the impact of INFY's Q3 results on my portfolio?"
            className="flex-1 bg-subtle border border-border rounded-full px-5 py-3 text-[13px] text-text
                       focus:outline-none focus:border-amber transition-colors shadow-inner"
          />
          <button
            type="submit"
            disabled={loading || !input.trim()}
            className="rounded-full bg-white text-black px-6 py-2 text-[13px] font-bold tracking-wide
                       hover:bg-amber disabled:opacity-50 disabled:hover:bg-white transition-all
                       flex items-center gap-2"
          >
            {loading ? (
             <div className="w-4 h-4 rounded-full border-2 border-black/20 border-t-black animate-spin" />
            ) : (
              <span>Send</span>
            )}
          </button>
        </form>
      </div>
    </div>
  );
}
