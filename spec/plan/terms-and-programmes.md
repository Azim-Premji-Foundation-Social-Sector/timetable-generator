# Terms and Programmes (semester plan)

Each has its own page in the plan's side menu, right after **Semester plan setup** (until December 2026 both were
sections of that page, which now holds only the semester dates and the weekly slot structure).

| Page | Route | DocType | Fields |
|---|---|---|---|
| Terms | `/timetable/plans/<plan>/terms` (`Terms`) | `TT Term` | Term ID (set once, upper case; `FULL` is reserved), start date, end date (not before the start) |
| Programmes | `/timetable/plans/<plan>/programmes` (`Programmes`) | `TT Programme` | Programme ID (set once, upper case, unique in the plan), name, school |

- **Who can change them:** the programme office (Timetable Super Admin / Admin, System Manager) while the plan is
  not finalised or frozen, the same as before. Everyone else sees both lists read-only; the server's permission
  rules refuse their writes too.
- **After a change** the plan is reloaded: the Overview *Setup* step (needs dates and at least one term) and the
  programme options on Course Plan and Meeting Slots update straight away.
- **Readiness issues** on the *Terms* and *Programs* sheets link to these pages (`ISSUE_ROUTES` in
  `api/session.py`).
- **Fixed with the move:** the Programmes table used a text column width (`'10rem'`), which broke the table's
  width so its header stopped half way; widths are numbers (rem) as `DataTable` expects.

## Tests

- `frontend/e2e/terms-programmes.spec.js` (Playwright): menu order; add / edit / delete on both pages; bad term
  dates and duplicate programme IDs are refused; the table fills its width; a Viewer gets read-only pages and a
  403 on a direct write. Needs `E2E_USER` (Super Admin) and, for the viewer test, `E2E_VIEWER_USER`.
- `timetable_app/tests/test_routes.py`: every page an issue links to exists in the router.
