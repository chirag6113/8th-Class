import { useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api'
import { Emergency } from '../components/Emergency'
import { Choices, Loading, Problem } from '../components/ui'
import { todaySlots } from '../reminders'
import { useApp } from '../state'
import { useLoad } from './Info'

const TONE = { self: 'bg-mint', doctor: 'bg-amber-soft', today: 'bg-amber-soft ring-2 ring-[#d58a00]' }

function FollowUp({ item, done }) {
  const { t, tx, date, catalog } = useApp()
  const [status, setStatus] = useState('')
  const [flags, setFlags] = useState([])
  const [reply, setReply] = useState(null)
  const [error, setError] = useState(null)
  const send = async (e) => {
    e.preventDefault(); setError(null)
    try { setReply(await api.post(`/my/assessments/${item.id}/follow-up`, { status, redFlags: flags })) } catch (err) { setError(err) }
  }
  if (reply?.emergency) return <Emergency data={reply.emergency} />
  if (reply) return <div role="status" className="rounded-2xl bg-mint p-5 sm:p-7"><p className="text-lg font-semibold">{tx(reply.advice)}</p><div className="mt-3 flex flex-wrap gap-3">{reply.status !== 'better' && <Link to="/check" className="btn btn-main">{t('fu.again')}</Link>}<button type="button" className="btn btn-text" onClick={done}>{t('close')}</button></div></div>
  return (
    <form onSubmit={send} className="rounded-2xl border-2 border-teal p-5 sm:p-7">
      <h2>{t('fu.title')}</h2>
      <p className="mt-1 text-soft">{t('fu.about', { date: date(item.createdAt) })} {item.symptoms.map(tx).join(', ')}</p>
      <div className="mt-5 space-y-5">
        <Choices legend={t('fu.ask')} name="status" value={status} onChange={setStatus} error={error} options={['better', 'same', 'worse'].map((s) => [s, t('fu.' + s)])} />
        {catalog && <details><summary className="font-semibold">{t('fu.signs')}</summary><div className="mt-3"><Choices multiple legend={t('fu.signs_pick')} name="redFlags" value={flags} onChange={setFlags} options={catalog.redFlags.map((f) => [f.id, tx(f.label)])} /></div></details>}
      </div>
      {error && !error.field && <div className="mt-4"><Problem error={error} /></div>}
      <button className="btn btn-main mt-5">{t('fu.send')}</button>
    </form>
  )
}

export default function Dashboard() {
  const { t, tx, user, date, locale } = useApp()
  const list = useLoad('/my/assessments'), meds = useLoad('/my/reminders'), tips = useLoad('/tips')
  const [all, setAll] = useState(false)
  const items = list.data?.assessments
  const due = items?.find((a) => a.followUp.due)
  const slots = meds.data ? todaySlots(meds.data.reminders) : []
  const day = Math.floor(Date.now() / 86400000)
  const pool = tips.data ? (tips.data.tips.some((x) => x.why) ? tips.data.tips.filter((x) => x.why) : tips.data.tips) : []
  const tip = pool[day % (pool.length || 1)]

  const remove = async (id) => {
    if (!window.confirm(t('hist.confirm'))) return
    try { await api.del('/my/assessments/' + id); list.load() } catch (e) { window.alert(t('err.server_error')) }
  }
  const take = async (s) => {
    try {
      const { reminder } = await api.post(`/my/reminders/${s.r.id}/taken`, { slot: s.slot, taken: !s.taken })
      meds.setData({ reminders: meds.data.reminders.map((r) => (r.id === reminder.id ? reminder : r)) })
      window.dispatchEvent(new Event('reminders-changed'))
    } catch { meds.load() }
  }

  return (
    <div className="wrap py-10">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div><h1>{t('dash.hello', { name: user.name.split(' ')[0] })}</h1><p className="mt-2 text-lg text-soft">{date(new Date(), { weekday: 'long', day: 'numeric', month: 'long' })}</p></div>
        <div className="flex flex-wrap gap-2.5"><Link to="/check" className="btn btn-main">{t('home.cta')}</Link>{user.role === 'admin' && <Link to="/admin" className="btn btn-line">{t('nav.admin')}</Link>}</div>
      </div>

      {due && <div className="mt-8"><FollowUp key={due.id} item={due} done={list.load} /></div>}

      <div className="mt-10 grid gap-10 lg:grid-cols-[1.7fr_1fr]">
        <section>
          <h2>{t('dash.history')}</h2>
          {list.error ? <div className="mt-4"><Problem error={list.error} retry={list.load} /></div> : !items ? <Loading /> : !items.length
            ? <p className="mt-4 rounded-2xl bg-sky p-6">{t('dash.empty')}</p>
            : <ul className="mt-4 divide-y divide-line border-y border-line">
              {(all ? items : items.slice(0, 5)).map((a) => (
                <li key={a.id} className="flex flex-wrap items-start gap-x-5 gap-y-2 py-4">
                  <time dateTime={a.createdAt} className="w-24 shrink-0 font-semibold">{new Date(a.createdAt).toLocaleDateString(locale, { day: 'numeric', month: 'short' })}<span className="block font-normal text-soft">{new Date(a.createdAt).toLocaleTimeString(locale, { hour: 'numeric', minute: '2-digit' })}</span></time>
                  <div className="min-w-48 flex-1">
                    <p className="text-lg font-semibold">{a.symptoms.map(tx).join(', ')}</p>
                    <p className={`mt-1 w-fit rounded-md px-2 py-0.5 text-[0.95rem] font-medium ${TONE[a.level]}`}>{tx(a.title)}</p>
                    {a.followUp.status && <p className="mt-1 text-soft">{t('fu.answer')} {t('fu.' + a.followUp.status)}</p>}
                  </div>
                  <div className="flex gap-1"><Link to={`/history/${a.id}`} className="btn btn-text min-h-10">{t('view')}</Link><button type="button" className="btn btn-text min-h-10" onClick={() => remove(a.id)}>{t('delete')}</button></div>
                </li>
              ))}
            </ul>}
          {items?.length > 5 && <button type="button" className="btn btn-text mt-2" onClick={() => setAll(!all)}>{t(all ? 'dash.less' : 'dash.all', { n: items.length })}</button>}
        </section>

        <div className="space-y-8">
          <section className="rounded-2xl bg-sky p-5 sm:p-6">
            <h2 className="text-xl sm:text-xl">{t('dash.meds')}</h2>
            {meds.error ? <Problem error={meds.error} retry={meds.load} /> : !slots.length ? <p className="mt-2">{t('dash.no_meds')}</p>
              : <ul className="mt-3 space-y-2">{slots.map((s) => <li key={s.r.id + s.time}><label className="flex cursor-pointer items-center gap-3 rounded-xl bg-white px-3.5 py-2.5"><input type="checkbox" className="size-6 accent-[#0a6f6c]" checked={s.taken} onChange={() => take(s)} /><span className="w-13 font-bold">{s.time}</span><span className={s.taken ? 'line-through' : ''}>{s.r.medicine}</span></label></li>)}</ul>}
            <Link to="/reminders" className="btn btn-text mt-2 px-0">{t('dash.manage_meds')}</Link>
          </section>
          {tip && <section className="rounded-2xl bg-mint p-5 sm:p-6"><h2 className="text-xl sm:text-xl">{t('dash.tip')}</h2><p className="mt-2 text-lg font-semibold">{tx(tip.title)}</p><p>{tx(tip.body)}</p></section>}
          <section className="border-t-2 border-line pt-5">
            <h2 className="text-xl sm:text-xl">{t('dash.info')}</h2>
            <dl className="mt-2 grid grid-cols-[auto_1fr] gap-x-5 gap-y-1.5">
              <dt className="text-soft">{t('f.age')}</dt><dd>{user.age}</dd>
              <dt className="text-soft">{t('check.history')}</dt><dd>{user.history.length ? user.history.map((h) => t('hist.' + h)).join(', ') : t('none')}</dd>
              <dt className="text-soft">{t('prof.contact')}</dt><dd>{user.emergencyPhone ? `${user.emergencyName} ${user.emergencyPhone}` : t('none')}</dd>
            </dl>
            <Link to="/profile" className="btn btn-text mt-1 px-0">{t('dash.edit')}</Link>
          </section>
        </div>
      </div>
    </div>
  )
}
