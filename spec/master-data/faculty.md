# Faculty (Master Data)

`TT Faculty Master`: every faculty member on a campus, on **Master Data → Faculty**
(`/timetable/master-data/faculty?campus=<campus>`).

| Field | Notes |
|---|---|
| Email (faculty ID) | Required, a real email address, unique on the campus, stored in lower case. Cannot be changed after creating. |
| Name | Used as the name when a Course_Plan import adds the person to a term. |
| Meeting ID (`meeting_ids`) | Comma-separated Meeting IDs, as on the Course Plan. A person a Course_Plan import adds to a plan gets these (else the course's `meeting_id`). |
| Disabled | Marks the person as no longer in use. |

A term's own faculty list (`TT Faculty`, *Faculty availability*) holds the per-term details: available slots,
programmes and **Can teach evening classes**.

## Excel upload

Sheet `Faculty`, columns `faculty_id` (or `id` / `email`), `faculty_name` (or `name`), `meeting_id`, `disabled`.
Other columns (including the old `school_code`) are ignored.

## Changes

- **December 2026:** *Department* and *Teaches evening slots* removed from Master Data faculty (form, list,
  search, upload template, *Copy from a semester plan*). Workbooks that still have `department` or `evening`
  columns import as before; the columns are ignored. Faculty a Course_Plan import adds to a term now start with
  *Can teach evening classes* off; tick it on the term's *Faculty availability* page. Values already stored stay
  in the database columns but are no longer shown or used.
- **21 December 2026:** *Meeting ID* added; *School* removed from the list, form and upload. A school already
  stored is kept and still decides which school users may edit the person. The plan's *Faculty availability*
  shows its `program_ids` as *Meeting ID*.
