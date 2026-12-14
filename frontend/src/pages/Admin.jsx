// The admin panel itself is in English only. It edits content in all three languages.
import { useState } from 'react'
import { api } from '../api'
import { Field, FieldError, Loading, Problem, Source } from '../components/ui'
import { useApp } from '../state'
import { useLoad } from './Info'

const TABS = [['overview', 'Overview'], ['users', 'Users'], ['condition', 'Conditions'], ['symptom', 'Symptoms'], ['guidance', 'Guidance'], ['medicine', 'Medicines'], ['faq', 'FAQs and chatbot'], ['tip', 'Health tips'], ['messages', 'Messages']]
const LANGS = [['en', 'English'], ['hi', 'Hindi'], ['mr', 'Marathi']]
const NAMES = { label: 'Name', name: 'Name', causes: 'Common causes', summary: 'Plain-language explanation', text: 'Advice', use: 'What it is used for', precautions: 'Precautions', contraindications: 'Who should not take it', side_effects: 'Possible side effects', answer: 'Answer', title: 'Title', body: 'Text' }
const CATEGORIES = ['hygiene', 'prevention', 'nutrition', 'fitness', 'wellbeing']

export default function Admin() {
  const [tab, setTab] = useState('overview')
  return (
    <div className="wrap py-10" lang="en">
      <h1>Admin panel</h1>
      <p className="mt-2 max-w-[70ch] text-soft">You can manage accounts and wording. Emergency signs and matching rules are fixed in code, doses are rejected, and nobody’s health records are visible here.</p>
      <div className="mt-6 flex flex-wrap gap-2" role="group" aria-label="Sections">{TABS.map(([id, name]) => <button key={id} type="button" className="chip" aria-pressed={tab === id} onClick={() => setTab(id)}>{name}</button>)}</div>
      <div className="mt-8">{tab === 'overview' ? <Overview go={setTab} /> : tab === 'users' ? <Users /> : tab === 'messages' ? <Messages /> : <Content key={tab} type={tab} />}</div>
    </div>
  )
}

function Overview({ go }) {
  const { data, error, load } = useLoad('/admin/overview')
  if (error) return <Problem error={error} retry={load} />
  if (!data) return <Loading />
  const series = [['assessments', 'Assessments'], ['emergencies', 'Emergency alerts'], ['chats', 'Chat questions'], ['chatsUnanswered', 'Unanswered chats'], ['reports', 'Reports explained']]
  const total = (k) => data.daily.reduce((s, d) => s + d[k], 0)
  return (
    <div className="space-y-10">
      <dl className="grid gap-x-8 gap-y-5 sm:grid-cols-2 lg:grid-cols-4">
        {[['Registered users', data.users], ['New this week', data.newUsers], ['Database response', `${data.databaseMs} ms`]].map(([k, v]) => <div key={k} className="border-t-4 border-teal pt-2"><dt className="text-soft">{k}</dt><dd className="text-3xl font-bold">{v}</dd></div>)}
        <div className="border-t-4 border-teal pt-2"><dt className="text-soft">Unread messages</dt><dd className="text-3xl font-bold">{data.unread}{data.unread > 0 && <button type="button" className="btn btn-text text-base" onClick={() => go('messages')}>Open</button>}</dd></div>
      </dl>
      {data.unreviewed > 0 && <p className="rounded-2xl bg-amber-soft p-5"><strong>{data.unreviewed} content items have not been checked by a clinician.</strong> Ask a qualified doctor to read them, then enter their name on each item. Visitors see this status next to each possible cause.</p>}
      <section>
        <h2>Last 14 days</h2>
        <p className="hint">Anonymous daily totals. No user or health details are recorded.</p>
        <div className="mt-4 overflow-x-auto" tabIndex={0} role="region" aria-label="Daily activity">
          <table className="w-full min-w-[40rem] text-right tabular-nums">
            <thead><tr className="border-b-2 border-ink"><th className="py-2 text-left">Date</th>{series.map(([k, n]) => <th key={k} className="py-2 pl-4">{n}</th>)}</tr></thead>
            <tbody>{[...data.daily].reverse().map((d) => <tr key={d.date} className="border-b border-line"><th scope="row" className="py-1.5 text-left font-medium">{new Date(d.date + 'T00:00').toLocaleDateString('en-IN', { day: 'numeric', month: 'short' })}</th>{series.map(([k]) => <td key={k} className={`py-1.5 pl-4 ${d[k] ? '' : 'text-soft'}`}>{d[k]}</td>)}</tr>)}</tbody>
            <tfoot><tr className="font-bold"><th scope="row" className="py-2 text-left">Total</th>{series.map(([k]) => <td key={k} className="py-2 pl-4">{total(k)}</td>)}</tr></tfoot>
          </table>
        </div>
      </section>
      <section>
        <h2>Recent errors</h2>
        {data.errors.length ? <ul className="mt-3 divide-y divide-line border-y border-line">{data.errors.map((e, i) => <li key={i} className="py-2">{new Date(e.at).toLocaleString('en-IN')}: <strong>{e.kind}</strong> on {e.path}</li>)}</ul> : <p className="mt-2">No errors in the last 30 days.</p>}
      </section>
    </div>
  )
}

