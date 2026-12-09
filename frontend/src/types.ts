export type Role = 'employee' | 'hr'

export type User = {
  id: string
  name: string
  email: string
  role: Role
  organization_name: string
  team_name: string | null
}

export type CheckIn = {
  id: string
  status: 'draft' | 'submitted'
  connection: number | null
  support: number | null
  workload: number | null
  score: string | null
  submitted_at: string | null
  updated_at: string
}

export type Answers = {
  connection: number | null
  support: number | null
  workload: number | null
}

export type AverageStatus = 'available' | 'insufficient_responses' | 'no_eligible_employees'

export type TeamOption = {
  id: string
  name: string
}

export type Summary = {
  reporting_month: string
  reporting_month_label: string
  organization_name: string
  team_name: string | null
  teams: TeamOption[]
  eligible_count: number
  respondent_count: number
  participation_percent: string | null
  average_score: string | null
  average_status: AverageStatus
}

export const QUESTIONS = [
  {
    key: 'connection',
    prompt: 'How connected do you feel to the people around you?',
  },
  {
    key: 'support',
    prompt: 'How supported do you feel at work?',
  },
  {
    key: 'workload',
    prompt: 'How manageable does your workload feel?',
  },
] as const

export type QuestionKey = (typeof QUESTIONS)[number]['key']
