import { useState, useCallback, useRef } from 'react';

export function useMarketChat(apiKey, portfolio) {
  const [messages, setMessages] = useState([]);
  const [loading, setLoading] = useState(false);
  const [sources, setSources] = useState([]);
  const [currentStep, setCurrentStep] = useState(null);
  
  const abortControllerRef = useRef(null);

  const sendMessage = useCallback(async (text) => {
    if (!text.trim()) return false;
    if (!apiKey) {
      alert("Missing Mistral API Key! Please go back to the Video Maker tab and paste your API key in the settings panel first.");
      return false;
    }
    
    abortControllerRef.current?.abort();
    abortControllerRef.current = new AbortController();
    
    const newUserMsg = { role: 'user', content: text };
    setMessages(prev => [...prev, newUserMsg]);
    setLoading(true);
    setCurrentStep("Connecting to MarketGPT...");
    
    try {
      const copyMessagesForApi = [...messages, newUserMsg].map(m => ({
        role: m.role,
        content: m.rawContent || m.content
      }));

      const res = await fetch('http://localhost:8000/api/marketgpt/chat', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'x-mistral-api-key': apiKey
        },
        body: JSON.stringify({
          messages: copyMessagesForApi,
          portfolio: portfolio
        }),
        signal: abortControllerRef.current.signal
      });

      if (!res.ok) throw new Error("API error: " + res.status);

      const reader = res.body.getReader();
      const decoder = new TextDecoder();
      let buffer = '';
      
      let assistantContent = '';
      setMessages(prev => [...prev, { role: 'assistant', content: '', rawContent: '' }]);

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        
        buffer += decoder.decode(value, { stream: true });
        
        // Normalize CRLF to LF so .indexOf('\n\n') works safely
        buffer = buffer.replace(/\r\n/g, '\n');
        
        let boundary = buffer.indexOf('\n\n');
        while (boundary !== -1) {
          const chunk = buffer.substring(0, boundary);
          buffer = buffer.substring(boundary + 2);
          
          if (chunk.startsWith('data: ')) {
            const dataStr = chunk.substring(6);
            if (dataStr === '[DONE]') break;
            
            try {
              const data = JSON.parse(dataStr);
              if (data.type === 'step') {
                setCurrentStep(data.content);
              } else if (data.type === 'source') {
                setSources(prev => {
                  if (prev.find(s => s.id === data.source.id)) return prev;
                  return [...prev, data.source];
                });
              } else if (data.type === 'chunk') {
                setCurrentStep(null);
                assistantContent += data.text;
                
                setMessages(prev => {
                  const copy = [...prev];
                  copy[copy.length - 1].rawContent = assistantContent;
                  copy[copy.length - 1].content = assistantContent;
                  return copy;
                });
              } else if (data.type === 'done') {
                setLoading(false);
                setCurrentStep(null);
              }
            } catch(e) {}
          }
          boundary = buffer.indexOf('\n\n');
        }
      }
    } catch (e) {
      if (e.name !== 'AbortError') {
        setCurrentStep("Failed to fetch response");
      }
      setLoading(false);
    }
  }, [apiKey, messages, portfolio]);

  const clearChat = () => {
      setMessages([]);
      setSources([]);
  }

  return { messages, sources, currentStep, loading, sendMessage, clearChat };
}
