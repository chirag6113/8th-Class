import { BellRing, X } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { api } from '../api'
import { todaySlots } from '../reminders'
import { useApp } from '../state'

/** Rings for medicine times while the website is open. */
export function ReminderBell() {
  const { user, t } = useApp()
  const [due, setDue] = useState([])
  const list = useRef([])
  const rung = useRef(new Set())

  useEffect(() => {
    if (!user) { list.current = []; rung.current = new Set(); setDue([]); return }
    const load = () => api.get('/my/reminders').then((r) => { list.current = r.reminders; tick() }).catch(() => {})
    const tick = () => {
      const now = new Date()
      const late = new Date(now - 30 * 60000)
      const fresh = todaySlots(list.current, now).filter((s) => {
        const [h, m] = s.time.split(':')
        const at = new Date(now); at.setHours(h, m, 0, 0)
        return s.past && !s.taken && at >= late && !rung.current.has(s.r.id + s.slot)
      })
      if (!fresh.length) return
      fresh.forEach((s) => {
        rung.current.add(s.r.id + s.slot)
        if (window.Notification?.permission === 'granted') {
          try { new Notification(t('rem.ring', { name: s.r.medicine }), { body: s.r.note || s.time, icon: '/logo.svg', tag: s.r.id + s.slot }) } catch { /* not available on this device */ }
        }
      })
      setDue((d) => [...d, ...fresh])
    }
    load()
    window.addEventListener('reminders-changed', load)
    const id = setInterval(tick, 15000)
    return () => { clearInterval(id); window.removeEventListener('reminders-changed', load) }
  }, [user?.id]) // eslint-disable-line

  if (!due.length) return null
  const drop = (s) => setDue((d) => d.filter((x) => x !== s))
  const take = async (s) => {
    try { await api.post(`/my/reminders/${s.r.id}/taken`, { slot: s.slot }); drop(s); window.dispatchEvent(new Event('reminders-changed')) } catch { /* stays on screen to try again */ }
  }
  return (
    <div role="alert" className="no-print fixed inset-x-4 bottom-4 z-40 space-y-3 sm:left-auto sm:w-96">
      {due.map((s) => (
        <div key={s.r.id + s.slot} className="rounded-2xl border-2 border-teal bg-white p-4 shadow-xl">
          <div className="flex items-start gap-3">
            <BellRing className="mt-0.5 size-6 shrink-0 text-teal" aria-hidden="true" />
            <p className="flex-1"><strong className="block text-lg leading-tight">{t('rem.ring', { name: s.r.medicine })}</strong>{s.time}{s.r.note && `, ${s.r.note}`}</p>
            <button type="button" className="p-1" aria-label={t('close')} onClick={() => drop(s)}><X className="size-5" aria-hidden="true" /></button>
          </div>
          <button type="button" className="btn btn-main mt-3 w-full" onClick={() => take(s)}>{t('rem.take')}</button>
        </div>
      ))}
    </div>
  )
}
