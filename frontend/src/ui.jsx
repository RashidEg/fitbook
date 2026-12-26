import { createContext, useCallback, useContext, useEffect, useState } from 'react'

export const App = createContext(null)
export const useApp = () => useContext(App)
const BASE = import.meta.env.VITE_API_URL || 'http://127.0.0.1:5000'

export async function api(path, method = 'GET', data) {
  const token = localStorage.getItem('token')
  const headers = { 'Content-Type': 'application/json' }
  if (token) headers.Authorization = `Bearer ${token}`
  let res
  try {
    res = await fetch(`${BASE}/api${path}`, { method, headers, body: data && JSON.stringify(data) })
  } catch {
    throw new Error('Сервер недоступен. Попробуйте позже.')
  }
  const json = res.status === 204 ? {} : await res.json().catch(() => ({}))
  if (!res.ok) {
    if (res.status === 401 && token) window.dispatchEvent(new Event('logout'))
    const error = new Error(json.error?.message || 'Ошибка сервера')
    error.fields = json.error?.fields
    throw error
  }
  return json
}

export function useLoad(path) {
  const { notify } = useApp()
  const [state, setState] = useState({ loading: true })
  const reload = useCallback(() => {
    setState((s) => ({ ...s, loading: true }))
    api(path)
      .then((json) => setState(json))
      .catch((e) => {
        setState({ failed: true })
        notify(e.message, true)
      })
  }, [path, notify])
  useEffect(reload, [reload])
  return { ...state, reload }
}

export function Status({ loading, failed, data, empty }) {
  if (loading) return <p className="note" role="status">Загрузка…</p>
  if (failed) return <p className="note">Не удалось загрузить данные. Обновите страницу.</p>
  return data?.length === 0 ? <p className="note">{empty}</p> : null
}

// Общая форма: проверка на клиенте, ошибки сервера у полей
export function Form({ fields, initial = {}, submit, onSubmit }) {
  const { notify } = useApp()
  const [values, setValues] = useState(initial)
  const [errors, setErrors] = useState({})
  const [busy, setBusy] = useState(false)

  async function send(event) {
    event.preventDefault()
    const found = {}
    for (const f of fields) {
      const message = f.check?.(String(values[f.name] ?? '').trim())
      if (message) found[f.name] = message
    }
    setErrors(found)
    if (Object.keys(found).length) return
    setBusy(true)
    try {
      await onSubmit(values)
    } catch (e) {
      setErrors(e.fields || {})
      notify(e.message, true)
    }
    setBusy(false)
  }

  return (
    <form onSubmit={send} noValidate>
      {fields.map((f) => {
        const props = {
          value: values[f.name] ?? '',
          onChange: (e) => setValues({ ...values, [f.name]: e.target.value }),
          'aria-invalid': Boolean(errors[f.name]),
        }
        return (
          <label key={f.name}>
            {f.label}
            {f.options ? (
              <select {...props}>
                <option value="">Выберите</option>
                {f.options.map(([v, t]) => <option key={v} value={v}>{t}</option>)}
              </select>
            ) : (
              <input type={f.type || 'text'} {...props} />
            )}
            {errors[f.name] && <span className="error">{errors[f.name]}</span>}
          </label>
        )
      })}
      <button disabled={busy}>{busy ? 'Отправка…' : submit}</button>
    </form>
  )
}

export function Pager({ meta, onPage }) {
  if (!meta) return null
  const pages = Math.max(1, Math.ceil(meta.total / meta.perPage))
  return (
    <nav className="pager" aria-label="Страницы">
      <button disabled={meta.page <= 1} onClick={() => onPage(meta.page - 1)}>Назад</button>
      <span>{meta.page} из {pages}</span>
      <button disabled={meta.page >= pages} onClick={() => onPage(meta.page + 1)}>Вперёд</button>
    </nav>
  )
}

export const TYPES = { strength: 'Силовая', cardio: 'Кардио', yoga: 'Йога' }
export const when = (iso) =>
  new Date(iso).toLocaleString('ru-RU', { weekday: 'short', day: 'numeric', month: 'long', hour: '2-digit', minute: '2-digit' })
export const required = (v) => (v ? '' : 'Заполните поле')
export const password = (v) => (v.length >= 8 ? '' : 'Не меньше 8 символов')
export const range = (a, b) => (v) => (Number.isInteger(+v) && +v >= a && +v <= b ? '' : `Число от ${a} до ${b}`)
export const comment = { name: 'comment', label: 'Комментарий', check: (v) => (v.length > 200 ? 'До 200 символов' : '') }
