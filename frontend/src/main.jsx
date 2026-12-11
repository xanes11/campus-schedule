import React from 'react'
import ReactDOM from 'react-dom/client'
import { BrowserRouter, Navigate, NavLink, Outlet, Route, Routes, useNavigate } from 'react-router-dom'
import { docsUrl } from './api'
import { SessionProvider, useSession } from './session'
import { Brand, ErrorNotice, Loading, ROLES, StatusPage } from './ui'
import { AuthPage } from './pages/Auth'
import { SchedulePage } from './pages/Schedule'
import { LessonForm, LessonPage } from './pages/Lesson'
import { AdminPage } from './pages/Admin'
import './styles.css'

function Gate({ admin = false }) {
  const session = useSession()
  if (session.checking) return <div className="center-screen"><Loading /></div>
  if (session.error) {
    return (
      <div className="center-screen">
        <ErrorNotice error={session.error} />
        <div className="actions">
          <button className="button primary" onClick={session.retry}>Повторить</button>
          <button className="button secondary" onClick={session.signOut}>Ко входу</button>
        </div>
      </div>
    )
  }
  if (!session.user) return <Navigate to="/login" replace />
  if (admin && session.user.role !== 'admin') {
    return <StatusPage title="Доступ ограничен"><p>Эта страница доступна администратору.</p></StatusPage>
  }
  return <Outlet />
}

function Layout() {
  const { user, signOut } = useSession()
  const navigate = useNavigate()

  function logout() {
    signOut()
    navigate('/login', { replace: true })
  }
  const initials = user.full_name.split(' ').slice(0, 2).map(part => part[0]).join('')
  return (
    <div className="app-shell">
      <aside className="sidebar">
        <Brand />
        <nav aria-label="Основное меню">
          <NavLink to="/" end className="nav-link"><span className="calendar-icon" aria-hidden="true" />Расписание</NavLink>
          {user.role === 'admin' && (
            <NavLink to="/admin" className="nav-link"><span className="admin-icon" aria-hidden="true" />Админ-панель</NavLink>
          )}
        </nav>
        <a className="api-link" href={docsUrl} target="_blank" rel="noreferrer">Swagger API <span aria-hidden="true">↗</span></a>
      </aside>
      <div className="app-body">
        <header className="topbar">
          <div className="account">
            <div className="avatar" aria-hidden="true">{initials}</div>
            <div className="account-text"><strong>{user.full_name}</strong><span>{ROLES[user.role]}</span></div>
          </div>
          <button className="button sign-out" onClick={logout}>Выйти <span aria-hidden="true">↗</span></button>
        </header>
        <main className="workspace" id="main"><Outlet /></main>
      </div>
    </div>
  )
}

function App() {
  return (
    <BrowserRouter>
      <SessionProvider>
        <Routes>
          <Route path="/login" element={<AuthPage key="login" />} />
          <Route path="/register" element={<AuthPage key="register" register />} />
          <Route element={<Gate />}>
            <Route element={<Layout />}>
              <Route index element={<SchedulePage />} />
              <Route path="/schedule/:id" element={<LessonPage />} />
              <Route element={<Gate admin />}>
                <Route path="/schedule/new" element={<LessonForm key="new" />} />
                <Route path="/schedule/:id/edit" element={<LessonForm key="edit" />} />
                <Route path="/admin" element={<AdminPage />} />
              </Route>
              <Route path="*" element={<StatusPage title="Страница не найдена" />} />
            </Route>
          </Route>
        </Routes>
      </SessionProvider>
    </BrowserRouter>
  )
}

ReactDOM.createRoot(document.getElementById('root')).render(<App />)
