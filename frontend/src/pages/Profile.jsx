import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { api } from '../api'
import { Choices, Field, PageHead, Problem } from '../components/ui'
import { useApp } from '../state'
import { HISTORY } from './Checker'

export default function Profile() {
  const { t, user, setUser, clearDraft } = useApp()
  const navigate = useNavigate()
  const [form, setForm] = useState({ ...user, age: String(user.age) })
  const [pass, setPass] = useState({ current: '', password: '' })
  const [gone, setGone] = useState('')
  const [status, setStatus] = useState({})          // {section, ok, error}
  const run = (section, fn) => async (e) => {
    e?.preventDefault()
    setStatus({})
    try { await fn(); setStatus({ section, ok: true }) } catch (error) { setStatus({ section, error }) }
  }
  const err = (s) => (status.section === s ? status.error : null)
  const note = (s, key) => (status.section === s && status.ok ? <p role="status" className="font-medium text-leaf">{t(key)}</p> : err(s) && !err(s).field ? <Problem error={err(s)} /> : null)
  const bind = (k) => ({ name: k, error: err('profile'), value: form[k], onChange: (e) => setForm({ ...form, [k]: e.target.value }) })

  const download = async () => {
    const url = URL.createObjectURL(new Blob([JSON.stringify(await api.get('/auth/export'), null, 2)], { type: 'application/json' }))
    Object.assign(document.createElement('a'), { href: url, download: 'smarthealth-my-data.json' }).click()
    setTimeout(() => URL.revokeObjectURL(url), 1000)
  }

  return (
    <>
      <PageHead title={t('prof.title')}><p>{user.email}</p></PageHead>
      <div className="wrap max-w-3xl space-y-14 py-10">
        <form noValidate className="space-y-5" onSubmit={run('profile', async () => setUser((await api.put('/auth/me', form)).user))}>
          <h2>{t('prof.details')}</h2>
          <div className="grid gap-5 sm:grid-cols-[2fr_1fr]"><Field label={t('f.name')} autoComplete="name" {...bind('name')} /><Field label={t('f.age')} inputMode="numeric" {...bind('age')} /></div>
          <Choices multiple legend={t('check.history')} hint={t('check.history_hint')} name="history" value={form.history} onChange={(history) => setForm({ ...form, history })} options={HISTORY.map((h) => [h, t('hist.' + h)])} />
          <Field as="textarea" rows={2} maxLength={500} label={t('check.note')} {...bind('historyNote')} />
          <div className="grid gap-5 sm:grid-cols-2"><Field label={t('prof.c_name')} {...bind('emergencyName')} /><Field label={t('prof.c_phone')} type="tel" {...bind('emergencyPhone')} /></div>
          {note('profile', 'prof.saved')}
          <button className="btn btn-main">{t('prof.save')}</button>
        </form>

        <form noValidate className="space-y-5 border-t-2 border-line pt-8" onSubmit={run('password', async () => { await api.post('/auth/password', pass); setPass({ current: '', password: '' }) })}>
          <h2>{t('prof.password')}</h2>
          <Field label={t('prof.current')} type="password" autoComplete="current-password" name="current" error={err('password')} value={pass.current} onChange={(e) => setPass({ ...pass, current: e.target.value })} />
          <Field label={t('prof.new')} type="password" autoComplete="new-password" hint={t('f.password_hint')} name="password" error={err('password')} value={pass.password} onChange={(e) => setPass({ ...pass, password: e.target.value })} />
          {note('password', 'prof.password_saved')}
          <button className="btn btn-main">{t('prof.password')}</button>
        </form>

        <section className="space-y-4 border-t-2 border-line pt-8">
          <h2>{t('prof.data')}</h2>
          <p>{t('prof.data_lead')}</p>
          {note('export', 'prof.exported')}
          <button type="button" className="btn btn-line" onClick={run('export', download)}>{t('prof.export')}</button>
        </section>

        <form noValidate className="space-y-4 border-t-2 border-line pt-8" onSubmit={run('delete', async () => { await api.del('/auth/me', { password: gone }); clearDraft(); navigate('/'); setUser(null) })}>
          <h2>{t('prof.delete')}</h2>
          <p>{t('prof.delete_lead')}</p>
          <Field label={t('prof.current')} type="password" autoComplete="current-password" name="password" error={err('delete')} value={gone} onChange={(e) => setGone(e.target.value)} />
          {note('delete', 'prof.saved')}
          <button className="btn btn-alert">{t('prof.delete_btn')}</button>
        </form>
      </div>
    </>
  )
}
