import { render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { describe, expect, it, vi } from 'vitest'

import { AppRoutes } from '../App'
import { AuthProvider } from '../auth'
import type { Summary, User } from '../types'

const hr: User = {
  id: 'hr-1',
  name: 'Alex Morgan',
  email: 'alex.morgan@northwind.example',
  role: 'hr',
  organization_name: 'Northwind Labs',
  team_name: null,
}

const supportSummary: Summary = {
  reporting_month: '2026-11',
  reporting_month_label: 'November 2026',
  organization_name: 'Northwind Labs',
  team_name: 'Support',
  teams: [{ id: 'team-support', name: 'Support' }],
  eligible_count: 4,
  respondent_count: 3,
  participation_percent: '75.0',
  average_score: null,
  average_status: 'insufficient_responses',
}

function json(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json' },
  })
}

describe('HR results', () => {
  it('hides the average when the API withholds it', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(async (input: RequestInfo | URL) => {
        const url = String(input)
        if (url.endsWith('/api/auth/me')) {
          return json(hr)
        }
        if (url.includes('/api/hr/summary')) {
          return json(supportSummary)
        }
        return json({ detail: `Unhandled ${url}` }, 500)
      }),
    )

    render(
      <AuthProvider>
        <MemoryRouter initialEntries={['/hr']}>
          <AppRoutes />
        </MemoryRouter>
      </AuthProvider>,
    )

    expect(await screen.findByRole('heading', { name: 'November 2026 results' })).toBeInTheDocument()
    expect(screen.getByText('Insufficient responses')).toBeInTheDocument()
    expect(screen.getByText('3')).toBeInTheDocument()
    expect(screen.getByText('75.0%')).toBeInTheDocument()
    expect(screen.queryByText('50.0')).not.toBeInTheDocument()
    expect(screen.queryByText(/@/)).not.toBeInTheDocument()
  })
})
