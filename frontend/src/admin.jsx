import { useState } from 'react'
import { api, Form, Pager, range, required, Status, TYPES, useApp, useLoad, when } from './ui'
import { Bookings } from './pages'

const localInput = (iso) => {
  const d = new Date(iso)
  return new Date(d - d.getTimezoneOffset() * 60000).toISOString().slice(0, 16)
}

function Crud({ kind }) {
  const { notify } = useApp()
  const [page, setPage] = useState(1)
  const [item, setItem] = useState(null)
  const isWorkout = kind === 'workouts'
  const list = useLoad(isWorkout ? `/workouts?sort=desc&page=${page}` : '/trainers')
  const trainers = useLoad('/trainers')
  const fields = isWorkout
    ? [
        { name: 'title', label: 'Название', check: required },
        { name: 'type', label: 'Тип', options: Object.entries(TYPES), check: required },
        { name: 'trainer_id', label: 'Тренер', options: trainers.data?.map((t) => [t.id, t.name]) || [], check: required },
        { name: 'start_time', label: 'Начало', type: 'datetime-local', check: required },
        { name: 'duration_min', label: 'Длительность, мин', type: 'number', check: range(15, 180) },
        { name: 'capacity', label: 'Мест', type: 'number', check: range(1, 50) },
      ]
    : [
        { name: 'name', label: 'Имя', check: required },
        { name: 'specialization', label: 'Специализация', check: required },
      ]

  async function save(v) {
    const data = isWorkout
      ? { ...v, trainer_id: +v.trainer_id, duration_min: +v.duration_min, capacity: +v.capacity, start_time: new Date(v.start_time).toISOString() }
      : v
    await api(item.id ? `/${kind}/${item.id}` : `/${kind}`, item.id ? 'PUT' : 'POST', data)
    notify('Сохранено')
    setItem(null)
    list.reload()
  }

  async function remove(id) {
    try {
      await api(`/${kind}/${id}`, 'DELETE')
      notify('Удалено')
      list.reload()
    } catch (e) {
      notify(e.message, true)
    }
  }

  const edit = (x) => setItem(isWorkout ? { ...x, trainer_id: x.trainer.id, start_time: localInput(x.start_time) } : x)

  return (
    <>
      {item ? (
        <section className="narrow">
          <Form key={item.id || 'new'} fields={fields} initial={item} submit="Сохранить" onSubmit={save} />
          <button className="quiet" onClick={() => setItem(null)}>Закрыть</button>
        </section>
      ) : (
        <button onClick={() => setItem({})}>Добавить</button>
      )}
      <Status {...list} empty="Пока пусто. Нажмите «Добавить»." />
      <div className="grid">
        {list.data?.map((x) => (
          <article key={x.id} className={`card ${x.type || ''}`}>
            <h2>{x.title || x.name}</h2>
            <p>{isWorkout ? `${when(x.start_time)}, мест: ${x.capacity}` : x.specialization}</p>
            <div className="row">
              <button onClick={() => edit(x)}>Изменить</button>
              <button className="quiet" onClick={() => remove(x.id)}>Удалить</button>
            </div>
          </article>
        ))}
      </div>
      {isWorkout && <Pager meta={list.meta} onPage={setPage} />}
    </>
  )
}

export default function Admin() {
  const [tab, setTab] = useState('workouts')
  const stats = useLoad('/stats')
  return (
    <>
      <h1>Админ-панель</h1>
      {stats.data && (
        <p>Пользователей: {stats.data.users}. Тренировок: {stats.data.workouts}. Активных записей: {stats.data.active_bookings}.</p>
      )}
      <div className="row">
        {[['workouts', 'Тренировки'], ['trainers', 'Тренеры'], ['bookings', 'Записи']].map(([v, t]) => (
          <button key={v} className={tab === v ? '' : 'quiet'} onClick={() => setTab(v)}>{t}</button>
        ))}
      </div>
      {tab === 'bookings' ? <Bookings title="Все записи" /> : <Crud key={tab} kind={tab} />}
    </>
  )
}
