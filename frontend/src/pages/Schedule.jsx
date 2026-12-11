import { Link, useSearchParams } from 'react-router-dom'
import { useSession } from '../session'
import { DAYS, ErrorNotice, KINDS, LessonType, Loading, Field, clockRange, scheduleCount, useRequest } from '../ui'

function defaults(user) {
  return {
    group_id: user.role === 'student' ? String(user.group_id) : '',
    teacher_id: user.role === 'teacher' ? String(user.id) : '',
    day_of_week: '',
    room: '',
    online: '',
  }
}

function LessonCard({ item, backTo }) {
  return (
    <Link to={'/schedule/' + item.id} state={{ backTo }} className={'lesson-card ' + item.lesson_type}>
      <div className="lesson-time">{clockRange(item)}</div>
      <div className="lesson-tags">
        <LessonType kind={item.lesson_type} />
        {item.online && <span className="lesson-type online">Онлайн</span>}
      </div>
      <h3>{item.subject.name}</h3>
      {item.teacher && <p className="lesson-teacher">{item.teacher.full_name}</p>}
      <div className="lesson-meta">
        <span>{item.group.name}</span>
        {item.room && <span>Ауд. {item.room}</span>}
      </div>
    </Link>
  )
}

export function SchedulePage() {
  const { user } = useSession()
  const [search, setSearch] = useSearchParams()
  const groups = useRequest('/groups')
  const teachers = useRequest('/teachers')
  const filters = defaults(user)
  if (search.size > 0) {
    for (const key of Object.keys(filters)) filters[key] = search.get(key) || ''
  }
  const query = new URLSearchParams(Object.entries(filters).filter(([, value]) => value.trim()))
  if (query.has('room')) query.set('room', query.get('room').trim())
  const lessons = useRequest('/schedule' + (query.size ? '?' + query : ''))
  const backTo = search.size ? '/?' + search : '/'
  const today = new Date().getDay()
  const visibleDays = DAYS.map((label, index) => ({ label, id: index + 1 }))
    .filter(day => !filters.day_of_week || String(day.id) === filters.day_of_week)
  const isPersonal = user.role !== 'admin' && Object.keys(filters).every(key => filters[key] === defaults(user)[key])

  function changeFilters(values) {
    const params = new URLSearchParams(Object.entries(values).filter(([, value]) => value))
    setSearch(params.size ? params : { view: 'all' }, { replace: true })
  }

  function field(key) {
    return { value: filters[key], onChange: event => changeFilters({ ...filters, [key]: event.target.value }) }
  }

  return (
    <>
      <header className="page-heading">
        <div>
          <h1>{isPersonal ? 'Моё расписание' : 'Учебное расписание'}</h1>
          <p className="muted">{isPersonal ? 'Ваши занятия с понедельника по субботу' : 'Занятия с понедельника по субботу'}</p>
        </div>
        {user.role === 'admin' && <Link to="/schedule/new" className="button primary"><span aria-hidden="true">＋</span> Добавить пару</Link>}
      </header>

      <section className="panel filters" aria-labelledby="filters-title">
        <div className="filters-heading">
          <h2 id="filters-title">Фильтры</h2>
          <div className="actions">
            {user.role !== 'admin' && !isPersonal && <button className="text-button" onClick={() => setSearch({}, { replace: true })}>Моё расписание</button>}
            <button className="text-button muted" disabled={query.size === 0} onClick={() => changeFilters({})}>Сбросить</button>
          </div>
        </div>
        <div className="filter-fields">
          <Field label="Группа">
            <select {...field('group_id')}>
              <option value="">Все группы</option>
              {groups.data?.map(group => <option value={group.id} key={group.id}>{group.name}</option>)}
            </select>
          </Field>
          <Field label="Преподаватель">
            <select {...field('teacher_id')}>
              <option value="">Любой</option>
              {teachers.data?.map(teacher => <option value={teacher.id} key={teacher.id}>{teacher.full_name}</option>)}
            </select>
          </Field>
          <Field label="День недели">
            <select {...field('day_of_week')}>
              <option value="">Все дни</option>
              {DAYS.map((day, index) => <option value={index + 1} key={day}>{day}</option>)}
            </select>
          </Field>
          <Field label="Аудитория">
            <input placeholder="Например, 1427" maxLength={32} value={filters.room}
              onChange={event => changeFilters({ ...filters, room: event.target.value, online: '' })} />
          </Field>
          <label className="online-filter">
            <input type="checkbox" checked={filters.online === 'true'} onChange={event => changeFilters({
              ...filters, online: event.target.checked ? 'true' : '', room: '',
            })} />
            Только онлайн
          </label>
        </div>
        <ErrorNotice error={groups.error || teachers.error} />
      </section>

      <section aria-labelledby="week-title">
        <div className="week-heading">
          <h2 id="week-title">{visibleDays.length === 1 ? visibleDays[0].label : 'Расписание на неделю'}</h2>
          <ul className="legend" aria-label="Типы занятий">
            {Object.keys(KINDS).filter(kind => lessons.data?.some(item => item.lesson_type === kind)).map(kind => <li key={kind}><LessonType kind={kind} /></li>)}
          </ul>
        </div>
        {lessons.loading && <Loading>Загружаем занятия…</Loading>}
        <ErrorNotice error={lessons.error} />
        {lessons.data && (
          <>
            <p className="results-count" role="status">{scheduleCount(lessons.data)}</p>
            {visibleDays.length > 0 && (
              <div className={'week-grid' + (visibleDays.length === 1 ? ' single-day' : '')}>
                {visibleDays.map(day => {
                  const items = lessons.data.filter(item => item.day_of_week === day.id)
                  return (
                    <section className="day-column" key={day.id} aria-label={day.label}>
                      <div className={'day-header' + (day.id === today ? ' today' : '')}>
                        <h2>{day.label}</h2>
                        {day.id === today && <span>Сегодня</span>}
                      </div>
                      <div className="day-lessons">
                        {items.map(item => <LessonCard item={item} key={item.id} backTo={backTo} />)}
                        {items.length === 0 && <p className="empty-day">Нет занятий</p>}
                      </div>
                    </section>
                  )
                })}
              </div>
            )}
            {visibleDays.length === 0 && <p className="notice">Выберите день недели от понедельника до субботы.</p>}
          </>
        )}
      </section>
    </>
  )
}
