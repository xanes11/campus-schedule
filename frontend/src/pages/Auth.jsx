import { useState } from 'react'
import { Link, Navigate, useLocation, useNavigate } from 'react-router-dom'
import { api } from '../api'
import { useSession } from '../session'
import { Brand, ErrorNotice, Field, Loading, useRequest } from '../ui'

const demoAccounts = [
  ['Студент', 'student@schedule.local', 'student123'],
  ['Преподаватель', 'teacher@schedule.local', 'teacher123'],
  ['Администратор', 'admin@schedule.local', 'admin123'],
]

export function AuthPage({ register = false }) {
  const { user, signIn, checking } = useSession()
  const location = useLocation()
  const navigate = useNavigate()
  const groups = useRequest(register ? '/auth/groups' : null, 0, true)
  const [form, setForm] = useState({ email: '', password: '', full_name: '', group_id: '' })
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  if (checking) return <div className="center-screen"><Loading /></div>
  if (user) return <Navigate to="/" replace />

  function field(name) {
    return {
      value: form[name],
      onChange: event => setForm({ ...form, [name]: event.target.value }),
    }
  }

  async function submit(event) {
    event.preventDefault()
    setError('')
    const email = form.email.trim()
    if (register && (form.full_name.trim().length < 2 || !form.password.trim()
      || new TextEncoder().encode(form.password).length > 72)) {
      setError('Введите ФИО и пароль от 8 символов, до 72 байт.')
      return
    }
    setBusy(true)
    try {
      if (register) {
        await api('/auth/register', {
          method: 'POST',
          body: { ...form, email, group_id: Number(form.group_id) },
          publicRequest: true,
        })
        navigate('/login', { replace: true, state: { registered: true } })
      } else {
        await signIn(email, form.password)
      }
    } catch (failure) {
      setError(failure.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <main className="auth-page">
      <div className="auth-wrap">
        <Brand />
        <section className="panel auth-panel">
          <h1>{register ? 'Регистрация' : 'Вход в Кампус'}</h1>
          <p className="muted">{register ? 'Создайте аккаунт студента и выберите свою группу.' : 'Войдите, чтобы открыть учебное расписание.'}</p>
          {location.state?.registered && <p className="notice success" role="status">Аккаунт создан. Войдите с вашим email и паролем.</p>}
          <form className="form-stack" onSubmit={submit}>
            {register && <Field label="ФИО"><input required minLength={2} maxLength={120} autoComplete="name" {...field('full_name')} /></Field>}
            <Field label="Email"><input type="email" required maxLength={254} autoComplete="username" placeholder="name@example.com" {...field('email')} /></Field>
            {register && (
              <Field label="Учебная группа">
                <select required disabled={groups.loading || !groups.data?.length} {...field('group_id')}>
                  <option value="">{groups.loading ? 'Загрузка групп…' : 'Выберите группу'}</option>
                  {groups.data?.map(group => <option key={group.id} value={group.id}>{group.name}</option>)}
                </select>
              </Field>
            )}
            <Field label={register ? 'Пароль (от 8 символов)' : 'Пароль'}>
              <input type="password" required minLength={register ? 8 : undefined} maxLength={72} autoComplete={register ? 'new-password' : 'current-password'} {...field('password')} />
            </Field>
            <ErrorNotice error={groups.error || error} />
            {groups.data?.length === 0 && <p className="notice" role="status">Групп пока нет. Обратитесь к администратору.</p>}
            <button className="button primary full-width" disabled={busy || (register && !groups.data?.length)}>
              {busy ? 'Подождите…' : register ? 'Создать аккаунт' : 'Войти'}
            </button>
          </form>
          <p className="auth-switch">
            {register ? 'Уже есть аккаунт? ' : 'Впервые здесь? '}
            <Link to={register ? '/login' : '/register'}>{register ? 'Войти' : 'Зарегистрироваться'}</Link>
          </p>
        </section>
        {!register && (
          <section className="demo-accounts" aria-labelledby="demo-title">
            <h2 id="demo-title">Заполнить данными тестового аккаунта</h2>
            <div className="actions">
              {demoAccounts.map(([label, email, password]) => (
                <button className="button secondary" key={email} disabled={busy} onClick={() => { setForm({ ...form, email, password }); setError('') }}>{label}</button>
              ))}
            </div>
          </section>
        )}
      </div>
    </main>
  )
}
