import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api'
import { CallButton } from '../components/Emergency'
import { Field, Loading, PageHead, Problem, Source } from '../components/ui'
import { useApp } from '../state'

export function useLoad(path, deps = []) {
  const [data, setData] = useState(null)
  const [error, setError] = useState(null)
  const load = () => { setError(null); return api.get(path).then(setData).catch(setError) }
  useEffect(() => { load() }, [path, ...deps]) // eslint-disable-line
  return { data, setData, error, load }
}

export function About() {
  const { t, tx } = useApp()
  const { data, error, load } = useLoad('/faqs')
  return (
    <>
      <PageHead title={t('about.title')}><p>{t('about.lead')}</p></PageHead>
      <div className="wrap space-y-12 py-12">
        {['about.how', 'about.ai', 'about.limits', 'about.privacy'].map((k) => (
          <section key={k} className="grid gap-x-10 gap-y-2 md:grid-cols-[1fr_2fr]"><h2 className="text-2xl sm:text-2xl">{t(k)}</h2><p className="max-w-[68ch]">{t(k + '.d')}</p></section>
        ))}
        <section className="grid gap-x-10 gap-y-3 md:grid-cols-[1fr_2fr]">
          <h2 className="text-2xl sm:text-2xl">{t('faq.title')}</h2>
          <div>
            {error ? <Problem error={error} retry={load} /> : !data ? <Loading /> : data.faqs.map((f) => (
              <details key={f.id} className="border-b border-line py-3.5"><summary className="text-lg font-semibold">{tx(f.question)}</summary><p className="mt-2 max-w-[68ch]">{tx(f.answer)}</p><p className="mt-1"><Source source={f.source} /></p></details>
            ))}
          </div>
        </section>
      </div>
    </>
  )
}

export function Tips() {
  const { t, tx, user } = useApp()
  const { data, error, load } = useLoad('/tips', [user])
  const [pick, setPick] = useState('all')
  const groups = data ? ['all', ...new Set(data.tips.map((x) => x.category))] : []
  const shown = data?.tips.filter((x) => pick === 'all' || x.category === pick) || []
  return (
    <>
      <PageHead title={t('nav.tips')}><p>{t(data?.personal ? 'tips.personal' : 'tips.lead')}</p></PageHead>
      <div className="wrap py-10">
        {error ? <Problem error={error} retry={load} /> : !data ? <Loading /> : <>
          <div className="flex flex-wrap gap-2.5" role="group" aria-label={t('tips.filter')}>{groups.map((g) => <button key={g} type="button" className="chip" aria-pressed={pick === g} onClick={() => setPick(g)}>{t('tips.' + g)}</button>)}</div>
          <ul className="mt-7 columns-1 gap-8 md:columns-2 lg:columns-3">
            {shown.map((x) => (
              <li key={x.id} className={`mb-6 break-inside-avoid rounded-2xl p-5 ${x.why ? 'bg-mint' : 'bg-sky'}`}>
                <h2 className="text-xl sm:text-xl">{tx(x.title)}</h2><p className="mt-1.5">{tx(x.body)}</p>
                {x.why && <p className="mt-2 text-[0.95rem] font-semibold text-leaf">{t('tips.why_' + x.why)}</p>}
              </li>
            ))}
          </ul>
        </>}
      </div>
    </>
  )
}

export function Contact() {
  const { t, user } = useApp()
  const [form, setForm] = useState({ name: '', email: '', message: '' })
  const [state, setState] = useState('idle')
  const [error, setError] = useState(null)
  useEffect(() => { if (user) setForm((f) => ({ ...f, name: f.name || user.name, email: f.email || user.email })) }, [user])
  const bind = (k) => ({ name: k, error, value: form[k], onChange: (e) => setForm({ ...form, [k]: e.target.value }) })
  const send = async (e) => {
    e.preventDefault(); setError(null); setState('busy')
    try { await api.post('/contact', form); setState('done'); setForm((f) => ({ ...f, message: '' })) } catch (err) { setError(err); setState('idle') }
  }
  return (
    <>
      <PageHead title={t('contact.title')}><p>{t('contact.lead')}</p></PageHead>
      <div className="wrap max-w-3xl py-10">
        {state === 'done' ? <div role="status"><p className="rounded-xl bg-mint px-4 py-3 text-lg font-medium">{t('contact.done')}</p><button type="button" className="btn btn-text mt-3" onClick={() => setState('idle')}>{t('contact.again')}</button></div> : (
          <form noValidate onSubmit={send} className="space-y-5">
            <Field label={t('f.name')} autoComplete="name" {...bind('name')} />
            <Field label={t('f.email')} type="email" autoComplete="email" {...bind('email')} />
            <Field as="textarea" rows={6} maxLength={2000} label={t('contact.message')} hint={t('contact.hint')} {...bind('message')} />
            {error && !error.field && <Problem error={error} />}
            <button className="btn btn-main" disabled={state === 'busy'}>{t('contact.send')}</button>
          </form>
        )}
      </div>
    </>
  )
}

// Shown even when the server is down, so SOS never depends on it.
const BACKUP = [['112', 'sos.112'], ['108', 'sos.108'], ['14416', 'sos.14416'], ['1098', 'sos.1098']]

export function Sos() {
  const { t, tx, user, catalog } = useApp()
  return (
    <div className="wrap max-w-4xl py-10">
      <h1 className="text-alert">{t('sos.title')}</h1>
      <p className="mt-3 text-lg">{t('sos.lead')}</p>
      <div className="mt-6 grid gap-3 sm:grid-cols-2">
        {BACKUP.map(([n, key]) => <CallButton key={n} number={n} label={t(key)} big={n === '112' || n === '108'} />)}
        {user?.emergencyPhone && <CallButton number={user.emergencyPhone.replace(/[^\d+]/g, '')} label={user.emergencyName || t('sos.mine')} />}
      </div>
      {user && !user.emergencyPhone && <p className="mt-4"><Link to="/profile" className="font-semibold text-teal underline underline-offset-4">{t('sos.add')}</Link></p>}
      <p className="mt-4"><Link to="/hospitals" className="btn btn-line">{t('em.hospital')}</Link></p>
      <h2 className="mt-12">{t('sos.first_aid')}</h2>
      <dl className="mt-5 divide-y divide-line border-y border-line">
        {['chest', 'breath', 'faint', 'seizure', 'bleed', 'poison'].map((k) => <div key={k} className="grid gap-x-8 gap-y-1 py-4 sm:grid-cols-[1fr_2.4fr]"><dt className="text-lg font-semibold">{t('aid.' + k)}</dt><dd>{t(`aid.${k}.d`)}</dd></div>)}
      </dl>
      <p className="mt-3"><Source source={['MedlinePlus', 'https://medlineplus.gov/ency/article/001927.htm']} /></p>
      {catalog && <><h2 className="mt-12">{t('sos.signs')}</h2><ul className="dots mt-4 grid gap-x-8 gap-y-2 sm:grid-cols-2">{catalog.redFlags.map((f) => <li key={f.id}>{tx(f.label)}</li>)}</ul></>}
    </div>
  )
}

export function NotFound() {
  const { t } = useApp()
  return <div className="wrap py-20"><h1>{t('nf.title')}</h1><p className="mt-3 text-lg">{t('nf.body')}</p><Link to="/" className="btn btn-main mt-6">{t('nav.home')}</Link></div>
}
