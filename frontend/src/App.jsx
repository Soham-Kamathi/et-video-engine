import React, { useState, useEffect, useCallback, useRef } from 'react'
import InputPanel    from './components/InputPanel'
import PipelineStatus from './components/PipelineStatus'
import SceneList     from './components/SceneList'
import VideoPlayer   from './components/VideoPlayer'
import { generateVideo } from './api/videoApi'
import { usePlayback } from './hooks/usePlayback'
import { useVoiceover } from './hooks/useVoiceover'
import MarketGPT from './pages/MarketGPT'

// ── Helpers ────────────────────────────────────────────────────────────────

function Clock() {
  const [time, setTime] = useState('')
  useEffect(() => {
    const tick = () => setTime(new Date().toLocaleTimeString('en-IN', {
      hour: '2-digit', minute: '2-digit', second: '2-digit', hour12: false,
    }))
    tick()
    const id = setInterval(tick, 1000)
    return () => clearInterval(id)
  }, [])
  return <span>{time}</span>
}

// ── Main App ───────────────────────────────────────────────────────────────

export default function App() {
  const [activeTab, setActiveTab] = useState('video')
  const [config, setConfig] = useState({
    apiKey:   '',
    url:      '',
    text:     '',
    format:   'daily_wrap',
    language: 'Hinglish',
    model:    'mistral-small-latest',
    voice:    'en-IN',
  })
  const [loading,    setLoading]    = useState(false)
  const [error,      setError]      = useState(null)
  const [stages,     setStages]     = useState([])
  const [videoBrief, setVideoBrief] = useState(null)
  const [voiceOn,    setVoiceOn]    = useState(true)

  const abortRef = useRef(null)

  // ── Voiceover hook ───────────────────────────────────────────────────────
  const voiceover = useVoiceover({
    enabled: voiceOn,
    preference: config.voice,
    onEnd: () => pb.markNarrationDone(),
  })

  // ── Scene change handler — speaks narration when scene changes ───────────
  const handleSceneChange = useCallback((sceneIdx) => {
    if (!videoBrief?.scenes) return
    const sc = videoBrief.scenes[sceneIdx]
    if (!sc?.narration) {
      if (voiceover.stop) voiceover.stop()
      return
    }
    voiceover.speak(sc.narration, sc.audio_url)
  }, [videoBrief, voiceover])

  // ── Playback with audio sync ─────────────────────────────────────────────
  const pb = usePlayback(videoBrief?.scenes ?? [], {
    onSceneChange: handleSceneChange,
  })

  // ── Config change ────────────────────────────────────────────────────────
  const handleConfigChange = useCallback((key, val) => {
    setConfig(prev => ({ ...prev, [key]: val }))
  }, [])

  // ── Generate ─────────────────────────────────────────────────────────────
  const handleGenerate = useCallback(async () => {
    const { apiKey, url, text, format, language, model } = config

    if (!apiKey) return setError('Please enter your Mistral API key.')
    if (!url && !text) return setError('Provide a news URL or paste text.')

    setError(null)
    setStages([])
    setVideoBrief(null)
    setLoading(true)
    voiceover.stop()
    pb.reset()

    const payload = { url: url || undefined, text: text || undefined, format, language, model }
    let reachedTerminalEvent = false

    try {
      for await (const evt of generateVideo(payload, apiKey)) {
        if (evt.type === 'stage') {
          setStages(prev => {
            const idx = prev.findIndex(s => s.stage === evt.stage)
            const updated = { stage: evt.stage, label: evt.label, status: evt.status, detail: evt.detail }
            if (idx >= 0) {
              const next = [...prev]; next[idx] = updated; return next
            }
            return [...prev, updated]
          })
        }
        else if (evt.type === 'done') {
          reachedTerminalEvent = true
          setVideoBrief({ ...evt.video_brief, format, video_url: evt.video_url })
          setLoading(false)
          break
        }
        else if (evt.type === 'error') {
          reachedTerminalEvent = true
          setError(evt.message)
          setLoading(false)
          break
        }
      }

      if (!reachedTerminalEvent) {
        setError('Generation stream ended unexpectedly. Please retry.')
        setLoading(false)
      }
    } catch (e) {
      setError(e.message || 'Network error — is the backend running?')
      setLoading(false)
    }
  }, [config, pb, voiceover])

  return (
    <div className="relative z-1 min-h-screen">

      {/* Header */}
      <header className="relative z-10 flex items-center justify-between px-8 py-4
                         border-b border-border bg-bg/90 backdrop-blur-xl">
        <div className="flex items-center gap-[10px]">
          <span className="font-display text-[22px] tracking-[1.5px]">
            <span className="text-[#e8eaf0]">ET</span>
            <span className="text-amber">&nbsp;MARKETS</span>
          </span>
          <span className="font-mono text-[9px] text-muted border border-border
                           px-[6px] py-[2px] rounded-[3px] tracking-[0.5px]">
            AI ENGINE v2.0
          </span>
          
          <div className="ml-8 flex bg-subtle border border-border rounded-full p-1 shadow-inner">
            <button 
              onClick={() => { setActiveTab('video'); voiceover.stop(); pb.reset(); }}
              className={`text-[12px] px-4 py-1.5 rounded-full transition-all tracking-wide 
                ${activeTab === 'video' ? 'bg-amber text-black font-bold shadow-sm cursor-default' : 'text-muted hover:text-white cursor-pointer'}`}
            >
              Video Maker
            </button>
            <button 
              onClick={() => { setActiveTab('chat'); voiceover.stop(); pb.reset(); }}
              className={`text-[12px] px-4 py-1.5 rounded-full transition-all tracking-wide 
                ${activeTab === 'chat' ? 'bg-amber text-black font-bold shadow-sm cursor-default' : 'text-muted hover:text-white cursor-pointer'}`}
            >
              MarketGPT
            </button>
          </div>
        </div>
        <div className="flex items-center gap-4 font-mono text-[11px] text-muted">
          <span className="w-[6px] h-[6px] rounded-full bg-green shadow-[0_0_6px_#1fd97a] animate-pulse inline-block" />
          <Clock />
          <span>IST</span>
        </div>
      </header>

      {/* Body */}
      {activeTab === 'video' ? (
      <div className="grid grid-cols-[1fr_300px] min-h-[calc(100vh-57px)]">

        {/* Left Panel */}
        <div className="px-8 py-7 border-r border-border overflow-y-auto">
          <InputPanel
            config={config}
            onConfigChange={handleConfigChange}
            onGenerate={handleGenerate}
            loading={loading}
            error={error}
            onPreviewVoice={voiceover.preview}
          />

          <PipelineStatus stages={stages} />

          <SceneList
            scenes={videoBrief?.scenes}
            currentScene={pb.currentScene}
            onJump={pb.jumpTo}
          />
        </div>

        {/* Right Panel — Video Player */}
        <VideoPlayer
          videoBrief={videoBrief}
          currentScene={pb.currentScene}
          isPlaying={pb.isPlaying}
          sceneProgress={pb.sceneProgress}
          voiceProgress={voiceover.progress}
          totalProgress={pb.totalProgress}
          elapsed={pb.elapsed}
          voiceOn={voiceOn}
          isSpeaking={voiceover.isSpeaking}
          onTogglePlay={pb.togglePlay}
          onPrev={pb.prev}
          onNext={pb.next}
          onVoiceToggle={() => {
            setVoiceOn(v => !v)
            voiceover.stop()
          }}
        />
      </div>
      ) : (
        <MarketGPT config={config} onBack={() => setActiveTab('video')} />
      )}

    </div>
  )
}
