import { fireEvent, render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { AppRoutes } from '../App'
import { AuthProvider } from '../auth'
import type { CheckIn, User } from '../types'

const employee: User = {
  id: 'user-1',
  name: 'Jamie Lee',
  email: 'jamie.lee@northwind.example',
  role: 'employee',
  organization_name: 'Northwind Labs',
  team_name: 'Design',
}

function json(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json' },
  })
}

function renderPortal() {
  render(
    <AuthProvider>
      <MemoryRouter>
        <AppRoutes />
      </MemoryRouter>
    </AuthProvider>,
  )
}

function installApi(options?: { failSaves?: number; holdSubmit?: boolean }) {
  let signedIn = false
  let failSaves = options?.failSaves ?? 0
  let draft: CheckIn | null = null
  const submitCalls: string[] = []
  let releaseSubmit: () => void = () => {}

  vi.stubGlobal(
    'fetch',
    vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const url = String(input)
      const method = init?.method ?? 'GET'

      if (url.endsWith('/api/auth/me')) {
        return signedIn ? json(employee) : json({ detail: 'Sign in required.' }, 401)
      }
      if (url.endsWith('/api/auth/login') && method === 'POST') {
        signedIn = true
        return json(employee)
      }
      if (url.endsWith('/api/check-ins') && method === 'GET') {
        return json(draft ? [draft] : [])
      }
      if (url.endsWith('/api/check-ins') && method === 'POST') {
        draft = {
          id: 'draft-1',
          status: 'draft',
          connection: null,
          support: null,
          workload: null,
          score: null,
          submitted_at: null,
          updated_at: '2026-11-28T12:00:00Z',
        }
        return json(draft)
      }
      if (url.endsWith('/api/check-ins/draft-1/submit') && method === 'POST') {
        submitCalls.push(String(init?.body))
        const body = JSON.parse(String(init?.body)) as Partial<CheckIn>
        draft = {
          ...draft!,
          ...body,
          status: 'submitted',
          score: '80.0',
          submitted_at: '2026-11-28T12:06:00Z',
        }
        const response = json(draft)
        if (options?.holdSubmit) {
          return new Promise<Response>((resolve) => {
            releaseSubmit = () => resolve(response)
          })
        }
        return response
      }
      if (url.endsWith('/api/check-ins/draft-1') && method === 'GET') {
        return json(draft)
      }
      if (url.endsWith('/api/check-ins/draft-1') && method === 'PATCH') {
        if (failSaves > 0) {
          failSaves -= 1
          return json({ detail: 'Could not save.' }, 500)
        }
        const body = JSON.parse(String(init?.body)) as Partial<CheckIn>
        draft = { ...draft!, ...body }
        return json(draft)
      }
      return json({ detail: `Unhandled ${method} ${url}` }, 500)
    }),
  )

  return {
    submitCalls,
    releaseSubmit: () => releaseSubmit(),
  }
}

async function signInAndStart(user: ReturnType<typeof userEvent.setup>) {
  await user.type(await screen.findByLabelText('Email'), 'jamie.lee@northwind.example')
  await user.type(screen.getByLabelText('Password'), 'wellbeing-demo')
  await user.click(screen.getByRole('button', { name: 'Sign in' }))
  await user.click(await screen.findByRole('button', { name: 'Start a check-in' }))
  await screen.findByRole('group', { name: /connected/i })
}

async function answer(user: ReturnType<typeof userEvent.setup>, prompt: RegExp, value: string) {
  const group = screen.getByRole('group', { name: prompt })
  await user.click(within(group).getByRole('radio', { name: value }))
}

describe('employee check-in', () => {
  beforeEach(() => {
    vi.unstubAllGlobals()
  })

  it('keeps answers after a failed save and then submits the score', async () => {
    installApi({ failSaves: 1 })
    const user = userEvent.setup()
    renderPortal()
    await signInAndStart(user)
    await answer(user, /connected/i, '8')
    await answer(user, /supported/i, '7')
    await answer(user, /workload/i, '9')

    await user.click(screen.getByRole('button', { name: 'Save draft' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('Could not save.')
    expect(within(screen.getByRole('group', { name: /connected/i })).getByRole('radio', { name: '8' })).toBeChecked()
    expect(within(screen.getByRole('group', { name: /supported/i })).getByRole('radio', { name: '7' })).toBeChecked()
    expect(within(screen.getByRole('group', { name: /workload/i })).getByRole('radio', { name: '9' })).toBeChecked()

    await user.click(screen.getByRole('button', { name: 'Save draft' }))
    expect(await screen.findByRole('status')).toHaveTextContent(/draft saved/i)

    await user.click(screen.getByRole('button', { name: 'Submit check-in' }))
    expect(await screen.findByText('80.0')).toBeInTheDocument()
    expect(screen.getByText(/can't be edited/i)).toBeInTheDocument()
    expect(screen.getByText('Your answer: 8 out of 10')).toBeInTheDocument()
    expect(screen.getByText('Your answer: 7 out of 10')).toBeInTheDocument()
    expect(screen.getByText('Your answer: 9 out of 10')).toBeInTheDocument()
  })

  it('does not submit until every question has an answer', async () => {
    const api = installApi()
    const user = userEvent.setup()
    renderPortal()
    await signInAndStart(user)

    await user.click(screen.getByRole('button', { name: 'Submit check-in' }))
    expect(await screen.findByRole('alert')).toHaveTextContent(/each question/i)
    expect(api.submitCalls).toHaveLength(0)
    expect(screen.getByRole('group', { name: /connected/i })).toBeInTheDocument()
  })

  it('sends only one submission if submit is activated twice', async () => {
    const api = installApi({ holdSubmit: true })
    const user = userEvent.setup()
    renderPortal()
    await signInAndStart(user)
    await answer(user, /connected/i, '8')
    await answer(user, /supported/i, '7')
    await answer(user, /workload/i, '9')

    const button = screen.getByRole('button', { name: 'Submit check-in' })
    fireEvent.click(button)
    fireEvent.click(button)
    expect(api.submitCalls).toHaveLength(1)

    api.releaseSubmit()
    expect(await screen.findByText('80.0')).toBeInTheDocument()
    expect(api.submitCalls).toHaveLength(1)
  })
})
