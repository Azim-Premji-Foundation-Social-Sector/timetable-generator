# Programmes (Master Data)

`TT Programme Master`: the programmes on a campus, on **Master Data → Programmes**. A semester plan has its own copy
(`TT Programme`, the plan's *Programmes* page).

| Field | Label | Notes |
|---|---|---|
| `program_id` | **Meeting ID** | Required, unique on the campus. The value the Course Plan's `meeting_id` and Meeting Slots use. |
| `program_name` | Programme name | |
| `disabled` | Disabled | |

- *School* and *Level* are not shown in the list or form. The fields stay in the DocType: values already stored are
  kept, and a programme's school still decides which school users may edit it and its cohorts
  ([school scope](../../timetable_app/school_scope.py)). A programme added without a school can be edited only by the
  programme office.
- The label is "Meeting ID" in the app and in Desk; the database field is still `program_id`.
- No intro text, no Upload Excel and no Copy from a semester plan on this list (see [Upload Excel](upload.md)).
- Excel: sheet `Programmes`, column `meeting_id` (`program_id` is still read).
