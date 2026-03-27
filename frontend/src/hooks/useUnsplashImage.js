import { useState, useEffect } from 'react'

/**
 * Hook that returns a background image URL for a given query.
 * Uses Unsplash's source endpoint with a sanitized query so results are relevant.
 */
const GENERIC_TERMS = new Set([
  'image', 'photo', 'picture', 'background', 'random', 'nice', 'beautiful', 'analysis',
  'business', 'market', 'finance', 'financial', 'stock', 'stocks', 'india', 'indian',
])

const FINANCE_HINTS = new Set([
  'ipo', 'earnings', 'revenue', 'profit', 'loss', 'bank', 'nifty', 'sensex', 'shares',
  'equity', 'trade', 'trading', 'chart', 'broker', 'investor', 'investment', 'economy',
  'inflation', 'growth', 'fmcg', 'it', 'pharma', 'auto', 'energy',
])

function sanitizeQuery(raw) {
  return String(raw || '')
    .toLowerCase()
    .replace(/[^a-z0-9\s-]/g, ' ')
    .replace(/\s+/g, ' ')
    .trim()
}

function buildRelevantQuery(query) {
  const tokens = sanitizeQuery(query).split(' ').filter(Boolean)
  const focused = tokens.filter((t) => t.length > 2 && !GENERIC_TERMS.has(t))
  const selected = (focused.length ? focused : tokens).slice(0, 6)

  if (!selected.length) return 'indian stock market'

  // Keep the query finance-oriented if the model produced something too broad.
  if (!selected.some((token) => FINANCE_HINTS.has(token))) {
    selected.push('market')
  }

  return Array.from(new Set(selected)).join(' ')
}

export function useUnsplashImage(query, width = 400, height = 720) {
  const [imageUrl, setImageUrl] = useState(null)
  const [loading, setLoading]   = useState(false)
  const [error, setError]       = useState(null)

  useEffect(() => {
    if (!query || query.trim() === '') {
      setImageUrl(null)
      return
    }

    setLoading(true)
    setError(null)

    const searchQuery = buildRelevantQuery(query)
    const fallbackQuery = `${searchQuery} india market`
    const candidates = [searchQuery, fallbackQuery]
    const controller = new AbortController()
    let cancelled = false

    const load = async () => {
      for (const candidateQuery of candidates) {
        if (cancelled) return

        try {
          const params = new URLSearchParams({
            query: candidateQuery,
            width: String(width),
            height: String(height),
          })

          const res = await fetch(`/api/images/unsplash?${params.toString()}`, {
            signal: controller.signal,
          })

          if (!res.ok) continue

          const payload = await res.json()
          if (payload?.image_url) {
            setImageUrl(payload.image_url)
            setLoading(false)
            return
          }
        } catch (e) {
          if (e?.name === 'AbortError') return
        }
      }

      if (cancelled) return
      setError('Failed to load Unsplash image')
      setImageUrl(null)
      setLoading(false)
    }

    load()

    return () => {
      cancelled = true
      controller.abort()
    }
  }, [query, width, height])

  return { imageUrl, loading, error }
}
