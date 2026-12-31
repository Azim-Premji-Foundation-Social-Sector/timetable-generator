# Semester plan setup

Page: `/timetable/plans/<plan>/setup` ([PlanSetup.vue](../../frontend/src/pages/PlanSetup.vue)).

## Semester plan
Name, campus, year / month / career, and the semester dates.

*Slots blocked every day* (`TT Plan.lunch_slots`) is no longer offered. The field stays in the DocType and the
engine still honours it, so a plan that already has a value shows the input until it is cleared and saved.

## Delete a semester plan
- **Delete semester plan** at the top of the page. Shown to people with **delete** permission on this `TT Plan`
  (`get_overview` returns `can_delete`): shipped for System Manager, Timetable Super Admin, and Timetable Admin on
  their own campuses.
- The user types the plan's name. The dialog says how many course sections and timetable versions go with it.
  All the plan's data is deleted; Master Data is kept. It cannot be undone.
- **Refused** (`TTPlan.on_trash`, so in Desk too) while a timetable is being generated, while the plan is
  published (status *Finalised*: reopen it on Versions & review) or frozen (unfreeze it on Changes to verify).
- **Test:** `test_campus_access.py` (`test_delete_semester_plan`).

## Week structure
- **Teaching days** and **Regular days**, then the **slots of one day** (label, start, end, regular). The same
  slots repeat on every teaching day.
- No description under the heading, no "Time slots match … Master Data" line, and no "The week structure will
  change" warning while editing. The *Use Master Data slots* notice still shows when the plan's slots differ from
  the campus's. Saving still refuses a week change on a plan that has timetable versions, and still reports slot
  values dropped from removed days or slots.
- **Save asks first when a day or slot is removed**: "Remove Sat?" — faculty availability, allowed slots and meeting
  slots on it are lost. Adding or moving slots and days saves without asking.
- **Terms** and **Programmes** are separate pages in the side menu (after Semester plan setup), not part of this page.
- **Whole week with slot numbers**: a grid of slots × teaching days showing each cell's slot number,
  `day index × slots a day + slot index` (from 0), e.g. 6 slots a day → Mon 0–5, Tue 6–11. These are the numbers
  used in allowed slots, meeting slots and availability. Regular slots on regular days are highlighted. The grid
  follows unsaved edits (adding, removing or moving a slot, toggling a day) straight away.
