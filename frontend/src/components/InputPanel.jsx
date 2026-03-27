import React from 'react'

const FORMAT_OPTS = [
  { value: 'daily_wrap', label: 'Daily Market Wrap' },
  { value: 'breakout',   label: 'Breakout Alert'    },
  { value: 'sector',     label: 'Sector Rotation'   },
  { value: 'ipo',        label: 'IPO Tracker'       },
  { value: 'earnings',   label: 'Earnings Result'   },
]

const LANG_OPTS = [
  { value: 'Hinglish', label: 'Hinglish' },
  { value: 'English',  label: 'English'  },
  { value: 'Hindi',    label: 'Hindi'    },
]

const MODEL_OPTS = [
  { value: 'mistral-small-latest', label: 'Small (Fast)'    },
  { value: 'mistral-large-latest', label: 'Large (Quality)' },
]

const VOICE_OPTS = [
  { value: 'en-IN-W', label: 'English (India) - Neerja (Female)' },
  { value: 'en-IN-M', label: 'English (India) - Prabhat (Male)' },
  { value: 'hi-IN-W', label: 'Hindi (India) - Swara (Female)' },
  { value: 'hi-IN-M', label: 'Hindi (India) - Madhur (Male)' },
  { value: 'en-US-W', label: 'English (US) - Ava (Female)' },
  { value: 'en-US-M', label: 'English (US) - Christopher (Male)' },
  { value: 'en-GB-W', label: 'English (UK) - Sonia (Female)' },
  { value: 'en-GB-M', label: 'English (UK) - Ryan (Male)' },
]

const OUTPUT_OPTS = [
  { value: 'visual_story', label: 'Visual Story (ET Canvas)' },
  { value: 'avatar',       label: 'Avatar (Kling)' },
]

const PLACEHOLDER_NEWS = `Reliance Industries Q4 results beat estimates. Net profit jumped 19% YoY to ₹21,243 crore. Jio Platforms revenue up 12%. RIL stock gained 3.2% to ₹2,980 on BSE. Analysts remain bullish citing strong O2C recovery and retail expansion momentum across Tier-2 cities.`

export default function InputPanel({ config, onConfigChange, onGenerate, loading, error, onPreviewVoice }) {
  const { apiKey, url, text, format, language, model, voice, outputMode } = config

  const set = (key) => (e) => onConfigChange(key, e.target.value)

  return (
    <div className="flex flex-col gap-0 overflow-y-auto">

      {/* API Key */}
      <SectionLabel>Mistral API Key</SectionLabel>
      <input
        type="password"
        value={apiKey}
        onChange={set('apiKey')}
        placeholder="sk-..."
        className={inputCls}
      />

      {/* Configuration */}
      <SectionLabel className="mt-4">Configuration</SectionLabel>
      <div className="grid grid-cols-2 gap-[10px] mb-[10px]">
        <SelectGroup label="Format" value={format} onChange={set('format')} opts={FORMAT_OPTS} />
        <SelectGroup label="Language" value={language} onChange={set('language')} opts={LANG_OPTS} />
      </div>
      <div className="grid grid-cols-2 gap-[10px] mb-4">
        <SelectGroup label="Model" value={model} onChange={set('model')} opts={MODEL_OPTS} />
        <div className="relative flex items-end gap-2">
          <div className="flex-1">
            <SelectGroup label="Voice" value={voice || 'en-IN'} onChange={set('voice')} opts={VOICE_OPTS} />
          </div>
          <button
            onClick={() => onPreviewVoice && onPreviewVoice("This is a preview of your selected AI voice for ET Markets.")}
            className="h-[38px] w-[38px] shrink-0 flex items-center justify-center bg-card border border-amber/30 rounded-[6px] text-amber hover:bg-amber/10 transition-colors"
            title="Preview Voice"
          >
            ▶
          </button>
        </div>
      </div>

      <div className="mb-4">
        <SelectGroup label="Output" value={outputMode || 'visual_story'} onChange={set('outputMode')} opts={OUTPUT_OPTS} />
      </div>

      {/* URL Input */}
      <SectionLabel>News URL <span className="text-muted normal-case font-sans text-[10px]">(optional)</span></SectionLabel>
      <input
        type="url"
        value={url}
        onChange={set('url')}
        placeholder="https://economictimes.indiatimes.com/markets/..."
        className={`${inputCls} mb-3`}
      />

      {/* OR text */}
      <div className="flex items-center gap-3 mb-3">
        <span className="flex-1 h-px bg-border" />
        <span className="font-mono text-[10px] text-muted">OR</span>
        <span className="flex-1 h-px bg-border" />
      </div>

      {/* News Text */}
      <SectionLabel>Paste News Text</SectionLabel>
      <textarea
        value={text}
        onChange={set('text')}
        placeholder={PLACEHOLDER_NEWS}
        rows={7}
        className={`${inputCls} resize-y min-h-[140px] leading-relaxed mb-4`}
      />

      {/* Generate Button */}
      <button
        onClick={onGenerate}
        disabled={loading}
        className={`w-full py-[13px] rounded-[8px] font-display text-[18px] tracking-[2px]
                    transition-all duration-200 border-0 cursor-pointer
                    ${loading
                      ? 'bg-amber-dim text-black/60 cursor-not-allowed'
                      : 'bg-amber text-bg hover:bg-amber/85 active:scale-[0.99]'}`}
      >
        {loading ? 'GENERATING...' : 'GENERATE VIDEO'}
      </button>

      {/* Progress bar */}
      {loading && (
        <div className="mt-3 h-[3px] bg-border rounded-full overflow-hidden">
          <div className="h-full bg-gradient-to-r from-amber to-green rounded-full animate-[shimmer_1.5s_ease-in-out_infinite]"
               style={{ width: '100%', animation: 'shimmer 1.5s ease-in-out infinite' }} />
        </div>
      )}

      {/* Error */}
      {error && (
        <div className="mt-3 bg-red/10 border border-red/30 rounded-[6px] px-[14px] py-[10px]
                        font-mono text-[12px] text-red">
          ⚠ {error}
        </div>
      )}
    </div>
  )
}

function SectionLabel({ children, className = '' }) {
  return (
    <div className={`flex items-center gap-2 font-mono text-[10px] tracking-[2px] text-amber uppercase mb-[10px] ${className}`}>
      {children}
      <span className="flex-1 h-px bg-border" />
    </div>
  )
}

function SelectGroup({ label, value, onChange, opts }) {
  return (
    <div className="w-full">
      <label className="block font-mono text-[10px] text-muted uppercase tracking-[1px] mb-[5px]">
        {label}
      </label>
      <div className="relative">
        <select
          value={value}
          onChange={onChange}
          className="w-full bg-card border border-border rounded-[6px] px-[10px] py-[9px]
                     font-sans text-[13px] text-[#e8eaf0] appearance-none cursor-pointer
                     outline-none transition-colors duration-200 focus:border-amber pr-7"
        >
          {opts.map(o => <option key={o.value} value={o.value}>{o.label}</option>)}
        </select>
        <div className="absolute right-[10px] top-1/2 -translate-y-1/2 pointer-events-none text-muted text-[10px]">▾</div>
      </div>
    </div>
  )
}

const inputCls = `
  w-full bg-card border border-border rounded-[6px] px-[14px] py-[10px]
  font-sans text-[13.5px] text-[#e8eaf0] outline-none
  transition-colors duration-200 focus:border-amber
  placeholder:text-muted mb-4
`
