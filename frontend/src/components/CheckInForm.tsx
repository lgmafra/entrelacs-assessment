import { useRef, useState } from 'react'
import type { FormEvent } from 'react'

import { ApiError, api } from '../api'
import { QUESTIONS, type Answers, type CheckIn, type QuestionKey } from '../types'
import { QuestionScale } from './QuestionScale'

type CheckInFormProps = {
  initial: CheckIn
  onSubmitted: (checkIn: CheckIn) => void
}

export function CheckInForm({ initial, onSubmitted }: CheckInFormProps) {
  const [answers, setAnswers] = useState<Answers>({
    connection: initial.connection,
    support: initial.support,
    workload: initial.workload,
  })
  const [pending, setPending] = useState<'save' | 'submit' | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [notice, setNotice] = useState<string | null>(null)
  const [missing, setMissing] = useState<QuestionKey[]>([])
  const inFlight = useRef(false)

  function choose(key: QuestionKey, value: number) {
    setAnswers((current) => ({ ...current, [key]: value }))
    setMissing((current) => current.filter((item) => item !== key))
  }

  function begin(kind: 'save' | 'submit'): boolean {
    if (inFlight.current) {
      return false
    }
    inFlight.current = true
    setPending(kind)
    setError(null)
    return true
  }

  function finish() {
    inFlight.current = false
    setPending(null)
  }

  async function saveDraft() {
    if (!begin('save')) {
      return
    }
    setNotice(null)
    try {
      await api<CheckIn>(`/api/check-ins/${initial.id}`, {
        method: 'PATCH',
        body: JSON.stringify(answers),
      })
      setNotice('Draft saved. You can sign in later and continue.')
    } catch (caught) {
      setError(
        caught instanceof ApiError
          ? caught.message
          : 'Could not save. Your answers are still on this page.',
      )
    } finally {
      finish()
    }
  }

  async function submitCheckIn() {
    const absent = QUESTIONS.map((question) => question.key).filter((key) => answers[key] === null)
    if (absent.length > 0) {
      setMissing(absent)
      setNotice(null)
      setError('Choose an answer for each question before submitting.')
      return
    }
    if (!begin('submit')) {
      return
    }
    setNotice(null)
    try {
      const submitted = await api<CheckIn>(`/api/check-ins/${initial.id}/submit`, {
        method: 'POST',
        body: JSON.stringify(answers),
      })
      onSubmitted(submitted)
    } catch (caught) {
      setError(
        caught instanceof ApiError
          ? caught.message
          : 'Could not submit. Your answers are still on this page.',
      )
    } finally {
      finish()
    }
  }

  function onSubmit(event: FormEvent) {
    event.preventDefault()
    void saveDraft()
  }

  return (
    <form className="card check-in-form" onSubmit={onSubmit} aria-busy={pending !== null}>
      <div className="card-heading">
        <h2>This check-in</h2>
        <p>Higher numbers are more positive. Saving keeps a draft. Submitting locks the answers.</p>
      </div>
      {error ? (
        <p id="check-in-error" className="alert" role="alert">
          {error}
        </p>
      ) : null}
      {notice ? (
        <p className="alert alert-success" role="status">
          {notice}
        </p>
      ) : null}
      {QUESTIONS.map((question) => (
        <QuestionScale
          key={question.key}
          name={question.key}
          prompt={question.prompt}
          value={answers[question.key]}
          onChange={(value) => choose(question.key, value)}
          invalid={missing.includes(question.key)}
          describedBy="check-in-error"
        />
      ))}
      <div className="form-actions">
        <button type="submit" className="button button-secondary" disabled={pending !== null}>
          {pending === 'save' ? 'Saving…' : 'Save draft'}
        </button>
        <button
          type="button"
          className="button"
          disabled={pending !== null}
          onClick={() => void submitCheckIn()}
        >
          {pending === 'submit' ? 'Submitting…' : 'Submit check-in'}
        </button>
      </div>
    </form>
  )
}
