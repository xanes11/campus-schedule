import { useState } from 'react'
import { Link, useLocation, useNavigate, useParams } from 'react-router-dom'
import { api } from '../api'
import { useSession } from '../session'
import {
  BackLink, DAYS, ErrorNotice, Field, KINDS, LessonType, ResultProblem, clockRange, useRequest,
} from '../ui'

export function LessonPage() {
  const { id } = useParams()
  const { user } = useSession()
  const navigate = useNavigate()
  const location = useLocation()
  const request = useRequest('/schedule/' + encodeURIComponent(id))
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const item = request.data
  const backTo = location.state?.backTo || '/'

  if (!item) return <ResultProblem request={request} missing="Занятие не найдено" />

  async function remove() {
    if (!window.confirm('Удалить пару «' + item.subject.name + '»?')) return
    setError('')
    setBusy(true)
    try {
      await api('/schedule/' + item.id, { method: 'DELETE' })
      navigate(backTo, { replace: true })
    } catch (failure) {
      setError(failure.message)
      setBusy(false)
    }
  }

  return (
    <div className="narrow">
      <BackLink to={backTo} />
      <article className="panel lesson-detail">
        <div className="lesson-tags">
          <LessonType kind={item.lesson_type} />
          {item.online && <span className="lesson-type online">Онлайн</span>}
        </div>
        <h1>{item.subject.name}</h1>
        {item.subject.description && <p className="detail-intro">{item.subject.description}</p>}
        <dl className="detail-grid">
          <div><dt>День недели</dt><dd>{DAYS[item.day_of_week - 1]}</dd></div>
          <div><dt>Время</dt><dd>{clockRange(item)}</dd></div>
          {item.room && <div><dt>Аудитория</dt><dd>{item.room}</dd></div>}
          {item.teacher && <div><dt>Преподаватель</dt><dd>{item.teacher.full_name}</dd></div>}
          {item.stream && <div><dt>Учебный поток</dt><dd>{item.stream}</dd></div>}
          <div><dt>Группа</dt><dd>{item.group.name}</dd></div>
          <div><dt>Факультет и курс</dt><dd>{item.group.faculty}, {item.group.course} курс</dd></div>
        </dl>
        {(item.meeting_url || item.meeting_id || item.meeting_code) && (
          <section className="meeting-box" aria-label="Подключение к Zoom">
            <h2>Конференция Zoom</h2>
            {item.meeting_id && <p>Идентификатор конференции <strong>{item.meeting_id}</strong></p>}
            {item.meeting_code && <p>Код доступа <strong>{item.meeting_code}</strong></p>}
            {item.meeting_url && (
              <a className="button primary" target="_blank" rel="noopener noreferrer" href={item.meeting_url}>
                Подключиться к Zoom <span aria-hidden="true">↗</span>
              </a>
            )}
          </section>
        )}
        <ErrorNotice error={error} />
        {user.role === 'admin' && (
          <div className="actions">
            <Link to={'/schedule/' + item.id + '/edit'} state={{ backTo }} className="button primary">Редактировать</Link>
            <button className="button danger" disabled={busy} onClick={remove}>{busy ? 'Удаление…' : 'Удалить пару'}</button>
          </div>
        )}
      </article>
    </div>
  )
}

const emptyForm = {
  group_id: '', subject_id: '', teacher_id: '', day_of_week: '1', pair_number: '1',
  start_time: '08:00', end_time: '08:50', room: '', lesson_type: 'lecture',
  online: false, stream: '', meeting_url: '', meeting_id: '', meeting_code: '',
}

function pickValues(item) {
  const values = {}
  for (const key of Object.keys(emptyForm)) values[key] = String(item[key] ?? '')
  values.online = item.online
  values.start_time = values.start_time.slice(0, 5)
  values.end_time = values.end_time.slice(0, 5)
  return values
}

export function LessonForm() {
  const { id } = useParams()
  const location = useLocation()
  const lists = {
    groups: useRequest('/groups'),
    subjects: useRequest('/subjects'),
    teachers: useRequest('/teachers'),
  }
  const existing = useRequest(id ? '/schedule/' + encodeURIComponent(id) : null)
  const busy = Object.values(lists).some(request => request.loading) || existing.loading
  const error = existing.error || Object.values(lists).find(request => request.error)?.error
  const backTo = location.state?.backTo || '/'
  const cancelTo = id ? '/schedule/' + id : backTo

  return (
    <div className="narrow">
      <BackLink to={cancelTo}>{id ? 'К карточке занятия' : 'К расписанию'}</BackLink>
      <header className="page-heading"><h1>{id ? 'Редактирование пары' : 'Новая пара'}</h1></header>
      {error || busy ? <ResultProblem request={{ error, loading: busy }} missing="Занятие не найдено" /> : (
        <LessonFields key={id || 'new'} id={id} item={existing.data} lists={lists} backTo={backTo} cancelTo={cancelTo} />
      )}
    </div>
  )
}

