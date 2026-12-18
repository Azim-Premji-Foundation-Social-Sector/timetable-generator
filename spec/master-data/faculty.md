# Faculty (Master Data)

`TT Faculty Master`: every faculty member on a campus, on **Master Data → Faculty**
(`/timetable/master-data/faculty?campus=<campus>`).

| Field | Notes |
|---|---|
| Email (faculty ID) | Required, a real email address, unique on the campus, stored in lower case. Cannot be changed after creating. |
| Name | Used as the name when a Course_Plan import adds the person to a term. |
| School | A school from the same campus. |
| Disabled | Marks the person as no longer in use. |

A term's own faculty list (`TT Faculty`, *Faculty availability*) holds the per-term details: available slots,
programmes and **Can teach evening classes**.

## Excel upload

Sheet `Faculty`, columns `faculty_id` (or `id` / `email`), `faculty_name` (or `name`), `school_code`, `disabled`.
Other columns are ignored.

## Changes

- **December 2026:** *Department* and *Teaches evening slots* removed from Master Data faculty (form, list,
  search, upload template, *Copy from a semester plan*). Workbooks that still have `department` or `evening`
  columns import as before; the columns are ignored. Faculty a Course_Plan import adds to a term now start with
  *Can teach evening classes* off; tick it on the term's *Faculty availability* page. Values already stored stay
  in the database columns but are no longer shown or used.
