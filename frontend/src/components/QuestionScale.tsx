import type { QuestionKey } from '../types'

const SCORES = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10]

type QuestionScaleProps = {
  name: QuestionKey
  prompt: string
  value: number | null
  onChange: (value: number) => void
  invalid?: boolean
  describedBy?: string
}

export function QuestionScale({
  name,
  prompt,
  value,
  onChange,
  invalid = false,
  describedBy,
}: QuestionScaleProps) {
  return (
    <fieldset
      className={invalid ? 'question is-invalid' : 'question'}
      aria-invalid={invalid || undefined}
      aria-describedby={invalid ? describedBy : undefined}
    >
      <legend>{prompt}</legend>
      <div className="scale">
        {SCORES.map((score) => (
          <label key={score} className="scale-option">
            <input
              type="radio"
              name={name}
              value={score}
              checked={value === score}
              onChange={() => onChange(score)}
            />
            <span>{score}</span>
          </label>
        ))}
      </div>
      <div className="scale-caption">
        <span>0 · Not at all</span>
        <span>10 · Completely</span>
      </div>
    </fieldset>
  )
}
