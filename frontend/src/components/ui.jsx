import { CircleAlert, Mic, Square, Volume2 } from 'lucide-react'
import { useId } from 'react'
import { useApp } from '../state'
import { useDictation, useReadAloud } from '../speech'

export function Loading({ label }) {
  const { t } = useApp()
  return (
    <div role="status" className="flex flex-col items-center gap-3 px-5 py-20 text-soft">
      <svg viewBox="0 0 200 60" className="w-44 text-teal" aria-hidden="true">
        <path className="pulse-line" d="M0 32h60l10-20 18 42 14-34 8 12h90" fill="none" stroke="currentColor" strokeWidth="5" strokeLinecap="round" strokeLinejoin="round" />
      </svg>
      <p className="font-medium">{label || t('loading')}</p>
    </div>
  )
}

export function Problem({ error, retry }) {
  const { t, errorText } = useApp()
  if (!error) return null
  return (
    <div role="alert" className="flex flex-wrap items-center gap-3 rounded-xl border-2 border-alert bg-alert-soft px-4 py-3 font-medium">
      <CircleAlert className="size-5 shrink-0 text-alert" aria-hidden="true" />
      <span className="flex-1">{errorText(error)}</span>
      {retry && <button type="button" className="btn btn-line min-h-10 py-1" onClick={retry}>{t('retry')}</button>}
    </div>
  )
}

export function FieldError({ id, children }) {
  return children ? <p id={id} className="error"><CircleAlert className="mt-0.5 size-4.5 shrink-0" aria-hidden="true" />{children}</p> : null
}

/** Labelled input. `error` is an ApiError-like object; it shows only on its own field. */
export function Field({ label, name, hint, error, as: Tag = 'input', className = '', children, ...rest }) {
  const { errorText } = useApp()
  const id = useId()
  const mine = error?.field === name ? error : null
  return (
    <div className={className}>
      <label htmlFor={id} className="label">{label}</label>
      <Tag id={id} name={name} className="input" aria-invalid={!!mine} aria-describedby={`${hint ? id + 'h ' : ''}${mine ? id + 'e' : ''}` || undefined} {...rest}>{children}</Tag>
      {hint && <p id={id + 'h'} className="hint mt-1">{hint}</p>}
      <FieldError id={id + 'e'}>{mine && errorText(mine)}</FieldError>
    </div>
  )
}

/** Radio or checkbox group drawn as chips. */
export function Choices({ legend, name, options, value, onChange, multiple, error, hint }) {
  const { errorText } = useApp()
  const mine = error?.field === name ? error : null
  const picked = (v) => (multiple ? value.includes(v) : value === v)
  return (
    <fieldset aria-describedby={mine ? name + '-e' : undefined}>
      <legend className="label">{legend}</legend>
      {hint && <p className="hint mb-2">{hint}</p>}
      <div className="flex flex-wrap gap-2.5">
        {options.map(([v, label]) => (
          <label key={v} className="chip cursor-pointer">
            <input type={multiple ? 'checkbox' : 'radio'} name={name} className="sr-only" checked={picked(v)}
              onChange={() => onChange(multiple ? (picked(v) ? value.filter((x) => x !== v) : [...value, v]) : v)} />
            {label}
          </label>
        ))}
      </div>
      <FieldError id={name + '-e'}>{mine && errorText(mine)}</FieldError>
    </fieldset>
  )
}

export function VoiceButton({ onText, compact }) {
  const { t, locale } = useApp()
  const { listening, problem, toggle } = useDictation(locale, onText)
  return (
    <div className={compact ? 'contents' : ''}>
      <button type="button" onClick={toggle} aria-pressed={listening} aria-label={compact ? t(listening ? 'voice.stop' : 'voice.start') : undefined}
        className={`btn ${listening ? 'btn-alert' : 'btn-line'} ${compact ? 'px-3.5' : ''}`}>
        {listening ? <Square className="size-5" aria-hidden="true" /> : <Mic className="size-5" aria-hidden="true" />}
        {!compact && t(listening ? 'voice.stop' : 'voice.start')}
      </button>
      <p role="status" className={`${compact ? 'order-last w-full' : 'mt-1.5'} text-[0.95rem] empty:hidden ${problem ? 'font-medium text-alert' : 'text-soft'}`}>
        {problem ? t(problem) : listening ? t('voice.listening') : ''}
      </p>
    </div>
  )
}

export function ListenButton({ text, className = 'btn btn-line' }) {
  const { t, locale } = useApp()
  const { speaking, toggle, supported } = useReadAloud(locale)
  if (!supported) return null
  return (
    <button type="button" className={className} onClick={() => toggle(text)} aria-pressed={speaking}>
      {speaking ? <Square className="size-5" aria-hidden="true" /> : <Volume2 className="size-5" aria-hidden="true" />}
      {t(speaking ? 'listen.stop' : 'listen.start')}
    </button>
  )
}

export function Source({ source }) {
  const { t } = useApp()
  if (!source) return null
  return <a href={source[1]} target="_blank" rel="noreferrer" className="text-[0.95rem] font-medium text-teal underline underline-offset-3">{t('source', { name: source[0] })}</a>
}

export function PageHead({ title, children }) {
  return (
    <div className="bg-sky">
      <div className="wrap py-10 sm:py-14">
        <h1>{title}</h1>
        {children && <div className="mt-3 max-w-[62ch] text-lg text-soft">{children}</div>}
      </div>
    </div>
  )
}