function Users() {
  const { user } = useApp()
  const [q, setQ] = useState('')
  const [query, setQuery] = useState('')
  const { data, error, load } = useLoad('/admin/users?q=' + encodeURIComponent(query))
  const [problem, setProblem] = useState(null)
  const run = async (fn) => { setProblem(null); try { await fn(); load() } catch (e) { setProblem(e) } }
  return (
    <section>
      <form className="flex flex-wrap items-end gap-2.5" onSubmit={(e) => { e.preventDefault(); setQuery(q) }}><div><label className="label" htmlFor="uq">Search by name or email</label><input id="uq" className="input w-72 max-w-full" value={q} onChange={(e) => setQ(e.target.value)} /></div><button className="btn btn-main">Search</button></form>
      {problem && <div className="mt-4"><Problem error={problem} /></div>}
      {error ? <div className="mt-4"><Problem error={error} retry={load} /></div> : !data ? <Loading /> : !data.users.length ? <p className="mt-6">No users match that search.</p> : (
        <ul className="mt-6 divide-y divide-line border-y border-line">
          {data.users.map((u) => (
            <li key={u.id} className="flex flex-wrap items-center gap-x-5 gap-y-1 py-3">
              <div className="min-w-56 flex-1"><p className="font-semibold">{u.name}{u.role === 'admin' && ' (administrator)'}{u.disabled && <span className="text-alert"> (blocked)</span>}</p><p className="break-all text-soft">{u.email}, joined {new Date(u.createdAt).toLocaleDateString('en-IN')}</p></div>
              {u.id === user.id ? <span className="text-soft">This is you</span> : <div className="flex gap-1">
                <button type="button" className="btn btn-text min-h-10" onClick={() => run(() => api.put('/admin/users/' + u.id, { disabled: !u.disabled }))}>{u.disabled ? 'Unblock' : 'Block'}</button>
                <button type="button" className="btn btn-text min-h-10" onClick={() => window.confirm(`Delete ${u.name}’s account and all their saved records? This cannot be undone.`) && run(() => api.del('/admin/users/' + u.id))}>Delete</button>
              </div>}
            </li>
          ))}
        </ul>
      )}
    </section>
  )
}

function Content({ type }) {
  const { data, setData, error, load } = useLoad('/admin/content/' + type)
  const [open, setOpen] = useState(null)
  const [find, setFind] = useState('')
  if (error) return <Problem error={error} retry={load} />
  if (!data) return <Loading />
  const main = Object.keys(data.items[0]?.fields || { title: 1 })[0]
  const heading = (i) => i.questions?.en?.[0] || i.fields[main]?.en
  const blank = () => {
    const empty = { en: '', hi: '', mr: '' }
    return type === 'faq' ? { fields: { answer: empty }, questions: { en: [], hi: [], mr: [] }, show: true, reviewedBy: '' } : { fields: { title: empty, body: empty }, category: 'prevention', reviewedBy: '' }
  }
  const saved = (item) => { setData({ ...data, items: open.key ? data.items.map((i) => (i.key === item.key ? item : i)) : [...data.items, item] }); setOpen(null) }
  if (open) return <Editor type={type} item={open} title={open.key ? heading(open) : 'New item'} onCancel={() => setOpen(null)} onSaved={saved} onDeleted={data.canCreate && open.key ? () => { setOpen(null); load() } : null} />
  const items = data.items.filter((i) => JSON.stringify(i.fields).toLowerCase().includes(find.toLowerCase()) || heading(i)?.toLowerCase().includes(find.toLowerCase()))
  return (
    <section>
      <div className="flex flex-wrap items-end justify-between gap-3"><div><label className="label" htmlFor="cf">Find in this list</label><input id="cf" className="input w-72 max-w-full" value={find} onChange={(e) => setFind(e.target.value)} /></div>{data.canCreate && <button type="button" className="btn btn-main" onClick={() => setOpen(blank())}>Add new</button>}</div>
      <ul className="mt-5 divide-y divide-line border-y border-line">
        {items.map((i) => <li key={i.key} className="flex flex-wrap items-center gap-x-5 gap-y-1 py-3"><div className="min-w-56 flex-1"><p className="font-semibold">{heading(i)}</p><p className={`text-[0.95rem] ${i.reviewedBy ? 'text-leaf' : 'text-soft'}`}>{i.reviewedBy ? `Reviewed by ${i.reviewedBy}` : 'Not yet reviewed by a clinician'}</p></div><button type="button" className="btn btn-text min-h-10" aria-label={`Edit ${heading(i)}`} onClick={() => setOpen(i)}>Edit</button></li>)}
      </ul>
      {!items.length && <p className="mt-4">Nothing matches.</p>}
    </section>
  )
}

