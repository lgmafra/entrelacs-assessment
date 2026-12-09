import { useEffect, useState } from 'react'
import { Link, Navigate, useParams } from 'react-router-dom'

import { ApiError, api } from '../api'
import { Layout } from '../components/Layout'
import { formatWhen } from '../format'
import { QUESTIONS, type CheckIn } from '../types'

type LoadState =
  | { status: 'loading' }
  | { status: 'error'; message: string }
  | { status: 'ready'; checkIn: CheckIn }

export function CheckInDetailPage() {
  const { id } = useParams()
  const [state, setState] = useState<LoadState>({ status: 'loading' })
  const [reloadKey, setReloadKey] = useState(0)

  useEffect(() => {
    document.title = 'Submitted check-in · Wellbeing portal'
  }, [])

  useEffect(() => {
    if (!id) {
      return
    }
    const controller = new AbortController()
    api<CheckIn>(`/api/check-ins/${id}`, { signal: controller.signal })
      .then((checkIn) => {
        if (!controller.signal.aborted) {
          setState({ status: 'ready', checkIn })
        }
      })
      .catch((caught: unknown) => {
        if (controller.signal.aborted) {
          return
        }
        setState({
          status: 'error',
          message: caught instanceof ApiError ? caught.message : 'Could not load this check-in.',
        })
      })
    return () => controller.abort()
  }, [id, reloadKey])

  if (state.status === 'ready' && state.checkIn.status === 'draft') {
    return <Navigate to="/" replace />
  }

  return (
    <Layout>
      <p className="back-link">
        <Link to="/">Back to your check-ins</Link>
      </p>
      {state.status === 'loading' ? (
        <p className="page-status" role="status">
          Loading this check-in…
        </p>
      ) : null}
      {state.status === 'error' ? (
        <div className="card empty-state">
          <p className="alert" role="alert">
            {state.message}
          </p>
          <button type="button" className="button" onClick={() => setReloadKey((value) => value + 1)}>
            Try again
          </button>
        </div>
      ) : null}
      {state.status === 'ready' ? (
        <article className="card">
          <p className="eyebrow">Your wellbeing score</p>
          <p className="score-value">{state.checkIn.score}</p>
          <p className="lede">
            {state.checkIn.submitted_at
              ? `Submitted ${formatWhen(state.checkIn.submitted_at)}. `
              : null}
            This check-in can't be edited.
          </p>
          <dl className="answer-list">
            {QUESTIONS.map((question) => (
              <div key={question.key}>
                <dt>{question.prompt}</dt>
                <dd>Your answer: {state.checkIn[question.key]} out of 10</dd>
              </div>
            ))}
          </dl>
        </article>
      ) : null}
    </Layout>
  )
}
