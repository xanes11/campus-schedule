import { cloneElement, useEffect, useId, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from './api'

export const DAYS = ['Понедельник', 'Вторник', 'Среда', 'Четверг', 'Пятница', 'Суббота']
export const KINDS = { lecture: 'Лекция', practice: 'Практика', lab: 'Лабораторная', event: 'Событие' }
export const ROLES = { admin: 'Администратор', student: 'Студент', teacher: 'Преподаватель' }

export function useRequest(path, revision = 0, publicRequest = false) {
  const [result, setResult] = useState({})
  useEffect(() => {
    if (!path) return
    const controller = new AbortController()
    const context = { path, revision }
    api(path, { signal: controller.signal, publicRequest })
      .then(data => {
        if (!controller.signal.aborted) setResult({ ...context, data })
      })
      .catch(error => {
        if (!controller.signal.aborted) setResult({ ...context, error })
      })
    return () => controller.abort()
  }, [path, revision, publicRequest])
  const matches = result.path === path && result.revision === revision
  return {
    data: matches ? result.data : undefined,
    error: matches ? result.error : undefined,
    loading: Boolean(path && !matches),
  }
}

export function Brand() {
  return (
    <Link className="brand" to="/">
      <img className="brand-mark" src="/seifullin.svg" alt="" width="54" height="54" />
      <span className="brand-text">
        Кампус
        <small>КазАТУ им. С. Сейфуллина</small>
      </span>
    </Link>
  )
}

export function ErrorNotice({ error }) {
  if (!error) return null
  return <p className="notice error" role="alert">{error.message || error}</p>
}

export function Loading({ children = 'Загрузка…' }) {
  return <p className="loading" role="status">{children}</p>
}

export function Field({ label, children }) {
  const id = useId()
  return <div className="field"><label htmlFor={id}>{label}</label>{cloneElement(children, { id })}</div>
}

export function LessonType({ kind }) {
  return <span className={'lesson-type ' + kind}>{KINDS[kind]}</span>
}

export function BackLink({ to = '/', children = 'К расписанию' }) {
  return <Link className="back-link" to={to}><span aria-hidden="true">←</span>{children}</Link>
}

export function StatusPage({ title, children }) {
  return (
    <section className="status-page">
      <h1>{title}</h1>
      {children}
      <BackLink />
    </section>
  )
}

export function ResultProblem({ request, missing = 'Запись не найдена' }) {
  if (request.loading) return <Loading />
  if (request.error?.status === 404) return <StatusPage title={missing} />
  if (request.error) return <ErrorNotice error={request.error} />
  return null
}

const plurals = new Intl.PluralRules('ru')

export function scheduleCount(items) {
  const events = items.filter(item => item.lesson_type === 'event').length
  const lessons = items.length - events
  const labels = []
  if (lessons || !events) {
    const forms = { one: 'занятие', few: 'занятия', many: 'занятий' }
    labels.push(lessons + ' ' + forms[plurals.select(lessons)])
  }
  if (events) {
    const forms = { one: 'событие', few: 'события', many: 'событий' }
    labels.push(events + ' ' + forms[plurals.select(events)])
  }
  return labels.join(' · ')
}

export function clockRange(item) {
  if (!item.start_time || !item.end_time) return 'Время не указано'
  return item.start_time.slice(0, 5) + '–' + item.end_time.slice(0, 5)
}
