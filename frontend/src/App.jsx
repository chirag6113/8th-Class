import { lazy, Suspense, useEffect, useRef } from 'react'
import { Navigate, Route, Routes, useLocation } from 'react-router-dom'
import { Footer, Header } from './components/Layout'
import { ReminderBell } from './components/ReminderBell'
import { Loading } from './components/ui'
import { useApp } from './state'
import Home from './pages/Home'
import Checker from './pages/Checker'
import Assistant from './pages/Assistant'
import { About, Contact, NotFound, Sos, Tips } from './pages/Info'
import { Login, Register } from './pages/Auth'
import Dashboard from './pages/Dashboard'
import HistoryItem from './pages/HistoryItem'
import Reminders from './pages/Reminders'
import Profile from './pages/Profile'
import Reports from './pages/Reports'

const Hospitals = lazy(() => import('./pages/Hospitals'))
const Admin = lazy(() => import('./pages/Admin'))

function Private({ children, admin }) {
  const { user } = useApp()
  const { pathname } = useLocation()
  if (user === undefined) return <Loading />
  if (!user) return <Navigate to="/login" state={{ from: pathname }} replace />
  if (admin && user.role !== 'admin') return <NotFound />
  return children
}

export default function App() {
  const { t } = useApp()
  const { pathname } = useLocation()
  const main = useRef(null)
  const first = useRef(true)
  useEffect(() => {
    if (first.current) { first.current = false; return }
    window.scrollTo(0, 0)
    main.current?.focus({ preventScroll: true })      // so screen readers follow the page change
  }, [pathname])

  return (
    <div className="flex min-h-dvh flex-col">
      <a href="#main" className="btn btn-main sr-only focus:not-sr-only focus:fixed focus:top-3 focus:left-3 focus:z-50">{t('skip')}</a>
      <Header />
      <main id="main" ref={main} tabIndex={-1} className="flex-1 outline-none">
        <Suspense fallback={<Loading />}>
          <Routes>
            <Route path="/" element={<Home />} />
            <Route path="/about" element={<About />} />
            <Route path="/check" element={<Checker />} />
            <Route path="/assistant" element={<Assistant />} />
            <Route path="/tips" element={<Tips />} />
            <Route path="/contact" element={<Contact />} />
            <Route path="/sos" element={<Sos />} />
            <Route path="/hospitals" element={<Hospitals />} />
            <Route path="/reports" element={<Reports />} />
            <Route path="/login" element={<Login />} />
            <Route path="/register" element={<Register />} />
            <Route path="/dashboard" element={<Private><Dashboard /></Private>} />
            <Route path="/history/:id" element={<Private><HistoryItem /></Private>} />
            <Route path="/reminders" element={<Private><Reminders /></Private>} />
            <Route path="/profile" element={<Private><Profile /></Private>} />
            <Route path="/admin" element={<Private admin><Admin /></Private>} />
            <Route path="*" element={<NotFound />} />
          </Routes>
        </Suspense>
      </main>
      <ReminderBell />
      <Footer />
    </div>
  )
}
