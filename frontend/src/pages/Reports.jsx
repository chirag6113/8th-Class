import { useRef, useState } from 'react'
import { api } from '../api'
import { FieldError, Loading, PageHead, Problem, Source } from '../components/ui'
import { useApp } from '../state'

const TONE = { within: 'bg-mint', low: 'bg-amber-soft', high: 'bg-amber-soft', urgent: 'bg-alert-soft ring-2 ring-alert', unknown: 'bg-sky' }
const SAMPLE = 'Haemoglobin 10.8 g/dL 13.0 - 17.0\nTotal Leucocyte Count 7200 /cumm 4000 - 11000\nPlatelet Count 2.1 lakhs/cumm 1.5 - 4.5\nFasting Blood Sugar 108 mg/dL 70 - 99'

const unitText = (u) => u.replace(/(?<=[/dfmu])l$/, 'L').replace('uL', 'µL').replace('umol', 'µmol').replace(/^([um]?)iu/, (_, p) => (p === 'u' ? 'µ' : p) + 'IU').replace(/^u\//, 'U/')

/** Where the value sits against its range. Only drawn when both limits are known. */
function Scale({ r }) {
  if (r.low == null || r.high == null) return null
  const span = r.high - r.low
  const at = Math.min(100, Math.max(0, ((r.value - (r.low - span * 0.5)) / (span * 2)) * 100))
  return (
    <div aria-hidden="true" className="relative mt-3 h-2.5 rounded-full bg-white ring-1 ring-ink/30">
      <div className="absolute inset-y-0 left-1/4 w-1/2 bg-teal/45" />
      <div className="absolute -top-1 h-4.5 w-1.5 -translate-x-1/2 rounded bg-ink" style={{ left: `${at}%` }} />
    </div>
  )
}

export default function Reports() {
  const { t, tx, locale, errorText } = useApp()
  const [text, setText] = useState('')
  const [data, setData] = useState(null)
  const [error, setError] = useState(null)
  const [busy, setBusy] = useState(false)
  const file = useRef(null)
  const num = (n) => n.toLocaleString(locale, { maximumFractionDigits: 2, numberingSystem: 'latn' })

  const send = async (key, value) => {
    const form = new FormData()
    form.append(key, value)
    setBusy(true); setError(null); setData(null)
    try { setData(await api.post('/report', form)) } catch (e) { setError(e) }
    setBusy(false)
    if (file.current) file.current.value = ''
  }
  const range = (r) => (r.low != null && r.high != null ? `${num(r.low)} – ${num(r.high)}` : r.high != null ? t('rep.upto', { n: num(r.high) }) : r.low != null ? t('rep.atleast', { n: num(r.low) }) : '')

  return (
    <>
      <PageHead title={t('tool.reports')}><p>{t('rep.lead')}</p></PageHead>
      <div className="wrap grid gap-10 py-10 lg:grid-cols-2">
        <div className="space-y-7">
          <div>
            <label htmlFor="file" className="label">{t('rep.file')}</label>
            <input ref={file} id="file" type="file" accept=".pdf,.txt,application/pdf,text/plain" className="input py-2 file:mr-4 file:min-h-9 file:rounded-lg file:border-0 file:bg-teal file:px-4 file:font-semibold file:text-white" aria-describedby="file-h file-e" onChange={(e) => e.target.files[0] && send('file', e.target.files[0])} />
            <p id="file-h" className="hint mt-1">{t('rep.file_hint')}</p>
            <FieldError id="file-e">{error?.field === 'file' && errorText(error)}</FieldError>
          </div>
          <form noValidate onSubmit={(e) => { e.preventDefault(); send('text', text) }}>
            <label htmlFor="values" className="label">{t('rep.type')}</label>
            <textarea id="values" rows={7} className="input" placeholder="Haemoglobin 13.5 g/dL" value={text} onChange={(e) => setText(e.target.value)} aria-describedby="values-h" />
            <p id="values-h" className="hint mt-1">{t('rep.type_hint')}</p>
            <FieldError>{error?.field === 'text' && errorText(error)}</FieldError>
            <div className="mt-3 flex flex-wrap gap-2"><button className="btn btn-main" disabled={busy}>{t('rep.explain')}</button><button type="button" className="btn btn-text" onClick={() => setText(SAMPLE)}>{t('rep.sample')}</button></div>
          </form>
          {error && !error.field && <Problem error={error} />}
          <div className="rounded-2xl bg-amber-soft p-5"><h2 className="text-xl sm:text-xl">{t('rep.limits')}</h2><ul className="dots mt-2 space-y-1.5">{[1, 2, 3].map((n) => <li key={n}>{t('rep.limit' + n)}</li>)}</ul></div>
        </div>

        <div aria-live="polite">
          {busy ? <Loading label={t('rep.busy')} /> : !data ? <p className="rounded-2xl bg-sky p-6">{t('rep.empty')}</p> : !data.results.length ? <p className="rounded-2xl bg-sky p-6">{t('rep.nothing')}</p> : <>
            <h2>{t('rep.found', { n: data.results.length })}</h2>
            <ul className="mt-4 space-y-4">
              {data.results.map((r) => (
                <li key={r.id} className={`rounded-2xl p-5 ${TONE[r.status]}`}>
                  <div className="flex flex-wrap items-baseline justify-between gap-x-4"><h3 className="text-xl">{tx(r.label)}</h3><p className="text-xl font-bold">{num(r.value)} <span className="text-base font-medium">{unitText(r.unit)}</span></p></div>
                  <p>{tx(r.about)}</p>
                  <Scale r={r} />
                  {range(r) && <p className="mt-2 text-soft">{t(r.rangeFrom === 'report' ? 'rep.range_report' : 'rep.range_typical')} {range(r)}</p>}
                  <p className="mt-2 font-semibold">{tx(r.meaning)}</p>
                </li>
              ))}
            </ul>
            <p className="mt-4 font-semibold">{tx(data.disclaimer)}</p><p><Source source={data.source} /></p>
          </>}
        </div>
      </div>
    </>
  )
}
