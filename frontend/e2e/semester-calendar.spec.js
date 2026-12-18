// Semester calendar: hidden from the side menu but still opens by URL; no "Book a room" action; holidays are still added here, and existing room bookings still show
// (with their clash check) and can be edited or deleted.
import { expect, test } from '@playwright/test'
import { call, login } from './helpers.js'

test.describe.configure({ mode: 'serial' })

let page
let campus
let plan

test.beforeAll(async ({ browser }) => {
  page = await browser.newPage({ viewport: { width: 1280, height: 800 } })
  await login(page)
  const h = Math.random().toString(36).slice(2, 7).toUpperCase()
  campus = (await call(page, 'frappe.client.insert', { doc: { doctype: 'TT Campus', campus_name: `_E2E Campus ${h}` } })).name
  plan = await call(page, 'timetable_app.api.data_io.create_plan', { plan_name: `_E2E Term ${h}`, campus, start_date: '2027-01-04', end_date: '2027-05-28' })
  await call(page, 'frappe.client.insert', { doc: { doctype: 'TT Room', plan, room_id: 'R1', room_name: 'Room 1', room_type: 'CLASSROOM', capacity: 40 } })
  // a booking made before the button was removed
  await call(page, 'frappe.client.insert', { doc: { doctype: 'TT Room Booking', plan, booking_date: '2027-02-10', slot_index: 0, room_id: 'R1', title: 'Old exam' } })
})

test.afterAll(async () => {
  if (plan && page) await call(page, 'frappe.client.delete', { doctype: 'TT Plan', name: plan }).catch((e) => console.warn(e.message))
  if (campus && page) await call(page, 'timetable_app.api.master_data.delete_campus', { campus }).catch((e) => console.warn(e.message))
  await page?.close()
})

const panel = () => page.getByRole('dialog')

test('Semester calendar is hidden from the side menu but still opens by URL', async () => {
  await page.goto(`/timetable/plans/${encodeURIComponent(plan)}/setup`)
  await expect(page.getByRole('link', { name: /^Semester plan setup/ })).toBeVisible()
  await expect(page.getByRole('link', { name: /^Semester calendar/ })).toHaveCount(0)
  await page.goto(`/timetable/plans/${encodeURIComponent(plan)}/calendar`)
  await expect(page.getByRole('heading', { name: 'Semester calendar' }).first()).toBeVisible()
})

test('no Book a room; Add holiday is the page action and still works', async () => {
  await page.goto(`/timetable/plans/${encodeURIComponent(plan)}/calendar`)
  await expect(page.getByRole('heading', { name: 'Semester calendar' }).first()).toBeVisible()
  await expect(page.getByRole('button', { name: 'Book a room' })).toHaveCount(0)

  await page.getByRole('button', { name: 'Add holiday' }).click()
  await expect(panel()).toBeVisible()
  await panel().getByLabel('Date').fill('2027-01-26')
  await panel().getByLabel('Description').fill('Republic Day')
  await panel().getByRole('button', { name: 'Create' }).click()
  await expect(panel()).toHaveCount(0)
  await expect(page.getByText('Republic Day')).toBeVisible()
})

test('existing room bookings still show and can be edited and deleted', async () => {
  await page.goto(`/timetable/plans/${encodeURIComponent(plan)}/calendar`)
  const row = page.getByRole('row', { name: /Old exam/ })
  await expect(row).toBeVisible()
  await row.getByRole('button', { name: 'Edit' }).click()
  await panel().getByLabel('Title').fill('Old exam (moved)')
  await panel().getByRole('button', { name: 'Save' }).click()
  await expect(page.getByRole('row', { name: /Old exam \(moved\)/ })).toBeVisible()

  await page.getByRole('row', { name: /Old exam/ }).getByRole('button', { name: 'Edit' }).click()
  await panel().getByRole('button', { name: 'Delete' }).click()
  await page.getByRole('dialog').filter({ hasText: /Delete this/ }).getByRole('button', { name: /Delete|Confirm/ }).last().click()
  await expect(page.getByText('No bookings yet.')).toBeVisible()
})
