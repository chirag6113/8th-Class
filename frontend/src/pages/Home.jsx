import { BellRing, FileText, MapPin, MessageCircle, Mic, Siren } from 'lucide-react'
import { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { api } from '../api'
import { BodyFigure } from '../components/BodyFigure'
import { Emergency } from '../components/Emergency'
import { useApp } from '../state'

const QUICK = ['fever', 'cold', 'cough', 'headache', 'vomiting', 'weakness']
const TOOLS = [
  ['/assistant', MessageCircle, 'tool.assistant', 'tool.assistant.d'], ['/check', Mic, 'tool.voice', 'tool.voice.d'], ['/reports', FileText, 'tool.reports', 'tool.reports.d'],
  ['/hospitals', MapPin, 'tool.hospitals', 'tool.hospitals.d'], ['/reminders', BellRing, 'tool.reminders', 'tool.reminders.d'], ['/sos', Siren, 'tool.sos', 'tool.sos.d'],
]

export default function Home() {
  const { t, tx, catalog, draft, setDraft, user } = useApp()
  const navigate = useNavigate()
  const [tips, setTips] = useState([])
  useEffect(() => { api.get('/tips').then((r) => setTips(r.tips.slice(0, 3))).catch(() => {}) }, [user])
  const chest = draft.redFlags.includes('chest_pain')
  const quick = QUICK.map((id) => catalog?.symptoms.find((s) => s.id === id)).filter(Boolean)
  const toggle = (id) => setDraft((d) => ({ ...d, symptoms: d.symptoms.includes(id) ? d.symptoms.filter((x) => x !== id) : [...d.symptoms, id] }))

  return (
    <>
      <section className="bg-sky">
        <div className="wrap grid items-center gap-8 py-10 lg:grid-cols-[1.25fr_1fr] lg:py-12">
          <div>
            <h1 className="text-5xl sm:text-6xl lg:text-7xl">{t('home.title')}</h1>
            <p className="mt-4 text-2xl font-semibold text-teal">{t('tagline')}</p>
            <p className="mt-3 max-w-[46ch] text-xl text-soft">{t('home.lead')}</p>
            {chest && catalog ? (
              <div className="mt-6 max-w-xl"><Emergency compact data={{ ...catalog.emergency, flags: catalog.redFlags.filter((f) => f.id === 'chest_pain') }} onCancel={() => setDraft((d) => ({ ...d, redFlags: [] }))} /></div>
            ) : (
              <>
                <div className="mt-6 flex min-h-12 flex-wrap gap-2.5">
                  {quick.map((s) => <button key={s.id} type="button" className="chip" aria-pressed={draft.symptoms.includes(s.id)} onClick={() => toggle(s.id)}>{tx(s.label)}</button>)}
                </div>
                <button type="button" className="btn btn-main mt-7 min-h-16 px-9 text-xl" onClick={() => navigate('/check')}>{t('home.cta')}</button>
                <p className="mt-3 text-soft">{t('home.cta_note')}</p>
              </>
            )}
          </div>
          <div>
            <p className="mb-3 text-center text-lg font-semibold">{t('body.prompt')}</p>
            <BodyFigure />
          </div>
        </div>
      </section>

      <section className="wrap py-16">
        <h2>{t('how.title')}</h2>
        <ol className="mt-7 grid gap-x-10 gap-y-7 md:grid-cols-3">
          {[1, 2, 3].map((n) => (
            <li key={n} className="border-t-4 border-teal pt-4">
              <h3 className="text-xl">{n}. {t(`how.${n}`)}</h3>
              <p className="mt-1.5 text-soft">{t(`how.${n}.d`)}</p>
            </li>
          ))}
        </ol>
      </section>

      <section className="bg-mint">
        <div className="wrap grid gap-8 py-14 lg:grid-cols-[1fr_2fr]">
          <div>
            <h2>{t('tools.title')}</h2>
            <p className="mt-3 max-w-[40ch]">{t('tools.lead')}</p>
          </div>
          <ul className="grid gap-x-8 sm:grid-cols-2">
            {TOOLS.map(([to, Icon, title, text]) => (
              <li key={title} className="border-t border-ink/25">
                <Link to={to} className="group flex gap-4 py-4">
                  <Icon className="mt-0.5 size-7 shrink-0 text-teal" aria-hidden="true" />
                  <span><span className="block text-lg font-semibold underline-offset-4 group-hover:underline">{t(title)}</span><span className="block leading-snug">{t(text)}</span></span>
                </Link>
              </li>
            ))}
          </ul>
        </div>
      </section>

      {tips.length > 0 && (
        <section className="wrap py-16">
          <div className="flex flex-wrap items-baseline justify-between gap-3"><h2>{t('home.tips')}</h2><Link to="/tips" className="btn btn-text">{t('home.all_tips')}</Link></div>
          <div className="mt-5 grid gap-x-10 gap-y-6 md:grid-cols-3">
            {tips.map((tip) => <div key={tip.id}><h3>{tx(tip.title)}</h3><p className="mt-1 text-soft">{tx(tip.body)}</p></div>)}
          </div>
        </section>
      )}

      <section className="wrap">
        <div className="rounded-2xl bg-amber-soft p-6 sm:p-8">
          <h2>{t('limits.title')}</h2>
          <p className="mt-3 max-w-[75ch]">{t('limits.body')}</p>
        </div>
      </section>
    </>
  )
}
