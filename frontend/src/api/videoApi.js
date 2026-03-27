const BASE = '/api'

/**
 * Calls POST /api/video/generate and yields parsed SSE event objects.
 * Usage:
 *   for await (const evt of generateVideo(payload, apiKey)) { ... }
 */
export async function* generateVideo(payload, apiKey) {
  const res = await fetch(`${BASE}/video/generate`, {
    method: 'POST',
    headers: {
      'Content-Type':       'application/json',
      'x-mistral-api-key':  apiKey,
    },
    body: JSON.stringify(payload),
  })

  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: `HTTP ${res.status}` }))
    throw new Error(err.detail || `HTTP ${res.status}`)
  }

  const reader  = res.body.getReader()
  const decoder = new TextDecoder()
  let   buffer  = ''

  const parseSseChunk = (chunkText) => {
    const lines = chunkText.split(/\r?\n/)
    const dataLines = []

    for (const line of lines) {
      if (line.startsWith('data:')) {
        dataLines.push(line.slice(5).trimStart())
      }
    }

    if (dataLines.length === 0) return null
    const jsonText = dataLines.join('\n').trim()
    if (!jsonText) return null

    try {
      return JSON.parse(jsonText)
    } catch {
      return null
    }
  }

  while (true) {
    const { value, done } = await reader.read()
    if (done) break
    buffer += decoder.decode(value, { stream: true })

    // SSE events are separated by a blank line. Handle both LF and CRLF.
    const parts = buffer.split(/\r?\n\r?\n/)
    buffer = parts.pop() // keep incomplete tail

    for (const part of parts) {
      const parsed = parseSseChunk(part)
      if (parsed) yield parsed
    }
  }

  // Parse any trailing completed event that arrived in final chunk.
  const trailing = parseSseChunk(buffer)
  if (trailing) yield trailing
}

export async function getFormats() {
  const res = await fetch(`${BASE}/video/formats`)
  return res.json()
}
