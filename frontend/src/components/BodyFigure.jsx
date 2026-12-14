import { useState } from 'react'
import { useApp } from '../state'

// Each zone maps to a symptom, except the chest: chest pain is always an emergency sign.
const FRONT = [
  ['headache', <circle key="h" className="zone" cx="120" cy="50" r="35" />],
  ['sore_throat', <path key="t" className="zone" d="M106 82h28v15q8 6 16 8H90q8-2 16-8z" />],
  ['arm_pain', <g key="a"><path className="zone" d="M80 106q-24 4-28 34l-12 92q-2 16 10 17 11 1 14-13l20-84z" /><path className="zone" d="M160 106q24 4 28 34l12 92q2 16-10 17-11 1-14-13l-20-84z" /></g>],
  ['chest_pain', <path key="c" className="zone" d="M82 105h76q8 0 8 10l-5 58H79l-5-58q0-10 8-10z" />],
  ['stomach_pain', <path key="s" className="zone" d="M79 173h82l-1 34 6 42H74l6-42z" />],
  ['leg_pain', <g key="l"><path className="zone" d="M74 249h45l-5 190q-1 10 5 22 3 13-12 13H86q-10-1-6-14 4-9 3-20z" /><path className="zone" d="M166 249h-45l5 190q1 10-5 22-3 13 12 13h21q10-1 6-14-4-9-3-20z" /></g>],
  ['joint_pain', <g key="j"><ellipse className="zone" cx="99" cy="348" rx="15" ry="17" /><ellipse className="zone" cx="141" cy="348" rx="15" ry="17" /></g>],
]
const BACK = [
  ['headache', FRONT[0][1]],
  ['neck_pain', FRONT[1][1]],
  ['arm_pain', FRONT[2][1]],
  ['back_pain', <path key="b" className="zone" d="M82 105h76q8 0 8 10l-6 92 6 42H74l6-42-6-92q0-10 8-10z" />],
  ['leg_pain', FRONT[5][1]],
]

export function BodyFigure({ className = '' }) {
  const { t, tx, catalog, draft, setDraft } = useApp()
  const [side, setSide] = useState('front')
  const label = (id) => tx((id === 'chest_pain' ? catalog?.redFlags : catalog?.symptoms)?.find((s) => s.id === id)?.label) || id
  const on = (id) => (id === 'chest_pain' ? draft.redFlags : draft.symptoms).includes(id)
  const toggle = (id) => setDraft((d) => {
    const key = id === 'chest_pain' ? 'redFlags' : 'symptoms'
    return { ...d, [key]: d[key].includes(id) ? d[key].filter((x) => x !== id) : [...d[key], id] }
  })
  const zones = side === 'front' ? FRONT : BACK
  const picked = [...FRONT, BACK[1], BACK[3]].map(([id]) => id).filter((id, i, a) => on(id) && a.indexOf(id) === i)

  return (
    <div className={`flex flex-col items-center ${className}`}>
      <div className="flex rounded-full border-2 border-teal bg-white p-1" role="group" aria-label={t('body.side')}>
        {['front', 'back'].map((s) => (
          <button key={s} type="button" aria-pressed={side === s} onClick={() => setSide(s)} className={`min-h-10 rounded-full px-5 font-semibold ${side === s ? 'bg-teal text-white' : 'text-teal'}`}>{t('body.' + s)}</button>
        ))}
      </div>
      <svg viewBox="24 4 192 480" className="mt-4 h-[25rem] w-auto max-w-full sm:h-[29rem]" role="group" aria-label={t('body.label')}>
        <ellipse cx="120" cy="475" rx="82" ry="8" fill="#0b3a42" opacity=".12" />
        {zones.map(([id, shape]) => (
          <g key={id} className="zone-hit" role="button" tabIndex={0} aria-pressed={on(id)} aria-label={label(id)} data-alert={id === 'chest_pain'}
            onClick={() => toggle(id)} onKeyDown={(e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); toggle(id) } }}>
            <title>{label(id)}</title>
            {shape}
          </g>
        ))}
        <g pointerEvents="none" fill="none" stroke={on('headache') ? '#fff' : '#0b3a42'} strokeWidth="2.6" strokeLinecap="round">
          {side === 'front'
            ? <><path d="M107 47v3M133 47v3M110 63q10 8 20 0" /><path d="M86 43q6-26 34-27 29 1 34 27-16-2-25-13-14 14-43 13z" fill="#0b3a42" stroke="#0b3a42" /></>
            : <path d="M86 46q2-31 34-31t34 31q2 18-8 26H94q-10-8-8-26z" fill="#0b3a42" stroke="#0b3a42" />}
        </g>
        {side === 'back' && <path pointerEvents="none" d="M120 116v118M96 130q8 14 6 32M144 130q-8 14-6 32" fill="none" stroke={on('back_pain') ? '#fff' : '#0b3a42'} strokeWidth="2" strokeLinecap="round" opacity=".5" />}
      </svg>
      <p role="status" className="mt-2 min-h-7 text-center font-medium">{picked.length ? picked.map(label).join(', ') : <span className="text-soft">{t('body.empty')}</span>}</p>
    </div>
  )
}
