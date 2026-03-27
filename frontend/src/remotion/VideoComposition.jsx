import React from 'react'
import { Series, Audio, AbsoluteFill, staticFile, useCurrentFrame } from 'remotion'
import SceneCanvas from '../components/SceneCanvas'

function SceneSequence({ scene, tone, format, disclaimer, sceneIndex, totalScenes, durationInFrames }) {
  const frame = useCurrentFrame()
  const subtitleProgress = durationInFrames > 0
    ? Math.min(((frame + 1) / durationInFrames) * 100, 100)
    : 0

  return (
    <AbsoluteFill>
      <SceneCanvas
        scene={scene}
        tone={tone}
        format={format}
        disclaimer={disclaimer}
        sceneIndex={sceneIndex}
        totalScenes={totalScenes}
        subtitleProgress={subtitleProgress}
      />

      {scene.audio_url && (
        <Audio
          src={staticFile(scene.audio_url.replace(/^\//, ''))}
        />
      )}
    </AbsoluteFill>
  )
}

export const VideoComposition = ({ videoBrief }) => {
  if (!videoBrief || !videoBrief.scenes) {
    return (
      <AbsoluteFill style={{ backgroundColor: '#000', color: 'red', placeItems: 'center' }}>
        No videoBrief data provided.
      </AbsoluteFill>
    )
  }

  const FPS = 30
  
  return (
    <AbsoluteFill className="bg-[#0f172a]">
      {/* 
        We use Remotion's Series component to sequentially stack our scenes.
        Each scene gets exactly its duration * FPS frames.
        SceneCanvas will act identical to the web version, since 
        Framer Motion's 'AnimatePresence' works perfectly inside Remotion.
      */}
      <Series>
        {videoBrief.scenes.map((scene, idx) => {
          // Fallback if bad JSON
          const duration = scene.duration_seconds || 5
          const frames = duration * FPS

          return (
            <Series.Sequence key={scene.id} durationInFrames={frames}>
              <SceneSequence
                scene={scene}
                tone={videoBrief.tone}
                format={videoBrief.format}
                disclaimer={videoBrief.disclaimer}
                sceneIndex={idx}
                totalScenes={videoBrief.scenes.length}
                durationInFrames={frames}
              />
            </Series.Sequence>
          )
        })}
      </Series>
    </AbsoluteFill>
  )
}
