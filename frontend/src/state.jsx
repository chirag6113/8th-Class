import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'
import { api } from './api'
import { STRINGS } from './strings'

const LANGS = ['en', 'hi', 'mr']
const LOCALES = { en: 'en-IN', hi: 'hi-IN', mr: 'mr-IN' }
const Ctx = createContext(null)
export const useApp = () => useContext(Ctx)

const read = (key, fallback) => { try { return localStorage.getItem(key) || fallback } catch { return fallback } }
const write = (key, value) => { try { localStorage.setItem(key, value) } catch { /* private mode */ } }

export const EMPTY_DRAFT = { redFlags: [], symptoms: [], text: '', duration: '', severity: '', temperature: '', unit: 'C', age: '', history: [], historyNote: '' }

export function AppProvider({ children }) {
  const [lang, setLangState] = useState(() => (LANGS.includes(read('sh-lang')) ? read('sh-lang') : 'en'))
  const [size, setSize] = useState(() => read('sh-size', 'normal'))
  const [contrast, setContrast] = useState(() => read('sh-contrast', 'normal'))
  const [user, setUser] = useState(undefined)         // undefined = still checking
  const [catalog, setCatalog] = useState(null)
  const [catalogError, setCatalogError] = useState(null)
  const [draft, setDraft] = useState(EMPTY_DRAFT)     // kept in memory only, never on disk

  useEffect(() => { document.documentElement.lang = lang; write('sh-lang', lang) }, [lang])
  useEffect(() => { document.documentElement.dataset.size = size; write('sh-size', size) }, [size])
  useEffect(() => { document.documentElement.dataset.contrast = contrast; write('sh-contrast', contrast) }, [contrast])

  const loadCatalog = useCallback(() => {
    setCatalogError(null)
    api.get('/catalog').then(setCatalog).catch(setCatalogError)
  }, [])
  useEffect(() => {
    loadCatalog()
    api.get('/auth/me').then((r) => setUser(r.user)).catch(() => setUser(null))
  }, [loadCatalog])

  const value = useMemo(() => {
    const i = LANGS.indexOf(lang)
    const t = (key, vars) => {
      let s = STRINGS[key]?.[i] ?? STRINGS[key]?.[0] ?? key
      for (const k in vars) s = s.replace(`{${k}}`, vars[k])
      return s
    }
    const tx = (x) => (x ? x[lang] || x.en || '' : '')         // text that came from the server
    const errorText = (e) => (e?.code && STRINGS['err.' + e.code] ? t('err.' + e.code) : STRINGS['err.' + e?.kind] ? t('err.' + e.kind) : t('err.server_error'))
    const date = (d, opts = { day: 'numeric', month: 'short', year: 'numeric' }) => new Date(d).toLocaleDateString(LOCALES[lang], opts)
    const clear = () => setDraft(EMPTY_DRAFT)
    return { lang, setLang: setLangState, locale: LOCALES[lang], t, tx, errorText, date, size, setSize, contrast, setContrast, user, setUser, catalog, catalogError, loadCatalog, draft, setDraft, clearDraft: clear }
  }, [lang, size, contrast, user, catalog, catalogError, loadCatalog, draft])

  return <Ctx.Provider value={value}>{children}</Ctx.Provider>
}
