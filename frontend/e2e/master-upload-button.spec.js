// Master Data: Upload Excel and Copy from a semester plan are offered on Cohorts, Classrooms & labs and Faculty, not on
// Schools, Programmes or Slots (small lists kept by hand). No New campus button here (campuses are made on Campuses).
import { expect, test } from '@playwright/test'
import { call, login } from './helpers.js'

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

async function openList(list) {
  await page.goto(`/timetable/master-data/${list}?campus=${encodeURIComponent(campus)}`)
  await expect(page.locator('.tt-card-h h2')).toBeVisible() // the list has loaded
  await page.waitForLoadState('networkidle') // and the header actions with it
  await expect(page.getByRole('button', { name: 'New campus' })).toHaveCount(0)
}

for (const list of ['schools', 'programmes', 'slots']) {
  test(`no Upload Excel or Copy on ${list}`, async () => {
    await openList(list)
    await expect(upload()).toHaveCount(0)
    await expect(copy()).toHaveCount(0)
  })
}

for (const list of ['cohorts', 'rooms', 'faculty']) {
  test(`Upload Excel on ${list} still opens the upload panel`, async () => {
    await openList(list)
    await expect(copy()).toBeVisible()
    await upload().click()
    await expect(page.getByText('Upload master data')).toBeVisible()
  })
}

test('switching lists in the side menu hides and shows the button', async () => {
  await openList('cohorts')
  await expect(upload()).toBeVisible()
  await page.getByRole('link', { name: /^Slots/ }).click()
  await expect(page).toHaveURL(/master-data\/slots/)
  await expect(upload()).toHaveCount(0)
  await page.getByRole('link', { name: /^Faculty/ }).click()
  await expect(upload()).toBeVisible()
})
