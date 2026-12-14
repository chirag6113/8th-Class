import L from 'leaflet'
import 'leaflet/dist/leaflet.css'
import { LocateFixed } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { Loading, PageHead } from '../components/ui'
import { useApp } from '../state'

const SERVERS = ['https://overpass-api.de/api/interpreter', 'https://overpass.kumi.systems/api/interpreter']
const km = (a, b) => {
  const r = Math.PI / 180, h = Math.sin(((b.lat - a.lat) * r) / 2) ** 2 + Math.cos(a.lat * r) * Math.cos(b.lat * r) * Math.sin(((b.lon - a.lon) * r) / 2) ** 2
  return 12742 * Math.asin(Math.sqrt(h))
}
const escape = (s) => Object.assign(document.createElement('i'), { textContent: s }).innerHTML

const tidy = (spot, places) => {
  const seen = new Set()
  return places.filter((p) => p.name && p.lat).map((p) => ({ ...p, km: km(spot, p) })).sort((a, b) => a.km - b.km)
    .filter((p) => { const k = `${p.name}${p.lat.toFixed(3)}${p.lon.toFixed(3)}`; return !seen.has(k) && seen.add(k) }).slice(0, 30)
}
const details = (g) => ({ names: { en: g['name:en'], hi: g['name:hi'], mr: g['name:mr'] }, emergency: g.emergency === 'yes', phone: (g.phone || g['contact:phone'] || '').split(';')[0] })
const getJson = async (url, options) => {
  const res = await fetch(url, { signal: AbortSignal.timeout(12000), ...options })
  if (!res.ok) throw new Error(res.status)
  return res.json()         // a busy server sends an HTML page, which fails here
}

/** Complete OpenStreetMap data, from public servers that are sometimes overloaded. */
async function fromOverpass(spot, radius) {
  const data = `[out:json][timeout:10];nwr["amenity"~"^(hospital|clinic|doctors)$"](around:${radius},${spot.lat},${spot.lon});out center 80;`
  let last
  for (const url of SERVERS) {
    try {
      const { elements } = await getJson(url, { method: 'POST', body: new URLSearchParams({ data }) })
      return elements.map((p) => {
        const g = p.tags || {}
        return { id: p.type + p.id, lat: p.lat ?? p.center?.lat, lon: p.lon ?? p.center?.lon, name: g.name, kind: g.amenity, address: [g['addr:street'], g['addr:suburb'], g['addr:city']].filter(Boolean).join(', '), ...details(g) }
      })
    } catch (e) { last = e }
  }
  throw last
}

/** Backup: OpenStreetMap's place search. Fewer results, but rarely busy. */
async function fromSearch(spot, radius) {
  const dy = radius / 111000, dx = dy / Math.cos((spot.lat * Math.PI) / 180)
  const all = []
  for (const q of ['hospital', 'clinic']) {
    if (all.length || q === 'clinic') await new Promise((r) => setTimeout(r, 1100))    // their limit is one request a second
    const found = await getJson('https://nominatim.openstreetmap.org/search?' + new URLSearchParams({ q, format: 'jsonv2', limit: 40, bounded: 1, extratags: 1, namedetails: 1, viewbox: [spot.lon - dx, spot.lat + dy, spot.lon + dx, spot.lat - dy].join(',') }))
    all.push(...found.filter((p) => ['hospital', 'clinic', 'doctors'].includes(p.type)).map((p) => ({
      id: p.osm_type + p.osm_id, lat: +p.lat, lon: +p.lon, name: p.name, kind: p.type, address: p.display_name.split(', ').slice(1, 4).join(', '), ...details({ ...p.namedetails, ...p.extratags }) })))
  }
  return all
}

async function findNear(spot) {
  for (const radius of [5000, 20000]) {
    const found = tidy(spot, await fromOverpass(spot, radius).catch(() => fromSearch(spot, radius)))
    if (found.length >= 3 || radius === 20000) return found
  }
}

