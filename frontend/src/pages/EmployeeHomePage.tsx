import { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'

import { ApiError, api } from '../api'
import { CheckInForm } from '../components/CheckInForm'
import { Layout } from '../components/Layout'
import { useAuth } from '../auth'
import { formatWhen } from '../format'
import type { CheckIn } from '../types'

type LoadState =
  | { status: 'loading' }
  | { status: 'error'; message: string }
  | { status: 'ready'; checkIns: CheckIn[] }

export function EmployeeHomePage() {
  const { user } = useAuth()
  const navigate = useNavigate()
  const [state, setState] = useState<LoadState>({ status: 'loading' })
  const [reloadKey, setReloadKey] = useState(0)
  const [starting, setStarting] = useState(false)
  const [actionError, setActionError] = useState<string | null>(null)

  useEffect(() => {
    document.title = 'Your check-in · Wellbeing portal'
  }, [])

  useEffect(() => {
    const controller = new AbortController()
    api<CheckIn[]>('/api/check-ins', { signal: controller.signal })
      .then((checkIns) => {
        if (!controller.signal.aborted) {
          setState({ status: 'ready', checkIns })
          setActionError(null)
        }
      })
      .catch((caught: unknown) => {
        if (controller.signal.aborted) {
          return
        }
        setState({
          status: 'error',
          message:
            caught instanceof ApiError ? caught.message : 'Could not load your check-ins.',
        })
      })
    return () => controller.abort()
  }, [reloadKey])

  async function startCheckIn() {
    setStarting(true)
    setActionError(null)
    try {
      await api<CheckIn>('/api/check-ins', { method: 'POST' })
      setState({ status: 'loading' })
      setReloadKey((value) => value + 1)
    } catch (caught) {
      if (caught instanceof ApiError && caught.status === 409) {
        setState({ status: 'loading' })
        setReloadKey((value) => value + 1)
        return
      }
      setActionError(
        caught instanceof ApiError ? caught.message : 'Could not start a check-in. Try again.',
      )
    } finally {
      setStarting(false)
    }
  }

  const draft = state.status === 'ready' ? state.checkIns.find((item) => item.status === 'draft') : undefined
  const submitted =
    state.status === 'ready' ? state.checkIns.filter((item) => item.status === 'submitted') : []

  return (
    <Layout>
      <header className="page-header">
        <h1>Hello, {user?.name.split(' ')[0]}</h1>
        <p>This is a workplace reflection. It is not a clinical assessment.</p>
      </header>

      {state.status === 'loading' ? (
        <p className="page-status" role="status">
          Loading your check-ins…
        </p>
      ) : null}

      {state.status === 'error' ? (
        <div className="card empty-state">
          <p className="alert" role="alert">
            {state.message}
          </p>
          <button
            type="button"
            className="button"
            onClick={() => {
              setState({ status: 'loading' })
              setReloadKey((value) => value + 1)
            }}
          >
            Try again
          </button>
        </div>
      ) : null}

      {state.status === 'ready' && draft ? (
        <CheckInForm
          key={draft.id}
          initial={draft}
          onSubmitted={(checkIn) => navigate(`/check-ins/${checkIn.id}`)}
        />
      ) : null}

      {state.status === 'ready' && !draft ? (
        <section className="card empty-state">
          <h2>Start a check-in</h2>
          <p>Three questions, each from 0 to 10. You can save a draft and finish it later.</p>
          {actionError ? (
            <p className="alert" role="alert">
              {actionError}
            </p>
          ) : null}
          <button type="button" className="button" onClick={() => void startCheckIn()} disabled={starting}>
            {starting ? 'Starting…' : 'Start a check-in'}
          </button>
        </section>
      ) : null}

      {state.status === 'ready' ? (
        <section className="history-section">
          <h2>Submitted check-ins</h2>
          {submitted.length === 0 ? (
            <p className="quiet">You have not submitted a check-in yet.</p>
          ) : (
            <ul className="history">
              {submitted.map((item) => (
                <li key={item.id}>
                  <div>
                    <p>{item.submitted_at ? formatWhen(item.submitted_at) : 'Submitted'}</p>
                    <p className="history-score">{item.score}</p>
                  </div>
                  <Link to={`/check-ins/${item.id}`}>View answers</Link>
                </li>
              ))}
            </ul>
          )}
        </section>
      ) : null}
    </Layout>
  )
}
