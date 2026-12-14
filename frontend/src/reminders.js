const pad = (n) => String(n).padStart(2, '0')
export const isoDay = (d = new Date()) => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`
export const isoTime = (d = new Date()) => `${pad(d.getHours())}:${pad(d.getMinutes())}`

/** Every dose time due today, in the user's own time zone. */
export function todaySlots(reminders, now = new Date()) {
  const day = isoDay(now)
  return reminders
    .filter((r) => r.active && r.startDate <= day && (!r.endDate || r.endDate >= day))
    .flatMap((r) => r.times.map((time) => ({ r, time, slot: `${day} ${time}`, taken: r.taken.includes(`${day} ${time}`), past: time <= isoTime(now) })))
    .sort((a, b) => a.time.localeCompare(b.time))
}
