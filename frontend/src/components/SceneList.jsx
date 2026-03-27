import React from 'react'

const BADGE = {
  intro:  'bg-blue/15 text-blue',
  stock:  'bg-green/15 text-green',
  sector: 'bg-amber/15 text-amber',
  ipo:    'bg-purple-400/15 text-purple-400',
  chart:  'bg-orange-400/15 text-orange-400',
  outro:  'bg-muted/15 text-muted',
}

export default function SceneList({ scenes, currentScene, onJump }) {
  if (!scenes?.length) return null

  return (
    <div className="mt-5">
      <div className="font-mono text-[10px] tracking-[2px] text-amber uppercase flex items-center gap-2 mb-2">
        Scene Navigator
        <span className="flex-1 h-px bg-border" />
      </div>

      <div className="space-y-[3px]">
        {scenes.map((sc, i) => (
          <button
            key={sc.id}
            onClick={() => onJump(i)}
            className={`w-full flex items-center gap-2 px-3 py-2 rounded-[6px] text-left
                        border transition-all duration-150 cursor-pointer
                        ${i === currentScene
                          ? 'bg-card border-amber'
                          : 'bg-transparent border-transparent hover:bg-card hover:border-border'}`}
          >
            <span className="font-mono text-[11px] text-muted w-[18px] shrink-0">{sc.id}</span>
            <span className={`font-mono text-[9px] uppercase tracking-[0.5px] px-[6px] py-[2px] rounded-[3px] shrink-0 ${BADGE[sc.type] || BADGE.outro}`}>
              {sc.type}
            </span>
            <span className="font-sans text-[12.5px] text-[#e8eaf0] truncate flex-1">{sc.headline}</span>
            <span className="font-mono text-[10px] text-muted shrink-0">{sc.duration_seconds}s</span>
          </button>
        ))}
      </div>
    </div>
  )
}
