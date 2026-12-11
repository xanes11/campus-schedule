import { useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { api } from '../api'
import { ErrorNotice, Field, Loading, useRequest } from '../ui'

const catalogs = {
  groups: {
    title: 'Учебные группы', add: 'Добавить группу', edit: 'Редактирование группы',
    initial: { name: '', faculty: '', course: '1' },
  },
  subjects: {
    title: 'Дисциплины', add: 'Добавить дисциплину', edit: 'Редактирование дисциплины',
    initial: { name: '', description: '' },
  },
}

export function AdminPage() {
  const [query, setQuery] = useSearchParams()
  const key = query.get('tab') === 'subjects' ? 'subjects' : 'groups'

  return (
    <>
      <header className="page-heading">
        <div><h1>Админ-панель</h1><p className="muted">Управление справочниками учебного расписания</p></div>
      </header>
      <div className="admin-tabs" aria-label="Справочники">
        {Object.entries(catalogs).map(([name, catalog]) => (
          <button key={name} className="tab" aria-pressed={name === key} onClick={() => setQuery(name === 'groups' ? {} : { tab: name })}>
            {catalog.title}
          </button>
        ))}
      </div>
      <Catalog key={key} name={key} />
    </>
  )
}

function Catalog({ name }) {
  const [revision, setRevision] = useState(0)
  const [active, setActive] = useState(null)
  const [error, setError] = useState('')
  const [feedback, setFeedback] = useState('')
  const [removing, setRemoving] = useState(null)
  const endpoint = '/' + name
  const request = useRequest(endpoint, revision)
  const catalog = catalogs[name]

  function refresh(message) {
    setActive(null)
    setFeedback(message)
    setRevision(value => value + 1)
  }

  function select(record) {
    setFeedback('')
    setError('')
    setActive(record)
  }

  async function remove(record) {
    if (!window.confirm('Удалить запись «' + record.name + '»?')) return
    setFeedback('')
    setError('')
    setRemoving(record.id)
    try {
      await api(endpoint + '/' + record.id, { method: 'DELETE' })
      refresh('Запись удалена.')
    } catch (failure) {
      setError(failure.message)
    } finally {
      setRemoving(null)
    }
  }

  return (
    <div className="admin-grid">
      <section className="panel catalog" aria-labelledby="catalog-title">
        <div className="catalog-heading">
          <h2 id="catalog-title">{catalog.title}</h2>
          <button className="button primary" onClick={() => select({})}><span aria-hidden="true">＋</span> {catalog.add}</button>
        </div>
        {feedback && <p className="notice success" role="status">{feedback}</p>}
        <ErrorNotice error={error || request.error} />
        {request.loading && <Loading />}
        {request.data?.length === 0 && <p className="muted">Записей пока нет.</p>}
        <ul className="catalog-list">
          {request.data?.map(record => (
            <li key={record.id}>
              <div>
                <h3>{record.name}</h3>
                <p className="muted">{name === 'groups' ? record.faculty + ' · ' + record.course + ' курс' : record.description}</p>
              </div>
              <div className="actions">
                <button className="button secondary small" onClick={() => select(record)} aria-label={'Изменить ' + record.name}>Изменить</button>
                <button className="button danger small" disabled={removing !== null} onClick={() => remove(record)} aria-label={'Удалить ' + record.name}>Удалить</button>
              </div>
            </li>
          ))}
        </ul>
      </section>
      {active && (
        <CatalogForm key={active.id || 'new'} name={name} endpoint={endpoint} record={active} close={() => setActive(null)} saved={refresh} />
      )}
    </div>
  )
}

function CatalogForm({ name, endpoint, record, close, saved }) {
  const catalog = catalogs[name]
  const [values, setValues] = useState(() => Object.fromEntries(
    Object.entries(catalog.initial).map(([key, fallback]) => [key, String(record[key] ?? fallback)]),
  ))
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  function field(key) {
    return { value: values[key], onChange: event => setValues({ ...values, [key]: event.target.value }) }
  }

  async function submit(event) {
    event.preventDefault()
    setError('')
    if (values.name.trim().length < 2 || (name === 'groups' && values.faculty.trim().length < 2)) {
      setError('Введите название и заполните обязательные поля. Минимум 2 символа.')
      return
    }
    setBusy(true)
    const path = record.id ? endpoint + '/' + record.id : endpoint
    const body = { ...values, name: values.name.trim() }
    if (name === 'groups') body.course = Number(values.course)
    try {
      await api(path, { method: record.id ? 'PUT' : 'POST', body })
      saved('Изменения сохранены.')
    } catch (failure) {
      setError(failure.message)
      setBusy(false)
    }
  }

  return (
    <form className="panel catalog-form form-stack" onSubmit={submit} aria-labelledby="catalog-form-title">
      <h2 id="catalog-form-title">{record.id ? catalog.edit : catalog.add}</h2>
      <Field label="Название"><input autoFocus required minLength={2} maxLength={name === 'groups' ? 32 : 100} {...field('name')} /></Field>
      {name === 'groups' ? (
        <>
          <Field label="Факультет"><input required minLength={2} maxLength={100} {...field('faculty')} /></Field>
          <Field label="Курс"><select required {...field('course')}>
            {[1, 2, 3, 4, 5, 6].map(course => <option key={course} value={course}>{course}</option>)}
          </select></Field>
        </>
      ) : (
        <Field label="Описание"><textarea rows={5} maxLength={500} {...field('description')} /></Field>
      )}
      <ErrorNotice error={error} />
      <div className="actions">
        <button className="button primary" disabled={busy}>{busy ? 'Сохранение…' : 'Сохранить'}</button>
        <button className="button secondary" type="button" disabled={busy} onClick={close}>Отмена</button>
      </div>
    </form>
  )
}
