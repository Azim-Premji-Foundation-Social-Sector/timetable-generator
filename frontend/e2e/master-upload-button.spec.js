// Master Data: Upload Excel and Copy from a semester plan are offered on Cohorts, Classrooms & labs and Faculty only.
// Schools and Programmes are kept by hand; Slots is not a Master Data list (slots live in each semester plan).
// The upload panel covers the open list: its blank template, its current data only when it has records, and it
// goes full screen once a file is checked. No New campus button here (campuses are made on Campuses).
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { expect, test } from '@playwright/test'
import { call, login } from './helpers.js'

const here = path.dirname(fileURLToPath(import.meta.url))
const FIXTURE = path.join(here, 'fixtures', 'faculty_with_problems.xlsx') // one good row, one bad email

test.describe.configure({ mode: 'serial' })

let page
let campus

test.beforeAll(async ({ browser }) => {
  page = await browser.newPage({ viewport: { width: 1280, height: 800 } })
  await login(page)
  const h = Math.random().toString(36).slice(2, 7).toUpperCase()
  campus = (await call(page, 'frappe.client.insert', { doc: { doctype: 'TT Campus', campus_name: `_E2E Campus ${h}` } })).name
})

test.afterAll(async () => {
  if (campus && page) await call(page, 'timetable_app.api.master_data.delete_campus', { campus }).catch((e) => console.warn(e.message))
  await page?.close()
})

const upload = () => page.getByRole('button', { name: 'Upload Excel' })
const copy = () => page.getByRole('button', { name: 'Copy from a semester plan' })
const panel = () => page.locator('aside, [role="dialog"]').filter({ hasText: 'Blank template' }).last()

async function openList(list) {
  await page.goto(`/timetable/master-data/${list}?campus=${encodeURIComponent(campus)}`)
  await expect(page.locator('.tt-card-h h2')).toBeVisible() // the list has loaded
  await page.waitForLoadState('networkidle') // and the header actions with it
  await expect(page.getByRole('button', { name: 'New campus' })).toHaveCount(0)
}

test('Slots is not in the Master Data menu', async () => {
  await openList('schools')
  await expect(page.getByRole('link', { name: /Slots$/ })).toHaveCount(0)
})

for (const list of ['schools', 'programmes']) {
  test(`no Upload Excel or Copy on ${list}`, async () => {
    await openList(list)
    await expect(upload()).toHaveCount(0)
    await expect(copy()).toHaveCount(0)
  })
}

for (const [list, label] of [['cohorts', 'Cohorts'], ['rooms', 'Classrooms & labs'], ['faculty', 'Faculty']]) {
  test(`Upload Excel on ${list} offers its blank template, no current data while empty`, async () => {
    await openList(list)
    await expect(copy()).toBeVisible()
    await upload().click()
    await expect(page.getByText(`Upload ${label}`)).toBeVisible()
    await expect(page.getByRole('button', { name: 'Blank template' })).toBeVisible()
    await expect(page.getByRole('button', { name: /^Current / })).toHaveCount(0)
  })
}

test('Faculty: current data download once there are records; full screen after a file is checked', async () => {
  await call(page, 'frappe.client.insert', { doc: { doctype: 'TT Faculty Master', campus, faculty_id: 'e2e.one@apu.edu.in', meeting_ids: 'madev' } })
  await openList('faculty')
  await expect(page.getByRole('row', { name: /e2e\.one@apu\.edu\.in.*MADEV/ })).toBeVisible() // Meeting ID column, no School
  await expect(page.getByRole('columnheader', { name: 'School' })).toHaveCount(0)
  await upload().click()
  await expect(page.getByRole('button', { name: 'Current faculty (1)' })).toBeVisible()
  const narrow = (await panel().boundingBox()).width
  expect(narrow).toBeLessThan(900)
  await page.locator('input[type="file"]').setInputFiles(FIXTURE)
  await expect(page.getByText('1 row will be skipped')).toBeVisible()
  await expect(page.getByRole('cell', { name: 'not-an-email' })).toBeVisible()
  expect((await panel().boundingBox()).width).toBeGreaterThan(1200) // full screen
  await expect(page.getByRole('button', { name: 'Import 1 row' })).toBeVisible()
})

test('switching lists in the side menu hides and shows the button', async () => {
  await openList('cohorts')
  await expect(upload()).toBeVisible()
  await page.getByRole('link', { name: 'Master Data: Programmes' }).click()
  await expect(page).toHaveURL(/master-data\/programmes/)
  await expect(upload()).toHaveCount(0)
  await page.getByRole('link', { name: 'Master Data: Faculty' }).click()
  await expect(upload()).toBeVisible()
})