export default function Hospitals() {
  const { t, lang } = useApp()
  const [spot, setSpot] = useState(null)
  const [places, setPlaces] = useState(null)
  const [busy, setBusy] = useState(false)
  const [problem, setProblem] = useState(null)
  const [town, setTown] = useState('')
  const box = useRef(null), map = useRef(null), layer = useRef(null)

  const search = async (at) => {
    setSpot(at); setProblem(null); setPlaces(null); setBusy(true)
    try { setPlaces(await findNear(at)) } catch { setProblem('hosp.e_service') }
    setBusy(false)
  }
  const locate = () => {
    if (!navigator.geolocation) { setProblem('hosp.e_location'); return }
    setBusy(true); setProblem(null)
    navigator.geolocation.getCurrentPosition((p) => search({ lat: +p.coords.latitude.toFixed(4), lon: +p.coords.longitude.toFixed(4) }),
      () => { setBusy(false); setProblem('hosp.e_location') }, { timeout: 15000, maximumAge: 300000 })
  }
  const byTown = async (e) => {
    e.preventDefault()
    if (!town.trim()) return
    setBusy(true); setProblem(null)
    try {
      const res = await fetch('https://nominatim.openstreetmap.org/search?' + new URLSearchParams({ q: town, format: 'json', limit: 1, countrycodes: 'in' }), { signal: AbortSignal.timeout(15000) })
      if (!res.ok) throw new Error(res.status)
      const [hit] = await res.json()
      if (hit) { await search({ lat: +hit.lat, lon: +hit.lon }); return }
      setProblem('hosp.e_town')
    } catch { setProblem('hosp.e_service') }
    setBusy(false)
  }

  useEffect(() => {
    if (!places || !box.current) return
    if (!map.current) {
      map.current = L.map(box.current, { scrollWheelZoom: false })
      L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', { maxZoom: 19, attribution: '© OpenStreetMap contributors' }).addTo(map.current)
      layer.current = L.layerGroup().addTo(map.current)
    }
    layer.current.clearLayers()
    L.circleMarker([spot.lat, spot.lon], { radius: 9, color: '#fff', weight: 3, fillColor: '#1666c5', fillOpacity: 1 }).bindTooltip(t('hosp.you')).addTo(layer.current)
    places.forEach((p) => L.circleMarker([p.lat, p.lon], { radius: 8, color: '#fff', weight: 2, fillColor: p.kind === 'hospital' ? '#b3231b' : '#0a6f6c', fillOpacity: 1 }).bindPopup(`<strong>${escape(p.name)}</strong>`).addTo(layer.current))
    map.current.fitBounds(L.latLngBounds([[spot.lat, spot.lon], ...places.slice(0, 10).map((p) => [p.lat, p.lon])]).pad(0.15), { maxZoom: 15 })
  }, [places, spot, t])
  useEffect(() => () => map.current?.remove(), [])

  return (
    <>
      <PageHead title={t('tool.hospitals')}><p>{t('hosp.lead')}</p></PageHead>
      <div className="wrap py-10">
        <div className="flex flex-wrap items-end gap-x-6 gap-y-4">
          <button type="button" className="btn btn-main" onClick={locate} disabled={busy}><LocateFixed className="size-5" aria-hidden="true" />{t('hosp.locate')}</button>
          <form onSubmit={byTown} className="flex flex-wrap items-end gap-2.5"><div><label htmlFor="town" className="label">{t('hosp.town')}</label><input id="town" className="input w-64 max-w-full" maxLength={100} value={town} onChange={(e) => setTown(e.target.value)} /></div><button className="btn btn-line" disabled={busy}>{t('hosp.search')}</button></form>
        </div>
        <p className="hint mt-3">{t('hosp.privacy')}</p>
        {problem && <div role="alert" className="mt-5 rounded-xl border-2 border-alert bg-alert-soft px-4 py-3 font-medium">{t(problem)} <a className="text-teal underline underline-offset-4" target="_blank" rel="noreferrer" href="https://www.google.com/maps/search/hospitals+near+me">{t('hosp.google')}</a></div>}
        {busy && <Loading label={t('hosp.busy')} />}
        {places && !busy && (places.length ? <p role="status" className="mt-7 text-lg font-semibold">{t('hosp.found', { n: places.length })}</p> : <p role="status" className="mt-7 rounded-2xl bg-sky p-6">{t('hosp.none')}</p>)}
        <div className={`mt-4 gap-8 lg:grid-cols-[1fr_1.1fr] ${places?.length && !busy ? 'grid' : 'hidden'}`}>
          <ul className="order-2 divide-y divide-line border-y border-line lg:order-1 lg:max-h-[34rem] lg:overflow-y-auto" tabIndex={0} aria-label={t('tool.hospitals')}>
            {places?.map((p) => (
              <li key={p.id} className="py-3.5 pr-2">
                <div className="flex items-baseline justify-between gap-3"><h2 className="text-lg font-semibold sm:text-lg">{p.names[lang] || p.name}</h2><span className="font-semibold whitespace-nowrap">{p.km.toFixed(1)} {t('hosp.km')}</span></div>
                <p className="text-soft">{t('hosp.' + p.kind)}{p.emergency && `, ${t('hosp.emergency')}`}{p.address && `. ${p.address}`}</p>
                <div className="flex flex-wrap gap-x-5">{p.phone && <a href={`tel:${p.phone.replace(/[^\d+]/g, '')}`} className="py-1.5 font-semibold text-teal underline underline-offset-4">{p.phone}</a>}<a href={`https://www.google.com/maps/dir/?api=1&destination=${p.lat},${p.lon}`} target="_blank" rel="noreferrer" className="py-1.5 font-semibold text-teal underline underline-offset-4">{t('hosp.directions')}</a></div>
              </li>
            ))}
          </ul>
          <div ref={box} className="order-1 h-80 rounded-2xl bg-sky lg:order-2 lg:h-[34rem]" role="region" aria-label={t('hosp.map')} />
        </div>
      </div>
    </>
  )
}
