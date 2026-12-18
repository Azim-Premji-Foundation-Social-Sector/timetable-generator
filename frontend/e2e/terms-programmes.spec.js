// Terms and Programmes: their own pages in the side menu (moved out of Semester plan setup).
// Optional E2E_VIEWER_USER / E2E_VIEWER_PASSWORD: a Timetable Viewer, to check the pages are read-only for them.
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
})

test.afterAll(async () => {
  if (plan && page) await call(page, 'frappe.client.delete', { doctype: 'TT Plan', name: plan }).catch((e) => console.warn(e.message))
  if (campus && page) await call(page, 'timetable_app.api.master_data.delete_campus', { campus }).catch((e) => console.warn(e.message))
  await page?.close()
})

const url = (p) => `/timetable/plans/${encodeURIComponent(plan)}/${p}`
const panel = () => page.getByRole('dialog')
const menu = () => page.locator('aside, nav').first()

async function confirmDelete() {
  await panel().getByRole('button', { name: 'Delete' }).click()
  const confirm = page.getByRole('dialog').filter({ hasText: /Delete this/ })
  await confirm.getByRole('button', { name: /Delete|Confirm/ }).last().click()
  await expect(page.getByText('Deleted')).toBeVisible()
}

test('the side menu lists Terms and Programmes right after Semester plan setup', async () => {
  await page.goto(url('setup'))
  const labels = (await page.getByRole('link').allInnerTexts()).map((t) => t.trim().split('\n')[0])
  const i = labels.indexOf('Semester plan setup')
  expect(i).toBeGreaterThan(-1)
  expect(labels.slice(i, i + 3)).toEqual(['Semester plan setup', 'Terms', 'Programmes'])
  // the setup page keeps dates and the week, without the two lists
  await expect(page.getByRole('button', { name: 'Add slot' })).toBeVisible()
  await expect(page.getByRole('button', { name: 'Add term' })).toHaveCount(0)
  await expect(page.getByRole('button', { name: 'Add programme' })).toHaveCount(0)

  await page.getByRole('link', { name: /^Terms/ }).click()
  await expect(page).toHaveURL(/\/terms$/)
  await expect(page.getByRole('heading', { name: 'Terms' }).first()).toBeVisible()
  await page.getByRole('link', { name: /^Programmes/ }).click()
  await expect(page).toHaveURL(/\/programmes$/)
  await expect(page.getByRole('heading', { name: 'Programmes' }).first()).toBeVisible()
})

test('Terms: add, refuse bad dates, edit and delete', async () => {
  await page.goto(url('terms')) // direct URL works too
  await expect(page.getByText('No records yet.')).toBeVisible()

  await page.getByRole('button', { name: 'Add term' }).click()
  await panel().getByLabel('Term ID').fill('t1')
  await panel().getByLabel('Start date').fill('2027-03-01')
  await panel().getByLabel('End date').fill('2027-02-01')
  await panel().getByRole('button', { name: 'Create' }).click()
  await expect(panel().getByText('The term ends before it starts.')).toBeVisible() // server rule, dialog stays open

  await panel().getByLabel('End date').fill('2027-04-30')
  await panel().getByRole('button', { name: 'Create' }).click()
  await expect(panel()).toHaveCount(0)
  const row = page.getByRole('row', { name: /T1/ })
  await expect(row).toBeVisible() // stored upper case

  await row.click()
  await expect(panel().getByLabel('Term ID')).toBeDisabled() // the ID is set once
  await panel().getByLabel('End date').fill('2027-05-14')
  await panel().getByRole('button', { name: 'Save' }).click()
  await expect(panel()).toHaveCount(0)
  expect((await call(page, 'frappe.client.get_value', { doctype: 'TT Term', filters: { plan, term_id: 'T1' }, fieldname: 'end_date' })).end_date).toBe('2027-05-14')

  await page.getByRole('row', { name: /T1/ }).click()
  await confirmDelete()
  await expect(page.getByText('No records yet.')).toBeVisible()
})

