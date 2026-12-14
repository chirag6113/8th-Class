import { SendHorizontal } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { api } from '../api'
import { Emergency } from '../components/Emergency'
import { ListenButton, Problem, Source, VoiceButton } from '../components/ui'
import { useApp } from '../state'

export default function Assistant() {
  const { t, tx, lang, setDraft } = useApp()
  const navigate = useNavigate()
  const [items, setItems] = useState([])        // {me: string} or {reply}
  const [text, setText] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState(null)
  const end = useRef(null)
  useEffect(() => { if (items.length) end.current?.scrollIntoView({ block: 'nearest' }) }, [items, busy])

  const send = async (message) => {
    message = message.trim()
    if (!message || busy) return
    setText('')
    setError(null)
    setItems((x) => [...x, { me: message }])
    setBusy(true)
    try {
      const { reply } = await api.post('/chat', { message })
      setItems((x) => [...x, { reply, hindi: lang === 'en' && /[ऀ-ॿ]/.test(message) }])
    } catch (e) { setError(e); setText(message); setItems((x) => x.slice(0, -1)) }
    setBusy(false)
  }
  const check = (ids) => { setDraft((d) => ({ ...d, symptoms: [...new Set([...d.symptoms, ...ids])] })); navigate('/check') }

  return (
    <div className="wrap grid gap-8 py-8 sm:py-10 lg:grid-cols-[1fr_2fr]">
      <div>
        <h1>{t('chat.title')}</h1>
        <p className="mt-3 text-lg text-soft">{t('chat.lead')}</p>
        <p className="mt-6 font-semibold">{t('chat.try')}</p>
        <div className="mt-2 flex flex-wrap gap-2.5">
          {[1, 2, 3, 4].map((n) => <button key={n} type="button" className="chip" disabled={busy} onClick={() => send(t('chat.q' + n))}>{t('chat.q' + n)}</button>)}
        </div>
        <p className="hint mt-6">{t('chat.privacy')}</p>
      </div>

      <div className="flex min-h-[32rem] flex-col rounded-2xl bg-sky">
        <div className="max-h-[38rem] flex-1 space-y-4 overflow-y-auto p-4 sm:p-6" role="log" aria-live="polite" tabIndex={0} aria-label={t('chat.title')}>
          <div className="max-w-[90%] rounded-2xl rounded-bl-sm bg-white px-4 py-3">{t('chat.hello')}</div>
          {items.map((m, i) => m.me
            ? <div key={i} className="ml-auto w-fit max-w-[85%] rounded-2xl rounded-br-sm bg-teal px-4 py-3 text-white">{m.me}</div>
            : m.reply.type === 'emergency'
              ? <Emergency key={i} data={m.reply} compact />
              : <Reply key={i} r={m.reply} say={m.hindi ? (x) => x?.hi || tx(x) : tx} check={check} />)}
          {busy && <div role="status" className="w-fit rounded-2xl rounded-bl-sm bg-white px-4 py-3 text-soft">{t('chat.busy')}</div>}
          <div ref={end} />
        </div>
        {error && <div className="px-4 sm:px-6"><Problem error={error} /></div>}
        <form className="flex flex-wrap items-center gap-2.5 p-4 sm:p-6 sm:pt-4" onSubmit={(e) => { e.preventDefault(); send(text) }}>
          <label htmlFor="ask" className="sr-only">{t('chat.ask')}</label>
          <input id="ask" className="input w-auto min-w-0 flex-1" maxLength={500} autoComplete="off" placeholder={t('chat.ask')} value={text} onChange={(e) => setText(e.target.value)} />
          <VoiceButton compact onText={(s) => setText((x) => (x + ' ' + s).trim().slice(0, 500))} />
          <button className="btn btn-main px-3.5" disabled={busy || !text.trim()} aria-label={t('chat.send')}><SendHorizontal className="size-5" aria-hidden="true" /></button>
        </form>
      </div>
    </div>
  )
}

function Reply({ r, say, check }) {
  const { t } = useApp()
  const spoken = [say(r.title), say(r.text), ...(r.list || []).map(say), ...(r.doctor || []).map(say)].filter(Boolean).join('. ')
  return (
    <div className="max-w-[90%] rounded-2xl rounded-bl-sm bg-white px-4 py-3">
      {r.title && <p className="text-lg font-bold">{say(r.title)}</p>}
      <p>{say(r.text)}</p>
      {r.list && <><p className="mt-3 font-semibold">{t('res.home')}</p><ul className="dots space-y-1">{r.list.map((x, i) => <li key={i}>{say(x)}</li>)}</ul></>}
      {r.doctor && <><p className="mt-3 font-semibold">{t('res.doctor')}</p><ul className="dots space-y-1">{r.doctor.map((x, i) => <li key={i}>{say(x)}</li>)}</ul></>}
      {r.checker && <button type="button" className="btn btn-main mt-3" onClick={() => check(r.checker)}>{t('home.cta')}</button>}
      {r.disclaimer && <p className="hint mt-3">{say(r.disclaimer)}</p>}
      <div className="mt-1 flex flex-wrap items-center gap-x-4"><Source source={r.source} /><ListenButton text={spoken} className="btn btn-text min-h-10 px-0" /></div>
    </div>
  )
}
