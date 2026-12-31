# Campuses and terms

A **campus** (`TT Campus`) owns its Master Data (schools, programmes, cohorts, rooms, faculty, time slots)
and its **terms** (`TT Plan`, one per timetable cycle).

## Screens
- **Campuses** (`/timetable`): one card per campus. The card lists the campus's 3 newest semester plans; clicking one
  opens its Course Plan (**one click** from Campuses). The campus name opens the Campus page, and *All N semester
  plans* appears when there are more than 3. *New campus* shows for people with create permission on `TT Campus`.
- **Campus** (`/timetable/campuses/<campus>`): the campus's terms only. Master Data has no button or count cards
  here; open it from the side menu. With no terms and no Master Data, the empty state still links to Master Data.
- **Opening a semester plan** goes straight to its **Course Plan**: from a plan on the Campuses page, a plan card on
  the Campus page, the plan switcher in the top bar, or a new plan. There is no Overview page; `/timetable/plans/<plan>` and old
  Overview links redirect to Course Plan. Every other page is in the side menu, and the campus name in the top bar
  goes back to the Campus page.

### Campus tree in the side menu
On every page, **Campuses** in the side menu has a tree of campuses and their semester plans (`CampusNavTree.vue`).

- The arrow beside a campus opens its plans; the campus name opens the Campus page; a plan opens like anywhere else
  (Course Plan, or My timetable for a Timetable Viewer). The campus and plan in use are open and highlighted.
- Each campus lists its 5 newest plans, plus the one in use if older; *All N semester plans* opens the Campus page.
- The arrow on **Campuses** folds the whole tree away (remembered per browser). The icon-only menu has no tree.
- People see only the campuses and plans they may read (`get_summary`, `list_plans`). The tree, the top bar switcher and
  the Campuses pages share one request (`useCampusPlans.js`).

### Card layout
Campus cards and term cards use `.tt-card-grid`: columns of at least 340px that keep their width
(`auto-fill`), so a single card no longer stretches across the page. At 1280px with the side menu open
that's 3 per row; on phones, 1. Cards in a row share a height, with the footer pinned to the bottom.
A long term name is cut off with "…" and shown in full on hover.
A term card shows the name, status, Sections / Faculty / Versions counts, dates, and *Timetable (Excel)* once
a version is active. It has no progress bar (the steps are not done in order) and no inputs download.

Terms are listed newest first. Past **8 terms**, the older ones are folded behind *Show all N terms*,
and a search box (name, cycle or status) appears next to the Terms heading.

## New term dialog
Opened from *New term* on the Campus page.

| Field | Notes |
|---|---|
| Campus | Only when the dialog is opened without a campus. Required. |
| Term name | Required. Suggested as `<campus> <cycle name>` until the user types their own. |
| Cycle name | Optional, e.g. *January 2027*. |
| Starts on / Ends on | Optional dates, side by side (stacked on phones). *Ends on* cannot be before *Starts on* (checked in the dialog and in `TT Plan.validate`). |
| Start from | Only when the campus already has terms: an empty term, or a copy of one. |

Errors show under the field (no browser tooltips). Server errors show at the bottom of the form.

## Delete a campus
- **Who:** anyone with **delete** permission on `TT Campus`. Shipped for **System Manager** and **Timetable
  Super Admin** only; Timetable Admin, Approver, Viewer and the school roles cannot delete a campus. A System
  Manager can change this on Users & access → Roles. `get_summary(campus)` returns `can_delete_campus`, which
  shows the *Delete campus* button on the Campus page; everyone else does not see it, and the endpoint refuses
  them too.
- **Endpoint:** `timetable_app.api.master_data.delete_campus(campus)`, POST only. It checks read access to the
  campus and delete permission on it, then deletes its Master Data (cohorts, faculty, programmes, schools,
  rooms, slots, in that order), then the campus. Each record is deleted with normal permission checks.
- **Refused when:**
  - the campus has semester plans, including ones the user can't see. The dialog names them; delete or move each
    one on its [Semester plan setup](../plan/semester-plan-setup.md) first.
  - people are limited to the campus by a User Permission. Removing it would give them every campus, so
    their access is changed by hand in Settings → Roles first.
- **Confirmation:** the user types the campus name. The dialog says how many Master Data records will go.
  It cannot be undone.
- **Tests:** `timetable_app/tests/test_master_data.py` (`test_delete_campus_*`).
