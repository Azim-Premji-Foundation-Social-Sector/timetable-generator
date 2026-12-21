// Semester plan setup: no "Slots blocked every day", no Week structure description, and a whole-week grid
// that repeats the day's slots on every teaching day with their slot numbers (day × slots a day + slot).
import { expect, test } from '@playwright/test'
import { call, login } from './helpers.js'

test.describe.configure({ mode: 'serial' })

let page
let campus
let plan

test.beforeAll(async ({ browser }) => {
  page = await browser.newPage({ viewport: { width: 1280, height: 900 } })
  await login(page)
  const h = Math.random().toString(36).slice(2, 7).toUpperCase()
  campus = (await call(page, 'frappe.client.insert', { doc: { doctype: 'TT Campus', campus_name: `_E2E Campus ${h}` } })).name
  plan = await call(page, 'timetable_app.api.data_io.create_plan', { plan_name: `_E2E Term ${h}`, campus, start_date: '2027-01-04', end_date: '2027-05-28' })
})

test.afterAll(async () => {
  if (plan && page) await call(page, 'frappe.client.delete', { doctype: 'TT Plan', name: plan }).catch((e) => console.warn(e.message))
  if (campus && page) await call(page, 'timetable_app.api.master_data.delete_campus', { campus }).catch((e) => console.warn(e.message))
  await page?.close()
})

test('week structure shows every teaching day with its slot numbers', async () => {
  const doc = await call(page, 'frappe.client.get', { doctype: 'TT Plan', name: plan })
  const days = doc.teaching_days.split(',')
  const spd = doc.slots.length
  await page.goto(`/timetable/plans/${encodeURIComponent(plan)}/setup`)
  await expect(page.getByRole('heading', { name: 'Week structure' })).toBeVisible()
  await expect(page.getByText('Slots blocked every day')).toHaveCount(0)
  await expect(page.getByText('Regular days and slots are where sessions go by default')).toHaveCount(0)
  await expect(page.getByText(/Time slots match the .* Time Slots in Master Data/)).toHaveCount(0)

  const grid = page.getByRole('table', { name: 'Slot numbers for the whole week' })
  await expect(grid.locator('thead th')).toHaveText(['Slot', ...days])
  await expect(grid.locator('tbody tr')).toHaveCount(spd)
  // first row: slot 0 on each day; last cell: the last slot of the week
  await expect(grid.locator('tbody tr').first().locator('td span')).toHaveText(days.map((_, d) => String(d * spd)))
  await expect(grid.locator('tbody tr').last().locator('td span').last()).toHaveText(String(days.length * spd - 1))

  // adding a slot (not saved) renumbers the week straight away
  await page.getByRole('button', { name: 'Add slot' }).click()
  await expect(grid.locator('tbody tr')).toHaveCount(spd + 1)
  await expect(grid.locator('tbody tr').first().locator('td span').nth(1)).toHaveText(String(spd + 1))
  // changing the week shows no "The week structure will change" warning
  await page.getByRole('button', { name: days[0], exact: true }).first().click()
  await expect(page.getByText('The week structure will change')).toHaveCount(0)
  await expect(grid.locator('thead th')).toHaveText(['Slot', ...days.slice(1)])
})

test('saving asks first when a day or slot is removed, not when one is added', async () => {
  const before = await call(page, 'frappe.client.get', { doctype: 'TT Plan', name: plan })
  const days = before.teaching_days.split(',')
  const last = days[days.length - 1]
  await page.goto(`/timetable/plans/${encodeURIComponent(plan)}/setup`)
  await expect(page.getByRole('heading', { name: 'Week structure' })).toBeVisible()

  // adding a slot saves straight away
  await page.getByRole('button', { name: 'Add slot' }).click()
  await page.getByRole('button', { name: 'Save', exact: true }).click()
  await expect(page.getByText('Saved')).toBeVisible()
  const added = await call(page, 'frappe.client.get', { doctype: 'TT Plan', name: plan })
  expect(added.slots.length).toBe(before.slots.length + 1)

  // removing a day asks first; Cancel keeps the plan as it was
  await page.getByRole('button', { name: last, exact: true }).first().click()
  await page.getByRole('button', { name: 'Save', exact: true }).click()
  const ask = page.getByRole('dialog')
  await expect(ask.getByText(`Remove ${last}?`)).toBeVisible()
  await expect(ask.getByText('will be lost when you save')).toBeVisible()
  await ask.getByRole('button', { name: 'Cancel' }).click()
  expect((await call(page, 'frappe.client.get', { doctype: 'TT Plan', name: plan })).teaching_days).toBe(before.teaching_days)

  // confirming saves without that day
  await page.getByRole('button', { name: 'Save', exact: true }).click()
  await page.getByRole('dialog').getByRole('button', { name: 'Save' }).click()
  await expect.poll(async () => (await call(page, 'frappe.client.get', { doctype: 'TT Plan', name: plan })).teaching_days).toBe(days.slice(0, -1).join(','))
})
