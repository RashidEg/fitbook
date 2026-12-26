import { useCallback, useEffect, useState } from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter, Link, Navigate, Route, Routes } from 'react-router-dom'
import Admin from './admin'
import { Auth, Bookings, Profile, Schedule } from './pages'
import { api, App } from './ui'
import './styles.css'

function Root() {
  const [user, setUser] = useState(null)
  const [ready, setReady] = useState(!localStorage.getItem('token'))
  const [toast, setToast] = useState(null)
  const [theme, setTheme] = useState(localStorage.getItem('theme') || 'light')
  const notify = useCallback((text, bad) => setToast({ text, bad }), [])
  const logout = useCallback(() => {
    localStorage.removeItem('token')
    setUser(null)
  }, [])
  const login = ({ token, data }) => {
    localStorage.setItem('token', token)
    setUser(data)
  }

  useEffect(() => {
    window.addEventListener('logout', logout)
    if (localStorage.getItem('token'))
      api('/auth/me')
        .then((r) => setUser(r.data))
        .catch((e) => notify(e.message, true))
        .finally(() => setReady(true))
    return () => window.removeEventListener('logout', logout)
  }, [logout, notify])
  useEffect(() => {
    document.documentElement.dataset.theme = theme
    localStorage.setItem('theme', theme)
  }, [theme])
  useEffect(() => {
    const timer = toast && setTimeout(() => setToast(null), 4000)
    return () => clearTimeout(timer)
  }, [toast])

  if (!ready) return <p className="note">Загрузка…</p>
  const only = (page, admin) =>
    user && (!admin || user.role === 'admin') ? page : <Navigate to={user ? '/' : '/login'} replace />

  return (
    <App.Provider value={{ user, login, notify }}>
      <BrowserRouter>
        <header>
          <Link to="/" className="logo">FitBook</Link>
          <nav>
            <Link to="/">Расписание</Link>
            {user ? (
              <>
                <Link to="/bookings">Мои записи</Link>
                <Link to="/profile">Профиль</Link>
                {user.role === 'admin' && <Link to="/admin">Админ</Link>}
                <button className="quiet" onClick={logout}>Выйти</button>
              </>
            ) : (
              <>
                <Link to="/login">Вход</Link>
                <Link to="/register">Регистрация</Link>
              </>
            )}
            <button className="quiet" onClick={() => setTheme(theme === 'light' ? 'dark' : 'light')}>
              {theme === 'light' ? 'Тёмная тема' : 'Светлая тема'}
            </button>
          </nav>
        </header>
        <main>
          <Routes>
            <Route path="/" element={<Schedule />} />
            <Route path="/login" element={<Auth key="in" />} />
            <Route path="/register" element={<Auth key="up" register />} />
            <Route path="/bookings" element={only(<Bookings title={user?.role === 'admin' ? 'Все записи' : 'Мои записи'} />)} />
            <Route path="/profile" element={only(<Profile />)} />
            <Route path="/admin" element={only(<Admin />, true)} />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </main>
        {toast && <div className={`toast ${toast.bad ? 'bad' : ''}`} role="alert">{toast.text}</div>}
      </BrowserRouter>
    </App.Provider>
  )
}

createRoot(document.getElementById('root')).render(<Root />)
