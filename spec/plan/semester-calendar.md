# Semester calendar

Page `/timetable/plans/<plan>/calendar` (route `Calendar`): holidays, room bookings, teaching days per weekday and
contact hours per course.

- **Menu:** hidden from the side menu (`hidden: true` in `frontend/src/config/nav.js`); the page still opens by
  URL. Set `hidden` back to `false` (or remove it) to show it again.
- **Actions:** *Add holiday* (programme office, while the plan is open). There is no *Book a room* button: new
  one-off room bookings are not made here. Bookings that already exist are still listed with their clash check
  and can be edited or deleted from their row.

## Changes

- **December 2026:** *Book a room* removed; the page hidden from the side menu.

## Tests

- `frontend/e2e/semester-calendar.spec.js` (Playwright).
