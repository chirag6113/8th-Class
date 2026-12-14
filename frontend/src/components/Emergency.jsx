import { Phone, TriangleAlert } from 'lucide-react'
import { useEffect, useRef } from 'react'
import { Link } from 'react-router-dom'
import { useApp } from '../state'

export function CallButton({ number, label, big }) {
  const { t } = useApp()
  return (
    <a href={`tel:${number}`} className={`flex items-center gap-3 rounded-xl bg-alert px-5 font-semibold text-white hover:brightness-90 ${big ? 'py-4' : 'py-3'}`}>
      <Phone className={big ? 'size-7 shrink-0' : 'size-5 shrink-0'} aria-hidden="true" />
      <span><span className={`block leading-tight font-bold ${big ? 'text-2xl' : 'text-lg'}`}>{t('call', { n: number })}</span><span className="block leading-snug">{label}</span></span>
    </a>
  )
}

/** Replaces the normal result whenever a warning sign is present. */
export function Emergency({ data, onCancel, compact }) {
  const { t, tx } = useApp()
  const ref = useRef(null)
  useEffect(() => { if (!compact) { ref.current?.focus(); ref.current?.scrollIntoView({ block: 'nearest' }) } }, [compact])
  const selfHarm = data.flags?.some((f) => f.id === 'self_harm')
  const numbers = selfHarm ? ['14416', '112'] : ['112', '108']
  const contacts = numbers.map((n) => data.contacts.find((c) => c.number === n)).filter(Boolean)
  return (
    <section ref={ref} tabIndex={-1} role="alert" className={`rounded-2xl border-4 border-alert bg-white outline-none ${compact ? 'p-4' : 'p-5 sm:p-8'}`}>
      <h2 className={`flex items-start gap-3 text-alert ${compact ? 'text-xl sm:text-xl' : ''}`}><TriangleAlert className="mt-0.5 size-8 shrink-0" aria-hidden="true" />{t(selfHarm ? 'em.title_care' : 'em.title')}</h2>
      {data.flags?.length > 0 && !selfHarm && <p className="mt-3 text-lg">{t('em.because')} <strong>{data.flags.map((f) => tx(f.label)).join('; ')}</strong></p>}
      <div className={`mt-5 grid gap-3 ${compact ? '' : 'sm:grid-cols-2'}`}>{contacts.map((c) => <CallButton key={c.number} number={c.number} label={tx(c.label)} big={!compact} />)}</div>
      <ol className="mt-5 list-decimal space-y-1.5 pl-6 marker:font-bold">{data.steps.map((s, i) => <li key={i}>{tx(s)}</li>)}</ol>
      <div className="mt-5 flex flex-wrap gap-3">
        <Link to="/hospitals" className="btn btn-line">{t('em.hospital')}</Link>
        {onCancel && <button type="button" className="btn btn-text" onClick={onCancel}>{t('em.mistake')}</button>}
      </div>
    </section>
  )
}
