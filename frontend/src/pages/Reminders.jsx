import { Plus, X } from 'lucide-react'
import { useState } from 'react'
import { api } from '../api'
import { Field, FieldError, Loading, PageHead, Problem } from '../components/ui'
import { isoDay } from '../reminders'
import { useApp } from '../state'
import { useLoad } from './Info'

const blank = () => ({ medicine: '', note: '', times: ['08:00'], startDate: isoDay(), endDate: '', active: true, prescribed: false })

export default function Reminders() {
  const { t, date, errorText } = useApp()
  const { data, error: loadError, load } = useLoad('/my/reminders')
  const [form, setForm] = useState(null)
  const [error, setError] = useState(null)
  const [permission, setPermission] = useState(() => window.Notification?.permission ?? 'unsupported')
  const set = (c) => setForm((f) => ({ ...f, ...c }))
  const bind = (k) => ({ name: k, error, value: form[k], onChange: (e) => set({ [k]: e.target.value }) })
  const refresh = () => { load(); window.dispatchEvent(new Event('reminders-changed')) }
  const run = async (fn) => { setError(null); try { await fn(); refresh(); return true } catch (e) { setError(e); return false } }

  const save = async (e) => {
    e.preventDefault()
    if (await run(() => (form.id ? api.put('/my/reminders/' + form.id, form) : api.post('/my/reminders', form)))) setForm(null)
  }
  const open = (r) => { setError(null); setForm(r ? { ...r, prescribed: true } : blank()) }

  return (
    <>
      <PageHead title={t('tool.reminders')}><p>{t('rem.lead')}</p></PageHead>
      <div className="wrap max-w-4xl py-10">
        {permission === 'default' && <div className="mb-6 flex flex-wrap items-center gap-3 rounded-2xl bg-amber-soft px-5 py-4"><p className="min-w-60 flex-1">{t('rem.allow')}</p><button type="button" className="btn btn-main" onClick={() => Notification.requestPermission().then(setPermission)}>{t('rem.allow_btn')}</button></div>}
        {permission === 'denied' && <p className="mb-6 rounded-2xl bg-amber-soft px-5 py-4">{t('rem.denied')}</p>}
        <p className="hint mb-6">{t('rem.open_note')}</p>

        {form ? (
          <form noValidate onSubmit={save} className="panel space-y-5">
            <h2>{t(form.id ? 'rem.edit' : 'rem.add')}</h2>
            <Field label={t('rem.medicine')} maxLength={100} {...bind('medicine')} />
            <Field label={t('rem.note')} hint={t('rem.note_hint')} maxLength={200} {...bind('note')} />
            <fieldset>
              <legend className="label">{t('rem.times')}</legend>
              <div className="flex flex-wrap items-center gap-2.5">
                {form.times.map((time, i) => (
                  <span key={i} className="flex items-center gap-1">
                    <input type="time" className="input w-auto" aria-label={`${t('rem.times')} ${i + 1}`} value={time} onChange={(e) => set({ times: form.times.map((x, j) => (j === i ? e.target.value : x)) })} />
                    {form.times.length > 1 && <button type="button" className="p-2" aria-label={t('delete')} onClick={() => set({ times: form.times.filter((_, j) => j !== i) })}><X className="size-5" aria-hidden="true" /></button>}
                  </span>
                ))}
                {form.times.length < 8 && <button type="button" className="btn btn-text" onClick={() => set({ times: [...form.times, '20:00'] })}><Plus className="size-5" aria-hidden="true" />{t('rem.add_time')}</button>}
              </div>
              <FieldError>{error?.field === 'times' && errorText(error)}</FieldError>
            </fieldset>
            <div className="grid gap-5 sm:grid-cols-2"><Field type="date" label={t('rem.start')} {...bind('startDate')} /><Field type="date" label={t('rem.end')} hint={t('rem.end_hint')} {...bind('endDate')} /></div>
            <div>
              <label className="flex cursor-pointer items-start gap-3 font-medium"><input type="checkbox" className="mt-0.5 size-6 shrink-0 accent-[#0a6f6c]" checked={form.prescribed} onChange={(e) => set({ prescribed: e.target.checked })} />{t('rem.prescribed')}</label>
              <FieldError>{error?.field === 'prescribed' && errorText(error)}</FieldError>
            </div>
            {error && !error.field && <Problem error={error} />}
            <div className="flex flex-wrap gap-3"><button className="btn btn-main">{t('rem.save')}</button><button type="button" className="btn btn-text" onClick={() => setForm(null)}>{t('cancel')}</button></div>
          </form>
        ) : <button type="button" className="btn btn-main" onClick={() => open()}><Plus className="size-5" aria-hidden="true" />{t('rem.add')}</button>}

        {!form && error && <div className="mt-5"><Problem error={error} /></div>}
        {loadError ? <div className="mt-6"><Problem error={loadError} retry={load} /></div> : !data ? <Loading /> : !data.reminders.length ? !form && <p className="mt-6 rounded-2xl bg-sky p-6">{t('rem.empty')}</p> : (
          <ul className="mt-8 divide-y divide-line border-y border-line">
            {data.reminders.map((r) => (
              <li key={r.id} className="flex flex-wrap items-center gap-x-5 gap-y-2 py-4">
                <div className="min-w-52 flex-1"><p className="text-lg font-semibold">{r.medicine}{!r.active && <span className="ml-2 font-normal text-soft">({t('rem.paused')})</span>}</p><p><strong>{r.times.join(', ')}</strong>{r.note && `, ${r.note}`}</p><p className="text-soft">{r.endDate ? t('rem.range', { a: date(r.startDate), b: date(r.endDate) }) : t('rem.from', { a: date(r.startDate) })}</p></div>
                <div className="flex flex-wrap gap-1">
                  <button type="button" className="btn btn-text min-h-10" onClick={() => run(() => api.put('/my/reminders/' + r.id, { ...r, active: !r.active, prescribed: true }))}>{t(r.active ? 'rem.pause' : 'rem.resume')}</button>
                  <button type="button" className="btn btn-text min-h-10" onClick={() => { open(r); window.scrollTo(0, 0) }}>{t('edit')}</button>
                  <button type="button" className="btn btn-text min-h-10" onClick={() => window.confirm(t('rem.confirm', { name: r.medicine })) && run(() => api.del('/my/reminders/' + r.id))}>{t('delete')}</button>
                </div>
              </li>
            ))}
          </ul>
        )}
      </div>
    </>
  )
}