function Editor({ type, item, title, onCancel, onSaved, onDeleted }) {
  const { errorText } = useApp()
  const [form, setForm] = useState({ ...item, reviewedBy: item.reviewedBy || '', questions: item.questions && Object.fromEntries(LANGS.map(([l]) => [l, (item.questions[l] || []).join('\n')])) })
  const [error, setError] = useState(null)
  const setText = (f, l, v) => setForm({ ...form, fields: { ...form.fields, [f]: { ...form.fields[f], [l]: v } } })
  const submit = async (e) => {
    e.preventDefault(); setError(null)
    const data = { ...form, questions: form.questions && Object.fromEntries(LANGS.map(([l]) => [l, form.questions[l].split('\n')])) }
    try { onSaved((item.key ? await api.put(`/admin/content/${type}/${item.key}`, data) : await api.post('/admin/content/' + type, data)).item) } catch (err) { setError(err) }
  }
  const remove = async () => { if (window.confirm(`Delete “${title}”? This cannot be undone.`)) try { await api.del(`/admin/content/${type}/${item.key}`); onDeleted() } catch (e) { setError(e) } }
  return (
    <form noValidate onSubmit={submit} className="space-y-7">
      <h2>{title}</h2>
      {item.source && <Source source={item.source} />}
      {form.questions && <fieldset><legend className="label">Ways people ask this, one per line. The first line is shown on the website.</legend><div className="grid gap-4 lg:grid-cols-3">{LANGS.map(([l, n]) => <Field key={l} as="textarea" rows={4} lang={l} label={n} name={`questions.${l}`} error={error} value={form.questions[l]} onChange={(e) => setForm({ ...form, questions: { ...form.questions, [l]: e.target.value } })} />)}</div></fieldset>}
      {Object.keys(form.fields).map((f) => <fieldset key={f}><legend className="label">{NAMES[f]}</legend><div className="grid gap-4 lg:grid-cols-3">{LANGS.map(([l, n]) => <Field key={l} as="textarea" lang={l} rows={['label', 'name', 'title'].includes(f) ? 2 : 5} label={n} name={`${f}.${l}`} error={error} value={form.fields[f][l] || ''} onChange={(e) => setText(f, l, e.target.value)} />)}</div></fieldset>)}
      {type === 'tip' && <Field as="select" label="Category" name="category" error={error} value={form.category} onChange={(e) => setForm({ ...form, category: e.target.value })}>{CATEGORIES.map((c) => <option key={c}>{c}</option>)}</Field>}
      {type === 'faq' && <label className="flex items-center gap-3 font-medium"><input type="checkbox" className="size-6 accent-[#0a6f6c]" checked={!!form.show} onChange={(e) => setForm({ ...form, show: e.target.checked })} />Show on the About page as well as in the chatbot</label>}
      <Field label="Reviewed by (name of the qualified clinician)" name="reviewedBy" hint="Leave this blank unless a clinician has really checked this text. Clear it if you change the medical meaning." error={error} value={form.reviewedBy} onChange={(e) => setForm({ ...form, reviewedBy: e.target.value })} />
      {error && (error.field ? <FieldError>{errorText(error)} ({error.field})</FieldError> : <Problem error={error} />)}
      <div className="flex flex-wrap gap-3"><button className="btn btn-main">Save changes</button><button type="button" className="btn btn-text" onClick={onCancel}>Cancel</button>{onDeleted && <button type="button" className="btn btn-text ml-auto text-alert" onClick={remove}>Delete</button>}</div>
    </form>
  )
}

function Messages() {
  const { data, error, load } = useLoad('/admin/messages')
  const [problem, setProblem] = useState(null)
  if (error) return <Problem error={error} retry={load} />
  if (!data) return <Loading />
  if (!data.messages.length) return <p>No messages yet. They arrive here from the Contact page.</p>
  const mark = async (m) => { setProblem(null); try { await api.put('/admin/messages/' + m.id, { done: !m.done }); load() } catch (e) { setProblem(e) } }
  return <><Problem error={problem} /><ul className="divide-y divide-line border-y border-line">{data.messages.map((m) => <li key={m.id} className={`py-4 ${m.done ? 'text-soft' : ''}`}><p className="font-semibold">{m.name}, <a className="underline" href={`mailto:${m.email}`}>{m.email}</a></p><p className="max-w-[75ch] whitespace-pre-wrap">{m.message}</p><button type="button" className="btn btn-text min-h-10 px-0" onClick={() => mark(m)}>{m.done ? 'Mark as open' : 'Mark as handled'}</button></li>)}</ul></>
}
