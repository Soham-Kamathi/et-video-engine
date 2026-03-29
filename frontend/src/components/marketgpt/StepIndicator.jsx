import React from 'react';

export default function StepIndicator({ currentStep }) {
  if (!currentStep) return null;

  return (
    <div className="flex items-center gap-2 px-3 py-1.5 rounded-full bg-subtle/50 border border-border w-fit">
      <div className="w-2 h-2 rounded-full bg-amber shadow-[0_0_8px_#f59e0b] animate-pulse" />
      <span className="text-[11px] font-mono text-muted tracking-wider">
        {currentStep}
      </span>
    </div>
  );
}
