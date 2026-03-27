import React from 'react'

const STAGE_ORDER = ['scrape', 'script', 'parse', 'audio', 'avatar', 'render', 'compose']

const STAGE_ICONS = {
  scrape:  '🔍',
  script:  '🤖',
  parse:   '📐',
  audio:   '🎙️',
  avatar:  '🧑‍💼',
  render:  '🎬',
  compose: '🎞',
}

const STATUS_STYLES = {
  pending: 'text-muted',
  running: 'text-amber animate-pulse',
  done:    'text-green',
  error:   'text-red',
}

const STATUS_DOT = {
  pending: 'bg-border',
  running: 'bg-amber animate-pulse',
  done:    'bg-green',
  error:   'bg-red',
}

export default function PipelineStatus({ stages }) {
  if (!stages || stages.length === 0) return null

  const stageMap = {}
  stages.forEach(s => { stageMap[s.stage] = s })

  return (
    <div className="mt-4 space-y-[2px]">
      <div className="font-mono text-[10px] tracking-[2px] text-amber uppercase flex items-center gap-2 mb-3">
        Pipeline
        <span className="flex-1 h-px bg-border" />
      </div>

      {STAGE_ORDER.map(key => {
        const s = stageMap[key]
        if (!s) return null
        return (
          <div key={key} className="flex items-start gap-3 px-3 py-2 rounded-[5px] bg-card/60">
            {/* Dot */}
            <div className="mt-[5px] shrink-0">
              <div className={`w-[6px] h-[6px] rounded-full ${STATUS_DOT[s.status] || 'bg-border'}`} />
            </div>
            {/* Content */}
            <div className="flex-1 min-w-0">
              <div className={`font-mono text-[11px] ${STATUS_STYLES[s.status]}`}>
                {STAGE_ICONS[key]} {s.label}
              </div>
              {s.detail && (
                <div className="font-mono text-[9px] text-muted mt-[2px] truncate">{s.detail}</div>
              )}
            </div>
          </div>
        )
      })}
    </div>
  )
}
