import { useEffect, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api'
import { BodyFigure } from '../components/BodyFigure'
import { Emergency } from '../components/Emergency'
import { ResultView } from '../components/ResultView'
import { Choices, Field, FieldError, Loading, Problem, VoiceButton } from '../components/ui'
import { EMPTY_DRAFT, useApp } from '../state'

const GROUPS = ['general', 'head', 'chest', 'stomach', 'pain']
export const HISTORY = ['diabetes', 'heart', 'asthma', 'bp', 'kidney', 'liver', 'pregnancy', 'immunity', 'allergy']

export default function Checker() {
  const { t, tx, errorText, catalog, catalogError, loadCatalog, draft, setDraft, clearDraft, user } = useApp()
  const [step, setStep] = useState(0)
  const [error, setError] = useState(null)
  const [busy, setBusy] = useState(false)
  const [save, setSave] = useState(true)
  const [outcome, setOutcome] = useState(null)       // {result, saved}
  const heading = useRef(null)
  const moved = useRef(false)
  const set = (changes) => { setError(null); setDraft((d) => ({ ...d, ...changes })) }

  // Start from what the person already told us in their profile.
  useEffect(() => {
    if (user) setDraft((d) => ({ ...d, age: d.age || String(user.age), history: d.history.length ? d.history : user.history, historyNote: d.historyNote || user.historyNote }))
  }, [user, setDraft])
  useEffect(() => {
    if (!moved.current) return
    window.scrollTo(0, 0)
    heading.current?.focus({ preventScroll: true })
  }, [step, outcome])
  useEffect(() => {
    if (error?.field) document.querySelector('[aria-invalid="true"], .error')?.scrollIntoView({ block: 'center' })
  }, [error])

  if (catalogError) return <div className="wrap py-16"><Problem error={catalogError} retry={loadCatalog} /></div>
  if (!catalog) return <Loading />

  const go = (n) => { moved.current = true; setError(null); setStep(n) }
  const restart = () => { clearDraft(); setOutcome(null); go(0) }
  const flagged = draft.redFlags.length > 0

  const afterSymptoms = async () => {
    const text = draft.text.trim()
    if (!text && !draft.symptoms.length) { setError({ field: 'symptoms', code: 'symptoms' }); return }
    if (!text) { go(2); return }
    setBusy(true)
    try {
      const found = await api.post('/extract', { text })
      setDraft((d) => ({ ...d, symptoms: [...new Set([...d.symptoms, ...found.symptoms])], redFlags: [...new Set([...d.redFlags, ...found.redFlags])] }))
      if (found.redFlags.length) { setBusy(false); return }
      if (!found.symptoms.length && !draft.symptoms.length) setError({ field: 'symptoms', code: 'symptoms_unclear' })
      else go(2)
    } catch (e) { setError(e) }
    setBusy(false)
  }

  const submit = async (e) => {
    e.preventDefault()
    setBusy(true)
    setError(null)
    try {
      const r = await api.post('/assess', { ...draft, save: !!user && save })
      moved.current = true
      setOutcome(r)
    } catch (err) {
      setError(err)
      if (['symptoms', 'text'].includes(err.field)) setStep(1)
    }
    setBusy(false)
  }

  if (outcome) {
    return (
      <div className="wrap py-8 sm:py-10">
        <div ref={heading} tabIndex={-1} className="outline-none">
          {outcome.result.type === 'emergency'
            ? <div className="mx-auto max-w-3xl"><Emergency data={outcome.result} onCancel={() => { setDraft((d) => ({ ...d, redFlags: [] })); setOutcome(null); go(1) }} /></div>
            : <ResultView result={outcome.result} saved={outcome.saved} onRestart={restart} />}
        </div>
      </div>
    )
  }
  if (busy && step === 2) return <Loading label={t('check.working')} />

  const symptomError = ['symptoms', 'text'].includes(error?.field) ? error : null
  return (
    <div className="wrap py-8 sm:py-10">
      <ol className="no-print mb-7 grid max-w-3xl grid-cols-3 gap-2" aria-label={t('check.progress')}>
        {['check.s1', 'check.s2', 'check.s3'].map((key, i) => (
          <li key={key} aria-current={i === step ? 'step' : undefined} className={`border-t-4 pt-2 leading-tight ${i <= step ? 'border-teal font-semibold' : 'border-line text-soft'}`}>{i + 1}. {t(key)}</li>
        ))}
      </ol>

      {flagged ? (
        <div className="mx-auto max-w-3xl">
          <Emergency data={{ ...catalog.emergency, flags: catalog.redFlags.filter((f) => draft.redFlags.includes(f.id)) }} onCancel={() => set({ redFlags: [] })} />
        </div>
      ) : step === 0 ? (
        <section className="max-w-3xl">
          <h1 ref={heading} tabIndex={-1} className="outline-none">{t('check.flags_title')}</h1>
          <p className="mt-3 text-lg text-soft">{t('check.flags_lead')}</p>
          <div className="mt-6 grid gap-2.5 sm:grid-cols-2">
            {catalog.redFlags.map((f) => (
              <label key={f.id} className="flex cursor-pointer items-start gap-3 rounded-xl border-2 border-line p-3.5 font-medium hover:border-alert has-focus-visible:border-alert">
                <input type="checkbox" className="mt-0.5 size-6 shrink-0 accent-[#b3231b]" checked={false} onChange={() => set({ redFlags: [f.id] })} />
                {tx(f.label)}
              </label>
            ))}
          </div>
          <button type="button" className="btn btn-main mt-7 min-h-14 px-8 text-lg" onClick={() => go(1)}>{t('check.none')}</button>
        </section>
      ) : step === 1 ? (
        <section>
          <h1 ref={heading} tabIndex={-1} className="outline-none">{t('check.symptoms_title')}</h1>
          <div className="mt-6 grid gap-10 lg:grid-cols-[1.6fr_1fr]">
            <div className="space-y-6">
              <div>
                <label htmlFor="describe" className="label">{t('check.describe')}</label>
                <textarea id="describe" rows={3} maxLength={1000} className="input" placeholder={t('check.describe_ph')} value={draft.text} onChange={(e) => set({ text: e.target.value })} aria-invalid={!!symptomError} aria-describedby="describe-e voice-note" />
                <div className="mt-3"><VoiceButton onText={(s) => setDraft((d) => ({ ...d, text: (d.text + ' ' + s).trim().slice(0, 1000) }))} /></div>
                <p id="voice-note" className="hint mt-1.5">{t('voice.note')}</p>
              </div>
              {GROUPS.map((g) => (
                <fieldset key={g}>
                  <legend className="label">{t('group.' + g)}</legend>
                  <div className="flex flex-wrap gap-2.5">
                    {catalog.symptoms.filter((s) => s.group === g).map((s) => (
                      <label key={s.id} className="chip cursor-pointer">
                        <input type="checkbox" className="sr-only" checked={draft.symptoms.includes(s.id)} onChange={() => set({ symptoms: draft.symptoms.includes(s.id) ? draft.symptoms.filter((x) => x !== s.id) : [...draft.symptoms, s.id] })} />
                        {tx(s.label)}
                      </label>
                    ))}
                  </div>
                </fieldset>
              ))}
            </div>
            <div className="self-start rounded-2xl bg-sky p-5 lg:sticky lg:top-24">
              <p className="mb-3 text-center text-lg font-semibold">{t('body.prompt')}</p>
              <BodyFigure />
            </div>
          </div>
          <FieldError id="describe-e">{symptomError && errorText(symptomError)}</FieldError>
          {error && !symptomError && <div className="mt-5"><Problem error={error} /></div>}
          <div className="mt-6 flex flex-wrap gap-3">
            <button type="button" className="btn btn-main min-h-14 px-8 text-lg" disabled={busy} onClick={afterSymptoms}>{t(busy ? 'check.reading' : 'check.next')}</button>
            <button type="button" className="btn btn-text" onClick={() => go(0)}>{t('back')}</button>
          </div>
        </section>
      ) : (
        <form noValidate onSubmit={submit} className="max-w-3xl">
          <h1 ref={heading} tabIndex={-1} className="outline-none">{t('check.details_title')}</h1>
          <p className="mt-3 text-lg"><strong>{t('check.chosen')}</strong> {catalog.symptoms.filter((s) => draft.symptoms.includes(s.id)).map((s) => tx(s.label)).join(', ')}{' '}
            <button type="button" className="font-semibold text-teal underline underline-offset-4" onClick={() => go(1)}>{t('change')}</button></p>
          <div className="mt-7 space-y-7">
            <Choices legend={t('check.duration')} name="duration" value={draft.duration} onChange={(v) => set({ duration: v })} error={error} options={['today', '1-2', '3-5', '5+'].map((v) => [v, t('dur.' + v)])} />
            <Choices legend={t('check.severity')} name="severity" hint={t('check.severity_hint')} value={draft.severity} onChange={(v) => set({ severity: v })} error={error} options={['mild', 'moderate', 'severe'].map((v) => [v, t('sev.' + v)])} />
            <div className="grid gap-6 sm:grid-cols-2">
              <div className="flex items-start gap-2.5">
                <Field className="flex-1" label={t('check.temp')} name="temperature" inputMode="decimal" autoComplete="off" hint={t('check.temp_hint')} error={error} value={draft.temperature} onChange={(e) => set({ temperature: e.target.value.replace(',', '.') })} />
                <div role="group" aria-label={t('check.unit')} className="mt-[2.1rem] flex rounded-xl border-2 border-line p-0.5">
                  {['C', 'F'].map((u) => <button key={u} type="button" aria-pressed={draft.unit === u} onClick={() => set({ unit: u })} className={`min-h-10 rounded-lg px-3 font-semibold ${draft.unit === u ? 'bg-teal text-white' : 'text-teal'}`}>°{u}</button>)}
                </div>
              </div>
              <Field label={t('check.age')} name="age" inputMode="numeric" autoComplete="off" hint={t('check.age_hint')} error={error} value={draft.age} onChange={(e) => set({ age: e.target.value })} />
            </div>
            <Choices multiple legend={t('check.history')} hint={t('check.history_hint')} name="history" value={draft.history} onChange={(v) => set({ history: v })} error={error} options={HISTORY.map((h) => [h, t('hist.' + h)])} />
            <Field as="textarea" rows={2} maxLength={500} label={t('check.note')} hint={t('check.note_hint')} name="historyNote" error={error} value={draft.historyNote} onChange={(e) => set({ historyNote: e.target.value })} />
            {user
              ? <label className="flex cursor-pointer items-start gap-3 font-medium"><input type="checkbox" className="mt-0.5 size-6 shrink-0 accent-[#0a6f6c]" checked={save} onChange={(e) => setSave(e.target.checked)} />{t('check.save')}</label>
              : <p className="hint">{t('check.guest')} <Link to="/login" state={{ from: '/check' }} className="font-semibold text-teal underline underline-offset-4">{t('nav.login')}</Link></p>}
          </div>
          {error && !error.field && <div className="mt-5"><Problem error={error} /></div>}
          <div className="mt-7 flex flex-wrap gap-3">
            <button className="btn btn-main min-h-14 px-8 text-lg">{t('check.submit')}</button>
            <button type="button" className="btn btn-text" onClick={() => go(1)}>{t('back')}</button>
          </div>
        </form>
      )}
      {(step > 0 || draft.symptoms.length > 0) && !flagged && draft !== EMPTY_DRAFT && <button type="button" className="btn btn-text no-print mt-6" onClick={restart}>{t('check.clear')}</button>}
    </div>
  )
}
