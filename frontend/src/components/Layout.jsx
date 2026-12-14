import { Contrast, LogOut, Menu, Siren, Type, User, X } from 'lucide-react'
import { useEffect, useState } from 'react'
import { Link, NavLink, useLocation, useNavigate } from 'react-router-dom'
import { api } from '../api'
import { useApp } from '../state'

const NAV = [['/', 'nav.home'], ['/about', 'nav.about'], ['/check', 'nav.check'], ['/assistant', 'nav.assistant'], ['/tips', 'nav.tips'], ['/contact', 'nav.contact']]

export function Logo() {
  return <span className="flex items-center gap-2.5 text-lg font-bold whitespace-nowrap sm:text-xl"><img src="/logo.svg" alt="" className="size-8 sm:size-9" />SmartHealth AI</span>
}

function Preferences() {
  const { t, lang, setLang, size, setSize, contrast, setContrast } = useApp()
  const toggle = 'flex min-h-10 items-center gap-1.5 rounded-lg px-2.5 font-medium hover:bg-teal-deep aria-pressed:bg-white aria-pressed:text-teal'
  return (
    <div className="flex flex-wrap items-center gap-1 text-[0.95rem]">
      <button type="button" className={toggle} aria-pressed={size === 'large'} onClick={() => setSize(size === 'large' ? 'normal' : 'large')}><Type className="size-4" aria-hidden="true" />{t('pref.text')}</button>
      <button type="button" className={toggle} aria-pressed={contrast === 'high'} onClick={() => setContrast(contrast === 'high' ? 'normal' : 'high')}><Contrast className="size-4" aria-hidden="true" />{t('pref.contrast')}</button>
      <div role="group" aria-label={t('pref.language')} className="flex">
        {[['en', 'English'], ['hi', 'हिंदी'], ['mr', 'मराठी']].map(([id, name]) => <button key={id} type="button" lang={id} className={toggle} aria-pressed={lang === id} onClick={() => setLang(id)}>{name}</button>)}
      </div>
    </div>
  )
}

export function Header() {
  const { t, user, setUser, clearDraft } = useApp()
  const [open, setOpen] = useState(false)
  const { pathname } = useLocation()
  const navigate = useNavigate()
  useEffect(() => setOpen(false), [pathname])
  const logout = async () => {
    try { await api.post('/auth/logout') } catch { return }
    setUser(null)
    clearDraft()
    navigate('/')
  }
  const link = ({ isActive }) => `block rounded-lg px-3 py-2 font-medium whitespace-nowrap hover:bg-sky ${isActive ? 'text-teal underline decoration-[3px] underline-offset-8' : ''}`

  return (
    <>
    <div className="no-print bg-teal text-white"><div className="wrap flex max-w-[84rem] flex-wrap items-center justify-between gap-x-4 py-1"><p className="hidden text-[0.95rem] lg:block">{t('bar.notice')}</p><Preferences /></div></div>
    <header className="sticky top-0 z-30 border-b border-line bg-white">
      <div className="wrap max-w-[84rem] flex items-center gap-2 py-2.5 sm:gap-3">
        <Link to="/" className="mr-auto"><Logo /></Link>
        <nav aria-label={t('nav.label')} className="nav-full hidden min-[1340px]:flex">{NAV.map(([to, key]) => <NavLink key={to} to={to} className={link}>{t(key)}</NavLink>)}</nav>
        <div className="hidden items-center gap-1 md:flex">
          {user ? <>
            <Link to={'/dashboard'} className="btn btn-line min-h-11 whitespace-nowrap px-4"><User className="size-5" aria-hidden="true" />{t('nav.dashboard')}</Link>
            <button type="button" className="btn btn-text min-h-11 whitespace-nowrap" onClick={logout}><LogOut className="size-5" aria-hidden="true" />{t('nav.logout')}</button>
          </> : user === null && <><Link to="/login" className="btn btn-text min-h-11 whitespace-nowrap">{t('nav.login')}</Link><Link to="/register" className="btn btn-line min-h-11 whitespace-nowrap px-4">{t('nav.register')}</Link></>}
        </div>
        <Link to="/sos" className="btn btn-alert min-h-11 whitespace-nowrap px-3.5 sm:px-4"><Siren className="hidden size-5 sm:block" aria-hidden="true" />SOS</Link>
        <button type="button" className="btn btn-line min-h-11 whitespace-nowrap nav-toggle px-3 min-[1340px]:hidden" aria-expanded={open} aria-controls="menu" aria-label={t('nav.menu')} onClick={() => setOpen(!open)}>{open ? <X aria-hidden="true" /> : <Menu aria-hidden="true" />}</button>
      </div>
      {open && (
        <nav id="menu" aria-label={t('nav.label')} className="wrap grid border-t border-line py-3 nav-toggle sm:grid-cols-2 min-[1340px]:hidden">
          {NAV.map(([to, key]) => <NavLink key={to} to={to} className={link}>{t(key)}</NavLink>)}
          {user ? <><NavLink to="/dashboard" className={link}>{t('nav.dashboard')}</NavLink><button type="button" className="px-3 py-2 text-left font-medium md:hidden" onClick={logout}>{t('nav.logout')}</button></>
            : <><NavLink to="/login" className={link}>{t('nav.login')}</NavLink><NavLink to="/register" className={link}>{t('nav.register')}</NavLink></>}
        </nav>
      )}
    </header>
    </>
  )
}

export function Footer() {
  const { t, user } = useApp()
  const links = [['/check', 'nav.check'], ['/assistant', 'nav.assistant'], ['/hospitals', 'tool.hospitals'], ['/reports', 'tool.reports'], ['/reminders', 'tool.reminders'], ['/tips', 'nav.tips'], ['/about', 'nav.about'], ['/contact', 'nav.contact']]
  return (
    <footer className="mt-20 bg-ink text-white">
      <div className="wrap grid gap-8 py-12 md:grid-cols-[1.3fr_1fr]">
        <div>
          <Logo />
          <p className="mt-3 text-lg font-medium">{t('tagline')}</p>
          <p className="mt-3 max-w-[52ch]">{t('footer.safety')}</p>
        </div>
        <nav aria-label={t('footer.links')} className="grid grid-cols-2 gap-x-6">
          {links.map(([to, key]) => <Link key={to} to={to} className="py-1.5 underline-offset-4 hover:underline">{t(key)}</Link>)}
          {user?.role === 'admin' && <Link to="/admin" className="py-1.5 underline-offset-4 hover:underline">{t('nav.admin')}</Link>}
        </nav>
      </div>
    </footer>
  )
}