function LessonFields({ id, item, lists, backTo, cancelTo }) {
  const navigate = useNavigate()
  const [values, setValues] = useState(() => item ? pickValues(item) : emptyForm)
  const [error, setError] = useState('')
  const [saving, setSaving] = useState(false)
  const isEvent = values.lesson_type === 'event'
  const missingList = !lists.groups.data.length || !lists.subjects.data.length
    || (!isEvent && !lists.teachers.data.length)

  function field(name) {
    return { value: values[name], onChange: event => setValues({ ...values, [name]: event.target.value }) }
  }

  async function submit(event) {
    event.preventDefault()
    setError('')
    if (!isEvent && values.end_time <= values.start_time) {
      setError('Время окончания должно быть позже времени начала.')
      return
    }
    if (!isEvent && !values.online && !values.room.trim()) {
      setError('Введите номер аудитории.')
      return
    }

    const body = {
      group_id: Number(values.group_id),
      subject_id: Number(values.subject_id),
      day_of_week: Number(values.day_of_week),
      lesson_type: values.lesson_type,
    }
    if (!isEvent) {
      Object.assign(body, {
        teacher_id: Number(values.teacher_id),
        pair_number: Number(values.pair_number),
        start_time: values.start_time,
        end_time: values.end_time,
        stream: values.stream.trim() || null,
        online: values.online,
        room: values.online ? null : values.room.trim(),
      })
      if (values.online) {
        body.meeting_url = values.meeting_url.trim() || null
        body.meeting_id = values.meeting_id.trim() || null
        body.meeting_code = values.meeting_code.trim() || null
      }
    }
    setSaving(true)
    try {
      const saved = await api(id ? '/schedule/' + id : '/schedule', { method: id ? 'PUT' : 'POST', body })
      navigate('/schedule/' + saved.id, { replace: true, state: { backTo } })
    } catch (failure) {
      setError(failure.message)
      setSaving(false)
    }
  }

  return (
    <form className="panel edit-panel" onSubmit={submit}>
      {missingList && (
        <p className="notice" role="status">
          Для добавления пары нужны группа, дисциплина и преподаватель. Группы и дисциплины доступны в админ-панели. Преподавателя можно создать через API.
        </p>
      )}
      <div className="form-grid">
        <Field label="Учебная группа"><select required {...field('group_id')}>
          <option value="">Выберите группу</option>
          {lists.groups.data.map(group => <option key={group.id} value={group.id}>{group.name}</option>)}
        </select></Field>
        <Field label="Дисциплина"><select required {...field('subject_id')}>
          <option value="">Выберите дисциплину</option>
          {lists.subjects.data.map(subject => <option key={subject.id} value={subject.id}>{subject.name}</option>)}
        </select></Field>
        <Field label="Тип занятия"><select required {...field('lesson_type')}>
          {Object.entries(KINDS).map(([key, label]) => (
            <option key={key} value={key}>{key === 'event' ? 'Событие без времени' : label}</option>
          ))}
        </select></Field>
        <Field label="День недели"><select required {...field('day_of_week')}>
          {DAYS.map((day, index) => <option key={day} value={index + 1}>{day}</option>)}
        </select></Field>
        {!isEvent && (
          <>
            <Field label="Преподаватель"><select required {...field('teacher_id')}>
              <option value="">Выберите преподавателя</option>
              {lists.teachers.data.map(teacher => <option key={teacher.id} value={teacher.id}>{teacher.full_name}</option>)}
            </select></Field>
            <Field label="Номер пары"><input type="number" min={1} max={12} required {...field('pair_number')} /></Field>
            <Field label="Время начала"><input type="time" required {...field('start_time')} /></Field>
            <Field label="Время окончания"><input type="time" required {...field('end_time')} /></Field>
            <Field label="Учебный поток"><input maxLength={64} {...field('stream')} /></Field>
            <Field label="Формат">
              <select value={values.online ? 'online' : 'campus'} onChange={event => setValues({
                ...values, online: event.target.value === 'online',
              })}>
                <option value="campus">В аудитории</option>
                <option value="online">Онлайн</option>
              </select>
            </Field>
            {values.online ? (
              <>
                <Field label="Ссылка Zoom"><input type="url" maxLength={2048} placeholder="https://zoom.us/…" {...field('meeting_url')} /></Field>
                <Field label="Идентификатор конференции"><input inputMode="numeric" pattern="[0-9]{9,11}" maxLength={11} {...field('meeting_id')} /></Field>
                <Field label="Код доступа"><input maxLength={32} {...field('meeting_code')} /></Field>
              </>
            ) : (
              <Field label="Аудитория"><input required maxLength={32} placeholder="Например, 1427" {...field('room')} /></Field>
            )}
          </>
        )}
      </div>
      <ErrorNotice error={error} />
      <div className="actions">
        <button className="button primary" disabled={saving || missingList}>{saving ? 'Сохранение…' : 'Сохранить пару'}</button>
        <Link className="button secondary" to={cancelTo} state={{ backTo }}>Отмена</Link>
      </div>
    </form>
  )
}