test('Programmes: add, refuse a duplicate ID, edit and delete; the table fills its width', async () => {
  await page.goto(url('programmes'))
  await page.getByRole('button', { name: 'Add programme' }).click()
  await panel().getByLabel('Programme ID').fill('madev')
  await panel().getByLabel('Name').fill('MA Development')
  await panel().getByLabel('School').fill('SOD')
  await panel().getByRole('button', { name: 'Create' }).click()
  await expect(panel()).toHaveCount(0)
  await expect(page.getByRole('row', { name: /MADEV.*MA Development.*SOD/ })).toBeVisible()

  // regression: a text width ('10rem') used to break the table's width, so headers stopped half way
  const table = await page.locator('table.tt-table').boundingBox()
  const scroller = await page.locator('.tt-scroll').first().boundingBox()
  expect(table.width).toBeGreaterThanOrEqual(scroller.width - 2)

  await page.getByRole('button', { name: 'Add programme' }).click()
  await panel().getByLabel('Programme ID').fill('MADEV')
  await panel().getByRole('button', { name: 'Create' }).click()
  await expect(panel().getByText(/MADEV/)).toBeVisible() // duplicate refused, dialog stays open with the message
  await panel().getByRole('button', { name: 'Cancel' }).click()
  await expect(page.getByRole('row', { name: /MADEV/ })).toHaveCount(1)

  await page.getByRole('row', { name: /MADEV/ }).click()
  await panel().getByLabel('Name').fill('MA in Development')
  await panel().getByRole('button', { name: 'Save' }).click()
  await expect(page.getByRole('row', { name: /MA in Development/ })).toBeVisible()

  // new programmes reach the plan's options (Course Plan, Meeting Slots) without a reload
  const options = await call(page, 'timetable_app.api.data_io.get_options', { plan }, 'GET')
  expect(JSON.stringify(options)).toContain('MADEV')

  await page.getByRole('row', { name: /MADEV/ }).click()
  await confirmDelete()
  await expect(page.getByText('No records yet.')).toBeVisible()
})

test('a Viewer sees both lists read-only', async ({ browser }) => {
  test.skip(!process.env.E2E_VIEWER_USER, 'set E2E_VIEWER_USER / E2E_VIEWER_PASSWORD')
  await call(page, 'frappe.client.insert', { doc: { doctype: 'TT Term', plan, term_id: 'V1', start_date: '2027-01-04', end_date: '2027-02-26' } })
  await call(page, 'frappe.client.insert', { doc: { doctype: 'TT Programme', plan, program_id: 'VP', program_name: 'Viewer prog' } })
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 800 } })
  const viewer = await ctx.newPage()
  const r = await viewer.request.post('/api/method/login', { form: { usr: process.env.E2E_VIEWER_USER, pwd: process.env.E2E_VIEWER_PASSWORD } })
  expect(r.ok()).toBeTruthy()
  for (const [path, add, id] of [['terms', 'Add term', 'V1'], ['programmes', 'Add programme', 'VP']]) {
    await viewer.goto(url(path))
    await expect(viewer.getByRole('row', { name: new RegExp(id) })).toBeVisible()
    await expect(viewer.getByRole('button', { name: add })).toHaveCount(0)
    await viewer.getByRole('row', { name: new RegExp(id) }).click()
    const p = viewer.getByRole('dialog')
    const close = p.getByRole('button', { name: 'Close' }).last() // the footer button (the header has an X too)
    await expect(close).toBeVisible()
    await expect(p.getByRole('button', { name: 'Delete' })).toHaveCount(0)
    await expect(p.getByRole('button', { name: /Save|Create/ })).toHaveCount(0)
    await close.click()
  }
  // the server refuses a viewer's write too, not only the hidden buttons
  const csrf = await viewer.evaluate(() => window.csrf_token)
  const w = await viewer.request.post('/api/method/frappe.client.insert', {
    headers: { 'X-Frappe-CSRF-Token': csrf, Accept: 'application/json' },
    data: { doc: { doctype: 'TT Term', plan, term_id: 'X9', start_date: '2027-01-04', end_date: '2027-01-29' } },
  })
  expect(w.status()).toBe(403)
  await ctx.close()
})
