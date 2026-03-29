import React from 'react';

export default function SourcePanel({ sources }) {
  return (
    <div className="flex flex-col h-full bg-bg border-l border-border">
      <div className="p-4 border-b border-border">
        <h2 className="text-[14px] font-medium text-text">Live Sources</h2>
        <p className="text-[11px] text-muted leading-relaxed mt-1">
          Citations extracted by MarketGPT during chain-of-thought analysis.
        </p>
      </div>
      
      <div className="flex-1 overflow-y-auto p-4 space-y-3">
        {sources.length === 0 && (
          <div className="text-[12px] text-muted italic text-center py-4">
            No sources fetched yet.
          </div>
        )}
        {sources.map((src, i) => (
          <a key={i} href={src.source_url} target="_blank" rel="noreferrer" 
             className="block p-3 border border-border rounded-md bg-subtle/30 hover:bg-subtle/80 hover:border-amber transition-colors">
            <div className="flex items-center gap-2 mb-2">
              <span className="bg-amber/20 text-amber font-mono text-[9px] px-1.5 py-0.5 rounded">
                [{src.id?.replace('src_', '')}]
              </span>
              <span className="text-[10px] uppercase font-bold text-muted tracking-wide">
                {src.type?.replace(/_/g, ' ')}
              </span>
            </div>
            
            <p className="text-[12px] font-medium text-text line-clamp-2 leading-tight">
               {src.ticker_or_query || 'External Data Reference'}
            </p>
            
            <div className="mt-2 text-[9px] text-muted font-mono flex items-center justify-between">
              <span className="truncate max-w-[120px]">{src.source_url ? new URL(src.source_url).hostname : 'Local Tool'}</span>
              <span>{src.fetched_at ? new Date(src.fetched_at).toLocaleTimeString('en-IN', { hour: '2-digit', minute:'2-digit' }) : 'Just now'}</span>
            </div>
          </a>
        ))}
      </div>
    </div>
  );
}
