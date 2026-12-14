import { CalendarCheck, House, MapPin, Printer, RotateCcw, Stethoscope } from 'lucide-react'
import { Link } from 'react-router-dom'
import { useApp } from '../state'
import { ListenButton, Source } from './ui'

const LEVEL = {
  self: ['bg-mint', House],
  doctor: ['bg-amber-soft', CalendarCheck],
  today: ['bg-amber-soft ring-4 ring-[#d58a00]', Stethoscope],
}

function Block({ id, title, children }) {
  return <section aria-labelledby={id} className="border-t-2 border-line pt-6"><h2 id={id} className="text-2xl sm:text-2xl">{title}</h2><div className="mt-3">{children}</div></section>
}

export function ResultView({ result: r, saved, onRestart }) {
  const { t, tx } = useApp()
  const [tone, Icon] = LEVEL[r.level]
  const list = (items, cls = '') => <ul className={`dots space-y-2 ${cls}`}>{items.map((x) => <li key={x.id}>{tx(x.text)}</li>)}</ul>
  const aloud = [tx(r.title), ...r.reasons.map(tx), ...r.steps.map(tx),
    r.conditions.length ? t('res.possible') + '. ' + r.conditions.map((c) => tx(c.name) + '. ' + tx(c.summary)).join(' ') : t('res.none'),
    t('res.home') + '. ' + r.home.map((x) => tx(x.text)).join(' '), t('res.doctor') + '. ' + r.doctor.map((x) => tx(x.text)).join(' '), tx(r.disclaimer)].join('. ')

  return (
    <article>
      <div className={`rounded-2xl p-6 sm:p-8 ${tone}`}>
        <h1 className="flex items-start gap-3 text-3xl sm:text-4xl"><Icon className="mt-0.5 size-9 shrink-0" aria-hidden="true" />{tx(r.title)}</h1>
        {r.reasons.length > 0 && <div className="mt-4"><p className="font-semibold">{t('res.why')}</p><ul className="dots mt-1">{r.reasons.map((x, i) => <li key={i}>{tx(x)}</li>)}</ul></div>}
        <p className="mt-4 font-semibold">{t('res.next')}</p>
        <ol className="mt-1 list-decimal space-y-1 pl-6 marker:font-bold">{r.steps.map((s, i) => <li key={i}>{tx(s)}</li>)}</ol>
      </div>

      <p className="mt-4 rounded-xl border-2 border-ink px-4 py-3 font-semibold">{tx(r.disclaimer)}</p>

      <div className="no-print mt-4 flex flex-wrap gap-2.5">
        <ListenButton text={aloud} />
        <button type="button" className="btn btn-line" onClick={() => window.print()}><Printer className="size-5" aria-hidden="true" />{t('res.print')}</button>
        {r.level !== 'self' && <Link to="/hospitals" className="btn btn-line"><MapPin className="size-5" aria-hidden="true" />{t('tool.hospitals')}</Link>}
        {onRestart && <button type="button" className="btn btn-text" onClick={onRestart}><RotateCcw className="size-5" aria-hidden="true" />{t('res.again')}</button>}
      </div>
      {saved && <p role="status" className="mt-3 font-medium text-leaf">{t('res.saved')} <Link to="/dashboard" className="underline underline-offset-4">{t('nav.dashboard')}</Link></p>}

      <div className="mt-10 grid gap-x-12 gap-y-9 lg:grid-cols-[1.45fr_1fr]">
        <div className="space-y-9">
          <Block id="r-causes" title={t('res.possible')}>
            {r.conditions.length > 0 ? <>
              <p className="text-soft">{t('res.possible_lead')}</p>
              <ul className="mt-4 space-y-5">
                {r.conditions.map((c) => (
                  <li key={c.id} className="rounded-2xl bg-sky p-5">
                    <h3 className="text-xl">{tx(c.name)}</h3>
                    <p className="mt-1">{tx(c.summary)}</p>
                    {c.note && <p className="mt-2 font-semibold">{tx(c.note)}</p>}
                    <p className="mt-2"><span className="font-semibold">{t('res.matches')}</span> {c.matched.map(tx).join(', ')}</p>
                    <p className="mt-2 flex flex-wrap gap-x-4"><Source source={c.source} /><span className="text-[0.95rem] text-soft">{c.reviewedBy ? t('reviewed', { name: c.reviewedBy }) : t('unreviewed')}</span></p>
                  </li>
                ))}
              </ul>
            </> : <p>{t('res.none')}</p>}
            <h3 className="mt-7">{t('res.symptoms')}</h3>
            {r.fromText?.length > 0 && <p className="hint">{t('res.from_text')} {r.fromText.map(tx).join(', ')}</p>}
            <dl className="mt-2 space-y-3">{r.symptoms.map((s) => <div key={s.id}><dt className="font-semibold">{tx(s.label)}</dt><dd>{tx(s.causes)}</dd></div>)}</dl>
          </Block>

          {r.medicines.length > 0 && (
            <Block id="r-meds" title={t('res.medicine')}>
              <p className="rounded-xl bg-amber-soft px-4 py-3">{t('res.medicine_lead')}{r.underAge && <strong> {t('res.under_age')}</strong>}</p>
              <div className="mt-4 space-y-3">
                {r.medicines.map((m) => (
                  <details key={m.id} open={m.cautions.length > 0} className="rounded-xl border-2 border-line px-4 py-3">
                    <summary className="text-lg font-semibold">{tx(m.name)}</summary>
                    {m.cautions.length > 0 && <p className="mt-2 rounded-lg bg-alert-soft px-3 py-2 font-semibold text-alert">{t('res.caution', { list: m.cautions.map((h) => t('hist.' + h)).join(', ') })}</p>}
                    <p className="mt-2">{tx(m.use)}</p>
                    <dl className="mt-3 space-y-2">
                      {['precautions', 'contraindications', 'side_effects'].map((f) => <div key={f}><dt className="font-semibold">{t('med.' + f)}</dt><dd>{tx(m[f])}</dd></div>)}
                    </dl>
                    <p className="mt-2"><Source source={m.source} /></p>
                  </details>
                ))}
              </div>
            </Block>
          )}
        </div>

        <div className="space-y-9">
          <Block id="r-doctor" title={t('res.doctor')}>{list(r.doctor)}</Block>
          <Block id="r-home" title={t('res.home')}>{list(r.home)}</Block>
          <Block id="r-food" title={t('res.food')}>{list(r.food)}{r.fluidCaution && <p className="mt-3 rounded-xl bg-amber-soft px-4 py-3 font-medium">{t('res.fluid')}</p>}</Block>
          <Block id="r-avoid" title={t('res.avoid')}>{list(r.avoid, 'no')}</Block>
        </div>
      </div>
    </article>
  )
}
