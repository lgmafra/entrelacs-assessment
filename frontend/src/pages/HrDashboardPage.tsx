import { useEffect, useState } from 'react'

import { ApiError, api } from '../api'
import { Layout } from '../components/Layout'
import type { Summary } from '../types'

type LoadState =
  | { status: 'loading'; summary: Summary | null }
  | { status: 'error'; message: string; summary: Summary | null }
  | { status: 'ready'; summary: Summary }

export function HrDashboardPage() {
  const [teamId, setTeamId] = useState('')
  const [state, setState] = useState<LoadState>({ status: 'loading', summary: null })
  const [reloadKey, setReloadKey] = useState(0)

  useEffect(() => {
    document.title = 'Team results · Wellbeing portal'
  }, [])

  useEffect(() => {
    const controller = new AbortController()
    const path = teamId ? `/api/hr/summary?team_id=${encodeURIComponent(teamId)}` : '/api/hr/summary'
    api<Summary>(path, { signal: controller.signal })
      .then((summary) => {
        if (!controller.signal.aborted) {
          setState({ status: 'ready', summary })
        }
      })
      .catch((caught: unknown) => {
        if (controller.signal.aborted) {
          return
        }
        setState((current) => ({
          status: 'error',
          message: caught instanceof ApiError ? caught.message : 'Could not load results.',
          summary: current.summary,
        }))
      })
    return () => controller.abort()
  }, [teamId, reloadKey])

  const summary = state.summary
  const scope = summary?.team_name ?? 'All teams'

  return (
    <Layout>
      <header className="page-header">
        <h1>{summary ? `${summary.reporting_month_label} results` : 'Results'}</h1>
        <p>
          Averages use each person's most recent submitted check-in in the month. Individual answers
          are not shown. With fewer than five responses, the average stays hidden. Counts can still
          say something about a small team.
        </p>
      </header>

      {state.status === 'loading' && !summary ? (
        <p className="page-status" role="status">
          Loading results…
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
              setState((current) => ({ status: 'loading', summary: current.summary }))
              setReloadKey((value) => value + 1)
            }}
          >
            Try again
          </button>
        </div>
      ) : null}

      {summary ? (
        <>
          <div className="field filter-field">
            <label htmlFor="team">Team</label>
            <select
              id="team"
              value={teamId}
              onChange={(event) => {
                setState((current) => ({ status: 'loading', summary: current.summary }))
                setTeamId(event.target.value)
              }}
            >
              <option value="">All teams</option>
              {summary.teams.map((team) => (
                <option key={team.id} value={team.id}>
                  {team.name}
                </option>
              ))}
            </select>
          </div>
          {state.status === 'error' ? null : (
          <section className="stats" aria-busy={state.status === 'loading'} aria-label={scope}>
            {state.status === 'ready' ? (
              <>
                <AverageCard summary={summary} />
                <article className="stat-card">
                  <h2>Respondents</h2>
                  <p className="stat-value">{summary.respondent_count}</p>
                </article>
                <article className="stat-card">
                  <h2>Participation</h2>
                  {summary.participation_percent === null ? (
                    <p className="stat-message">No eligible employees</p>
                  ) : (
                    <p className="stat-value">{summary.participation_percent}%</p>
                  )}
                  <p className="stat-note">
                    {summary.respondent_count} of {summary.eligible_count} eligible
                  </p>
                </article>
              </>
            ) : state.status === 'loading' ? (
              <p className="page-status" role="status">
                Loading results…
              </p>
            ) : null}
          </section>
          )}
        </>
      ) : null}
    </Layout>
  )
}

function AverageCard({ summary }: { summary: Summary }) {
  if (summary.average_status === 'available') {
    return (
      <article className="stat-card">
        <h2>Average wellbeing</h2>
        <p className="stat-value">{summary.average_score}</p>
      </article>
    )
  }

  const message =
    summary.average_status === 'no_eligible_employees'
      ? 'No eligible employees'
      : 'Insufficient responses'

  return (
    <article className="stat-card is-withheld">
      <h2>Average wellbeing</h2>
      <p className="stat-message">{message}</p>
    </article>
  )
}
