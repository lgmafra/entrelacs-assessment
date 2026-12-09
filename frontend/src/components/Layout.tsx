import { useState } from 'react'
import type { ReactNode } from 'react'

import { useAuth } from '../auth'

export function Layout({ children }: { children: ReactNode }) {
  const { user, logout } = useAuth()
  const [error, setError] = useState<string | null>(null)

  async function onLogout() {
    setError(null)
    try {
      await logout()
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : 'Could not sign out.')
    }
  }

  return (
    <div className="app-shell">
      <a className="skip-link" href="#main">
        Skip to content
      </a>
      <header className="topbar">
        <div>
          <p className="eyebrow">Wellbeing portal</p>
          <p className="org-name">{user?.organization_name}</p>
        </div>
        <div className="topbar-actions">
          <p className="who">
            {user?.name}
            {user?.team_name ? <span> · {user.team_name}</span> : null}
          </p>
          <button type="button" className="button button-quiet" onClick={() => void onLogout()}>
            Sign out
          </button>
        </div>
      </header>
      {error ? (
        <p className="alert banner" role="alert">
          {error}
        </p>
      ) : null}
      <main id="main" className="page">
        {children}
      </main>
    </div>
  )
}
