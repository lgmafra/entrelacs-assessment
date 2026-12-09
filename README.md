# Wellbeing portal

Employees answer three check-in questions and see their own score. HR sees organization and team aggregates for one fixed month, never individual answers.

The reporting month is **November 2026** (UTC). Drafts do not count. For each employee, only the latest submitted check-in inside that month counts. The average is withheld when fewer than five people responded. Participation is respondents divided by eligible employees, shown to one decimal place. If nobody is eligible, the API and the screen say “No eligible employees”.

A check-in submitted after November 2026 is stored for that employee and does not change this report. The dashboard numbers come from the seeded November submissions.

## Run it

Docker Compose is the supported way to start the demo:

```bash
docker compose up --build
```

Open [http://localhost:8080](http://localhost:8080). The API is also available at [http://localhost:8000/docs](http://localhost:8000/docs).

Postgres, the API, and the web app use local demonstration settings only. The session cookie is not marked `Secure` because this demo is served over HTTP. The signing secret in `docker-compose.yml` is `local-demo-only-not-a-secret` and is not a credential for any real service.

### Demo accounts

Every seeded account uses the password `wellbeing-demo`.

| Email | Role | Organization | What to look at |
| --- | --- | --- | --- |
| `jamie.lee@northwind.example` | Employee | Northwind Labs | A saved draft, plus older submitted check-ins |
| `omar.farouk@harbor.example` | Employee | Harbor & Co | No check-in yet |
| `alex.morgan@northwind.example` | HR | Northwind Labs | Organization average, and teams below the threshold |
| `riley.chen@harbor.example` | HR | Harbor & Co | The other organization's aggregates |

Other seeded employees use the same password. Northwind has Design (6 respondents), Support (3), Research (0 submitted), and Archive (no employees). Harbor has Operations (5), Finance (1), and Field (submissions outside November only).

## Tests

The API tests need Postgres. `make test` starts it, creates `wellbeing_test` if needed, and runs both suites.

```bash
make test-api
make test-web
```

API tests cover access between people, roles, and organizations; server-side scoring and half-up rounding; the latest-check-in rule; and suppression below five respondents. The interface test signs in, keeps answers after a failed save, submits once, and checks that a withheld average is not shown.

## Decisions

- Identity, role, and organization come from the session. Routes do not accept a user id.
- An employee has at most one open draft, enforced by a partial unique index. A submitted check-in cannot be edited. They can start another afterwards.
- The score is the arithmetic mean of the three answers, multiplied by 10, rounded half up to one decimal with `Decimal`. It is calculated and stored when the check-in is submitted.
- Saving or submitting an incomplete check-in keeps the valid answers already stored. The form also keeps what was typed if the request fails. Enter saves a draft; submitting is a separate button. A second submit while the first is in flight is ignored, and the database update locks the row.
- HR aggregation runs in Postgres with `DISTINCT ON (employee_id)` ordered by `submitted_at`. The response model has no employee id, email, answer, or individual score.
- All seeded employees are eligible. HR accounts are not, and they have no team. Team membership does not change.
- There is no registration, password reset, or email delivery.

## Privacy limitations

The average is hidden below five respondents, but the respondent count and participation rate are still shown, as the brief allows. In a team of four, “3 respondents” tells HR that exactly one person did not submit. In a team of five, the average still moves with each person, so someone who knows the others can guess at an outlier. This demo does not add noise, suppress small counts, or require a larger minimum group. Those inference risks are left as documented limits rather than solved here.

## What I would revisit

Rate limiting on sign-in, a `Secure` cookie behind HTTPS, and a real secret outside the compose file. A month selector was intentionally left out.

## Time and tools

About one hour and forty minutes, including setup, tests, and this note. Implementation was done with Cursor’s coding agent (Grok). I checked the scoring and permission rules against the brief, then against the automated tests and the running app: a wrong password stays on the sign-in form, Jamie’s draft resumes with the saved answers, a submitted check-in shows the server score and cannot be edited, and the HR screen shows 67.8 for Northwind, “Insufficient responses” for Support, and “No eligible employees” for Archive.
