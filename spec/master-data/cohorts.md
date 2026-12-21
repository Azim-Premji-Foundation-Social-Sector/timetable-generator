# Cohorts (Master Data)

`TT Cohort`: a student group as written in the Course_Plan (required and optional cohorts). One list per campus,
on **Master Data → Cohorts** (`/timetable/master-data/cohorts?campus=<campus>`).

| Field | Notes |
|---|---|
| Cohort ID | Required, unique on the campus, stored in upper case (e.g. `MADEV26`). Cannot be changed after creating. |
| Programme | A programme from the same campus's Master Data. |
| School | Read-only: comes from the programme. |
| Disabled | Marks the cohort as no longer in use. |

## Excel upload

Sheet `Cohorts`, columns `cohort_id`, `meeting_id` (the programme; `program_id` is still read), `disabled`. Other
columns, such as old `students` or `intake_year`, are ignored.

## Changes

- **December 2026:** *Students* removed from cohorts (form, list, upload template and the DocType). The intro text
  above the list was removed too.
- **December 2026:** *Intake year* removed from cohorts (form, list, upload template). Workbooks that still have
  an `intake_year` column import as before; the column is ignored. Values already stored stay in the database
  column but are no longer shown or used.
