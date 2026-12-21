# Programmes (Master Data)

`TT Programme Master`: the programmes on a campus, on **Master Data → Programmes**. A semester plan has its own copy
(`TT Programme`, the plan's *Programmes* page).

| Field | Label | Notes |
|---|---|---|
| `meeting_id` | **Meeting ID** | Required, unique on the campus. The value the Course Plan's `meeting_id` and Meeting Slots use. |
| `program_name` | Programme name | |
| `disabled` | Disabled | |

- *School* and *Level* are not shown in the list or form. The fields stay in the DocType: values already stored are
  kept, and a programme's school still decides which school users may edit it and its cohorts
  ([school scope](../../timetable_app/school_scope.py)). When a school user adds a programme or faculty member, the
  server fills in the school they edit; someone who edits several schools sees a *School* picker and chooses one.
  A programme the programme office adds without a school can be edited only by the programme office.
- The field is `meeting_id` (was `program_id` until 2026-12-21) on TT Programme Master, TT Programme and TT Meeting.
  Patch `v1_0.program_id_to_meeting_id` copied the old values. The Course Plan list field `program_ids` keeps its name.
- No intro text, no Upload Excel and no Copy from a semester plan on this list (see [Upload Excel](upload.md)).
- Excel: sheet `Programmes`, column `meeting_id` (`program_id` is still read).
