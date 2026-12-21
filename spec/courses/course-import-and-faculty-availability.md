# Course list import and faculty availability

How a term's courses get in, and how the Programme Office then marks when each faculty member is busy.

## The process
1. **Import courses** from the Course list (*Import*, top right) or from *Bulk upload*. Both use the same upload
   (`course_plan.preview` → `course_plan.import_upload`): new rows are added, filled cells update existing rows,
   empty cells keep what is stored, nothing is deleted, and rows with problems are skipped and listed.
2. **Faculty are added automatically.** Every faculty email on a course that isn't in the term yet becomes a
   `TT Faculty` with every teaching-day slot **free** and *Availability checked* **off**
   (`tt_section.create_missing_faculty`). The name comes from the campus Faculty Master when the
   person is there. *Can teach evening classes* starts **off**; set it per term on *Faculty availability*.
3. **Mark busy slots.** The import result says how many faculty still have every slot free and links to
   *Faculty availability*. That page has no description, no "to check" notice and no load column; it keeps an
   **Availability** column (*To check* / *Checked*) and a filter. Opening a person shows the weekly grid: each cell
   shows its **slot number** (day × slots a day + slot, as on Meeting Slots and Semester plan setup), filled when
   available. Click a slot to switch it, or a day or slot name for the whole column or row. The grid does not use
   the words Free / Busy.
4. *Availability checked* ticks itself when anyone changes a day, or adds a faculty member by hand or from a full
   workbook. It is not on the edit form (no manual tick). A later import never resets it.

## Sample template
`course_plan.download_template(plan)` (GET, needs read access to the term), from the Import dialog and the
*Course_Plan template* button on Bulk upload. One sheet, **Course_Plan**, with headers only: the exact columns
the upload reads (no Categories sheet, column guide or example). The section's programme column is named
**meeting_id** in the file; uploads still accept the old `program_ids` header.

The upload reads only Course_Plan and Categories, so uploading the template unchanged adds nothing.

## Who can do what
- **Import:** create or write permission on `TT Section` (the button is hidden otherwise; the server checks too).
  Refused while the term is frozen, finalised, or generating. The school rule still applies per row.
- **Mark busy slots:** write permission on `TT Faculty` (System Manager, Timetable Super Admin and Timetable Admin by default; school
  PO roles where Settings → Roles allows it, for faculty in their school). Maker-checker applies when the term
  has *Changes need verification* on.

## Data
- `TT Faculty.availability_checked` (Check). Patch `v1_0.faculty_availability_checked` ticks it for existing
  faculty, except those added automatically from a course whose teaching days are all still free.
- `import_upload` also returns `faculty_added` (emails) and `faculty_to_check` (faculty on the term's courses
  not yet checked).

## Tests
- Unit: `timetable_app/tests/test_course_plan_upload.py` (template, faculty added free and unchecked,
  checking by slot change or by hand, viewer refused).
- End to end: `frontend/e2e/course-import.spec.js`, run with `yarn test:e2e` in `frontend/` against a running
  site (`E2E_BASE_URL`, and `E2E_USER`/`E2E_PASSWORD` or `E2E_SID`). It creates and deletes its own campus and term.
