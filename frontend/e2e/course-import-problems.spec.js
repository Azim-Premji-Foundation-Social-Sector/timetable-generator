// Course list import with a file that has problems: a clear status, skipped rows with how to fix them,
// grouped checks, and a CSV of every problem. Nothing is imported.
// Fixture rows: DEV101 s1 and DEV102 s1 are fine to add; DEV101 s1 again (duplicate) and DEV103 with
// section "one" are skipped.
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { expect, test } from '@playwright/test'
import { call, login } from './helpers.js'

const here = path.dirname(fileURLToPath(import.meta.url))
const FIXTURE = path.join(here, 'fixtures', 'course_plan_with_problems.xlsx')

test.describe.configure({ mode: 'serial' })

let page
let campus
let plan

test.beforeAll(async ({ browser }) => {
  page = await browser.newPage({ viewport: { width: 1280, height: 1000 } })
  await login(page)
  const h = Math.random().toString(36).slice(2, 7).toUpperCase()
  campus = (await call(page, 'frappe.client.insert', { doc: { doctype: 'TT Campus', campus_name: `_E2E Campus ${h}` } })).name
  plan = await call(page, 'timetable_app.api.data_io.create_plan', { plan_name: `_E2E Term ${h}`, campus })
})

test.afterAll(async () => {
  if (plan) await call(page, 'frappe.client.delete', { doctype: 'TT Plan', name: plan }).catch((e) => console.warn(e.message))
  if (campus) await call(page, 'timetable_app.api.master_data.delete_campus', { campus }).catch((e) => console.warn(e.message))
  await page?.close()
})

test('a file with problems shows what is skipped, why, and how to fix it', async () => {
  await page.goto(`/timetable/plans/${encodeURIComponent(plan)}/sections`)
  await page.getByRole('button', { name: 'Import' }).click()
  const dialog = page.getByRole('dialog')
  await dialog.locator('input[type="file"]').setInputFiles(FIXTURE)

  await expect(dialog.getByRole('status').filter({ hasText: '2 rows ready to import, 2 will be skipped' })).toBeVisible()
  await expect(dialog.getByText('2 rows will be skipped')).toBeVisible()
  const skipped = dialog.locator('table tbody tr')
  await expect(skipped).toHaveCount(2)
  await expect(skipped.nth(0)).toContainText('Listed more than once')
  await expect(skipped.nth(0)).toContainText('Keep one row for each Course_ID and section_number')
  await expect(skipped.nth(1)).toContainText('Section number is not a number')
  await expect(skipped.nth(1)).toContainText('DEV103')
  // this campus has no Master Data: one note, not an error, and no internal keys like DEV101__Section_1
  await expect(dialog.getByText('Master Data not checked')).toBeVisible()
  await expect(dialog.getByText('1 note')).toBeVisible()
  await expect(dialog.getByText(/__Section_/)).toHaveCount(0)

  const [download] = await Promise.all([page.waitForEvent('download'), dialog.getByRole('button', { name: 'Download list of problems (CSV)' }).click()])
  const csv = fs.readFileSync(await download.path(), 'utf8')
  expect(csv).toContain('"Row skipped","Course_Plan","4","DEV101 section 1","Listed more than once"')
  expect(csv).toContain('"Note"')

  await expect(dialog.getByRole('button', { name: 'Import 2 rows' })).toBeEnabled()
  await dialog.getByRole('button', { name: 'Cancel' }).click()
  expect(await call(page, 'frappe.client.get_count', { doctype: 'TT Section', filters: { plan } })).toBe(0)
})
