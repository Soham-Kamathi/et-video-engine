import React, { useState } from 'react';
import PortfolioPanel from '../components/marketgpt/PortfolioPanel';
import ChatPanel from '../components/marketgpt/ChatPanel';
import SourcePanel from '../components/marketgpt/SourcePanel';
import { useMarketChat } from '../hooks/useMarketChat';

export default function MarketGPT({ config, onBack }) {
  const [portfolio, setPortfolio] = useState([]);
  
  // Custom hook handling the SSE stream
  const { 
    messages, 
    sources, 
    currentStep, 
    loading, 
    sendMessage,
    clearChat 
  } = useMarketChat(config.apiKey, portfolio);

  return (
    <div className="relative z-1 min-h-[calc(100vh-57px)]">
        
      {/* 3-Panel Layout */}
      <div className="grid grid-cols-1 md:grid-cols-[280px_1fr_300px] h-[calc(100vh-57px)] w-full">
        
        {/* Left Side: Portfolio setup */}
        <PortfolioPanel 
            portfolio={portfolio} 
            setPortfolio={setPortfolio} 
        />
        
        {/* Center: Main Chat */}
        <div className="h-full border-r border-border relative pb-[60px] md:pb-0">
             {/* Small header for mobile to return to VideoEngine layer */}
             <div className="md:hidden absolute top-2 right-2 z-10">
                 <button onClick={onBack} className="bg-subtle border border-border text-white px-3 py-1 text-xs rounded">
                     &larr; Exit
                 </button>
             </div>
             
             <ChatPanel 
                 messages={messages} 
                 currentStep={currentStep} 
                 loading={loading} 
                 onSendMessage={sendMessage}
                 clearChat={clearChat}
             />
        </div>
        
        {/* Right Side: Citations/Sources */}
        <SourcePanel 
            sources={sources} 
        />
        
      </div>
    </div>
  );
}
