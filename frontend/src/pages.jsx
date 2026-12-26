import { useState } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { api, comment, Form, Pager, password, required, Status, TYPES, useApp, useLoad, when } from './ui'

export function Schedule() {
  const { user, notify } = useApp()
  const navigate = useNavigate()
  const [params, setParams] = useSearchParams()
  const [open, setOpen] = useState(null)
  const list = useLoad(`/workouts?${params}`)
  const trainers = useLoad('/trainers')

  // фильтры и страница живут в URL
  function set(key, value) {
    const next = new URLSearchParams(params)
    if (value) next.set(key, value)
    else next.delete(key)
    if (key !== 'page') next.delete('page')
    setParams(next, { replace: true })
  }
  const field = (key) => ({ value: params.get(key) || '', onChange: (e) => set(key, e.target.value) })

  return (
    <>
      <h1>Расписание тренировок</h1>
      <div className="filters">
        <input type="search" placeholder="Название" aria-label="Поиск по названию" {...field('q')} />
        <input type="date" aria-label="Дата" {...field('date')} />
        <select aria-label="Тренер" {...field('trainer_id')}>
          <option value="">Все тренеры</option>
          {trainers.data?.map((t) => <option key={t.id} value={t.id}>{t.name}</option>)}
        </select>
        <select aria-label="Тип" {...field('type')}>
          <option value="">Все типы</option>
          {Object.entries(TYPES).map(([v, t]) => <option key={v} value={v}>{t}</option>)}
        </select>
        <select aria-label="Сортировка" {...field('sort')}>
          <option value="">Сначала ранние</option>
          <option value="desc">Сначала поздние</option>
        </select>
      </div>
      <Status {...list} empty="Тренировок не найдено. Измените фильтры." />
      <div className="grid">
        {list.data?.map((w) => {
          const past = new Date(w.start_time) <= new Date()
          return (
            <article key={w.id} className={`card ${w.type}`}>
              <h2>{w.title}</h2>
              <p><strong>{when(w.start_time)}</strong>, {w.duration_min} мин</p>
              <p>{TYPES[w.type]}. Тренер: {w.trainer.name}</p>
              <p>Свободно мест: {w.free} из {w.capacity}</p>
              {open === w.id ? (
                <Form fields={[comment]} submit="Подтвердить запись" onSubmit={async (v) => {
                  await api('/bookings', 'POST', { ...v, workout_id: w.id })
                  notify('Вы записаны')
                  setOpen(null)
                  list.reload()
                }} />
              ) : (
                <button disabled={past || w.free < 1} onClick={() => (user ? setOpen(w.id) : navigate('/login'))}>
                  {past ? 'Тренировка прошла' : w.free < 1 ? 'Мест нет' : 'Записаться'}
                </button>
              )}
            </article>
          )
        })}
      </div>
      <Pager meta={list.meta} onPage={(p) => set('page', String(p))} />
    </>
  )
}

export function Bookings({ title = 'Мои записи' }) {
  const { user, notify } = useApp()
  const [page, setPage] = useState(1)
  const [edit, setEdit] = useState(null)
  const list = useLoad(`/bookings?page=${page}`)

  async function cancel(id) {
    try {
      await api(`/bookings/${id}`, 'DELETE')
      notify('Запись отменена')
      list.reload()
    } catch (e) {
      notify(e.message, true)
    }
  }

  return (
    <>
      <h1>{title}</h1>
      <Status {...list} empty="Записей пока нет. Выберите тренировку в расписании." />
      <div className="grid">
        {list.data?.map((b) => (
          <article key={b.id} className={`card ${b.workout.type}`}>
            <h2>{b.workout.title}</h2>
            <p><strong>{when(b.workout.start_time)}</strong></p>
            {user.role === 'admin' && <p>{b.user.name}, {b.user.email}</p>}
            <p>{b.status === 'active' ? 'Активна' : 'Отменена'}</p>
            {b.comment && <p>Комментарий: {b.comment}</p>}
            {edit === b.id ? (
              <Form fields={[comment]} initial={{ comment: b.comment || '' }} submit="Сохранить" onSubmit={async (v) => {
                await api(`/bookings/${b.id}`, 'PUT', v)
                notify('Комментарий сохранён')
                setEdit(null)
                list.reload()
              }} />
            ) : (
              b.status === 'active' && (user.role === 'admin' || new Date(b.workout.start_time) > new Date()) && (
                <div className="row">
                  <button onClick={() => setEdit(b.id)}>Изменить</button>
                  <button className="quiet" onClick={() => cancel(b.id)}>Отменить</button>
                </div>
              )
            )}
          </article>
        ))}
      </div>
      <Pager meta={list.meta} onPage={setPage} />
    </>
  )
}

export function Auth({ register }) {
  const { login, notify } = useApp()
  const navigate = useNavigate()
  const fields = [
    ...(register ? [{ name: 'name', label: 'Имя', check: required }] : []),
    { name: 'email', label: 'Email', type: 'email', check: (v) => (/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(v) ? '' : 'Неверный формат email') },
    { name: 'password', label: 'Пароль', type: 'password', check: register ? password : required },
  ]
  return (
    <section className="narrow">
      <h1>{register ? 'Регистрация' : 'Вход'}</h1>
      <Form fields={fields} submit={register ? 'Создать аккаунт' : 'Войти'} onSubmit={async (v) => {
        if (register) await api('/auth/register', 'POST', v)
        const res = await api('/auth/login', 'POST', v)
        login(res)
        notify('Вы вошли')
        navigate('/')
      }} />
    </section>
  )
}

export function Profile() {
  const { user, notify } = useApp()
  const [key, setKey] = useState(0)
  return (
    <section className="narrow">
      <h1>{user.name}</h1>
      <p>{user.email}</p>
      <Form key={key} submit="Сменить пароль" fields={[
        { name: 'old_password', label: 'Старый пароль', type: 'password', check: required },
        { name: 'new_password', label: 'Новый пароль', type: 'password', check: password },
      ]} onSubmit={async (v) => {
        await api('/auth/password', 'PUT', v)
        notify('Пароль изменён')
        setKey(key + 1)
      }} />
    </section>
  )
}
