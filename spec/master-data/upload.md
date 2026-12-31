# Master Data: Upload Excel

## Where Master Data is in the menu
**Master Data** is its own section in the side menu, with one line per list (Schools, Programmes, Cohorts, Classrooms &
labs, Faculty). Inside a semester plan it sits below Scheduling, apart from the plan's own *Setup & data*, so campus
records are not mistaken for the plan's. The lines open the campus being worked on. The icon-only menu has one Master
Data icon, and the page then shows a list picker. Not shown to a Timetable Viewer.

## Upload Excel

**Upload Excel** opens *Upload <list>* for the list that is open: download that list's blank template (or its
current data, shown only when the list has records), upload the workbook, check it, import. Only that list's
sheet is read (`lists=<key>` on `preview`, `import_file` and `download_template`); rows are matched by code,
nothing is deleted. Once a file is checked the panel goes full screen, so every problem row is readable.

## Where the button shows

| List | Upload Excel and Copy from a semester plan |
|---|---|
| Cohorts, Classrooms & labs, Faculty | Shown (with edit rights on every Master Data list) |
| Schools, Programmes | **Hidden**: small lists, filled once by a server-side upload and then kept by hand with *New …* |

Set per list with `upload: false` in `frontend/src/config/masterData.js`. The Master Data page has no *New campus*
button; campuses are created on the Campuses page. The page header has no "Programme Office" line, since school
users use it too.

**Slots** are not a Master Data list: they are kept in each semester plan (*Semester plan setup*). A new plan
starts from the campus's latest plan's slots, then any Time Slots stored for the campus, then the built-in day.

Column names: `meeting_id` for a programme (Programmes sheet), a cohort's programme (Cohorts sheet) and a faculty
member's Meeting IDs (Faculty sheet); the old `program_id` header is still read. The server-side one-time load
calls the same endpoints without `lists`, which reads every sheet (Schools, Programmes, Cohorts, Rooms, Faculty,
Slots) so cohorts can link to programmes in the same file.

- **Tests:** `frontend/e2e/master-upload-button.spec.js` (Playwright), `timetable_app/tests/test_master_data.py`.
