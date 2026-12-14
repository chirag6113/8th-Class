import { useState } from 'react'
import { Link, Navigate, useLocation } from 'react-router-dom'
import { api } from '../api'
import { Field, FieldError, Problem } from '../components/ui'
import { useApp } from '../state'

function useAuthForm(path, start) {
  const { setUser } = useApp()
  const [form, setForm] = useState(start)
  const [error, setError] = useState(null)
  const [busy, setBusy] = useState(false)
  const bind = (k) => ({ name: k, error, value: form[k], onChange: (e) => setForm({ ...form, [k]: e.target.value }) })
  const submit = async (e) => {
    e.preventDefault(); setError(null); setBusy(true)
    try { setUser((await api.post(path, form)).user) } catch (err) { setError(err); setBusy(false) }
  }
  return { form, setForm, error, busy, bind, submit }
}

function Shell({ title, lead, children }) {
  return <div className="bg-sky"><div className="wrap grid gap-8 py-12 lg:grid-cols-2 lg:py-16"><div><h1>{title}</h1><p className="mt-3 max-w-[44ch] text-lg text-soft">{lead}</p></div><div className="panel">{children}</div></div></div>
}

export function Login() {
  const { t, user } = useApp()
  const from = useLocation().state?.from || '/dashboard'
  const f = useAuthForm('/auth/login', { email: '', password: '' })
  if (user) return <Navigate to={from} replace />
  return (
    <Shell title={t('login.title')} lead={t('login.lead')}>
      <form noValidate onSubmit={f.submit} className="space-y-5">
        <Field label={t('f.email')} type="email" autoComplete="email" {...f.bind('email')} />
        <Field label={t('f.password')} type="password" autoComplete="current-password" {...f.bind('password')} />
        {f.error && !f.error.field && <Problem error={f.error} />}
        <button className="btn btn-main w-full" disabled={f.busy}>{t('nav.login')}</button>
        <p>{t('login.new')} <Link to="/register" state={{ from }} className="font-semibold text-teal underline underline-offset-4">{t('nav.register')}</Link></p>
      </form>
    </Shell>
  )
}

export function Register() {
  const { t, user, errorText } = useApp()
  const from = useLocation().state?.from || '/dashboard'
  const f = useAuthForm('/auth/register', { name: '', email: '', age: '', password: '', consent: false })
  if (user) return <Navigate to={from} replace />
  return (
    <Shell title={t('reg.title')} lead={t('reg.lead')}>
      <form noValidate onSubmit={f.submit} className="space-y-5">
        <Field label={t('f.name')} autoComplete="name" {...f.bind('name')} />
        <Field label={t('f.email')} type="email" autoComplete="email" {...f.bind('email')} />
        <Field label={t('f.age')} inputMode="numeric" {...f.bind('age')} />
        <Field label={t('f.password')} type="password" autoComplete="new-password" hint={t('f.password_hint')} {...f.bind('password')} />
        <div>
          <label className="flex cursor-pointer items-start gap-3"><input type="checkbox" className="mt-0.5 size-6 shrink-0 accent-[#0a6f6c]" checked={f.form.consent} onChange={(e) => f.setForm({ ...f.form, consent: e.target.checked })} aria-describedby="consent-e" />{t('reg.consent')}</label>
          <FieldError id="consent-e">{f.error?.field === 'consent' && errorText(f.error)}</FieldError>
        </div>
        {f.error && !f.error.field && <Problem error={f.error} />}
        <button className="btn btn-main w-full" disabled={f.busy}>{t('nav.register')}</button>
        <p>{t('reg.have')} <Link to="/login" state={{ from }} className="font-semibold text-teal underline underline-offset-4">{t('nav.login')}</Link></p>
      </form>
    </Shell>
  )
}
