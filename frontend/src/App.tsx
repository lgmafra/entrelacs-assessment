import type { ReactNode } from 'react'
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'

import { AuthProvider, useAuth } from './auth'
import { CheckInDetailPage } from './pages/CheckInDetailPage'
import { EmployeeHomePage } from './pages/EmployeeHomePage'
import { HrDashboardPage } from './pages/HrDashboardPage'
import { LoginPage } from './pages/LoginPage'
import type { Role } from './types'

function SessionGate({ children }: { children: ReactNode }) {
  const { status, error, reload } = useAuth()
  if (status === 'loading') {
    return (
      <p className="page-status" role="status">
        Loading your session…
      </p>
    )
  }
  if (status === 'error') {
    return (
      <div className="page-status">
        <p role="alert">{error}</p>
        <button type="button" className="button" onClick={() => void reload()}>
          Try again
        </button>
      </div>
    )
  }
  return children
}

function RequireRole({ role, children }: { role: Role; children: ReactNode }) {
  const { user } = useAuth()
  if (!user) {
    return <Navigate to="/login" replace />
  }
  if (user.role !== role) {
    return <Navigate to={user.role === 'hr' ? '/hr' : '/'} replace />
  }
  return children
}

export function AppRoutes() {
  return (
    <SessionGate>
      <Routes>
        <Route path="/login" element={<LoginPage />} />
        <Route
          path="/"
          element={
            <RequireRole role="employee">
              <EmployeeHomePage />
            </RequireRole>
          }
        />
        <Route
          path="/check-ins/:id"
          element={
            <RequireRole role="employee">
              <CheckInDetailPage />
            </RequireRole>
          }
        />
        <Route
          path="/hr"
          element={
            <RequireRole role="hr">
              <HrDashboardPage />
            </RequireRole>
          }
        />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </SessionGate>
  )
}

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <AppRoutes />
      </BrowserRouter>
    </AuthProvider>
  )
}
