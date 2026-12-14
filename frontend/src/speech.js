import { useCallback, useEffect, useRef, useState } from 'react'

const Recognition = typeof window !== 'undefined' && (window.SpeechRecognition || window.webkitSpeechRecognition)

/** Speech to text through the browser's own recogniser. */
export function useDictation(locale, onText) {
  const [listening, setListening] = useState(false)
  const [problem, setProblem] = useState(null)
  const rec = useRef(null)
  const cb = useRef(onText)
  cb.current = onText

  useEffect(() => () => rec.current?.abort(), [])

  const toggle = useCallback(() => {
    if (rec.current) { rec.current.stop(); return }
    if (!Recognition) { setProblem('voice.unsupported'); return }
    const r = new Recognition()
    r.lang = locale
    r.interimResults = false
    r.continuous = false
    r.onresult = (e) => cb.current([...e.results].map((x) => x[0].transcript).join(' ').trim())
    r.onerror = (e) => setProblem({ 'not-allowed': 'voice.blocked', 'service-not-allowed': 'voice.blocked', 'no-speech': 'voice.silent', aborted: null }[e.error] ?? (e.error === 'aborted' ? null : 'voice.failed'))
    r.onend = () => { rec.current = null; setListening(false) }
    setProblem(null)
    rec.current = r
    try { r.start(); setListening(true) } catch { rec.current = null; setProblem('voice.failed') }
  }, [locale])

  return { listening, problem, toggle, supported: !!Recognition }
}

/** Reads text aloud. Returns the playing state and a toggle. */
export function useReadAloud(locale) {
  const [speaking, setSpeaking] = useState(false)
  useEffect(() => () => window.speechSynthesis?.cancel(), [])
  const toggle = (text) => {
    const synth = window.speechSynthesis
    if (!synth) return
    if (speaking) { synth.cancel(); setSpeaking(false); return }
    synth.cancel()
    const lang = locale.slice(0, 2)
    const voice = synth.getVoices().find((v) => v.lang.startsWith(lang))
    // Long text stops early in some browsers, so it is read sentence by sentence.
    const parts = text.match(/[^.!?।]+[.!?।]*/g) || [text]
    parts.forEach((part, i) => {
      const u = new SpeechSynthesisUtterance(part)
      u.lang = locale
      if (voice) u.voice = voice
      u.rate = 0.95
      if (i === parts.length - 1) u.onend = () => setSpeaking(false)
      u.onerror = () => setSpeaking(false)
      synth.speak(u)
    })
    setSpeaking(true)
  }
  return { speaking, toggle, supported: typeof window !== 'undefined' && 'speechSynthesis' in window }
}
