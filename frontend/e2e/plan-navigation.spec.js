// Opening a semester plan skips Overview, and takes one click from Campuses: Campuses -> plan -> Course Plan.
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

const sectionsPath = () => `/timetable/plans/${encodeURIComponent(plan)}/sections`

test('one click from Campuses: a plan on its campus card opens Course Plan', async () => {
  await page.goto('/timetable/')
  const card = page.locator('.tt-card', { has: page.getByRole('heading', { name: campus, exact: true }) })
  await card.locator(`a[href="${sectionsPath()}"]`).click()
  await expect(page).toHaveURL((u) => u.pathname === sectionsPath())
  await expect(page.getByRole('heading', { name: 'Course Plan' }).first()).toBeVisible()
})

test('the campus name on its card still opens the Campus page', async () => {
  await page.goto('/timetable/')
  await page.getByRole('heading', { name: campus, exact: true }).click()
  await expect(page).toHaveURL((u) => u.pathname === `/timetable/campuses/${encodeURIComponent(campus)}`)
})

test('the plan card on the Campus page opens Course Plan', async () => {
  await page.goto(`/timetable/campuses/${encodeURIComponent(campus)}`)
  await expect(page.locator('.tt-ph a.tt-btn', { hasText: 'Master Data' })).toHaveCount(0) // no Master Data button by the page title
  await expect(page.getByText('Shared by every semester plan on this campus')).toHaveCount(0)
  const card = page.locator('a.tt-plan').first()
  await expect(card.getByText('Progress')).toHaveCount(0)
  await expect(card.getByRole('button', { name: 'Inputs (Excel)' })).toHaveCount(0)
  await card.click()
  await expect(page).toHaveURL((u) => u.pathname === sectionsPath())
  await expect(page.getByRole('heading', { name: 'Course Plan' }).first()).toBeVisible()
})

test('the plan address and old Overview links redirect to Course Plan; Overview is not in the menu', async () => {
  await page.goto(`/timetable/plans/${encodeURIComponent(plan)}`)
  await expect(page).toHaveURL((u) => u.pathname === sectionsPath())
  await expect(page.locator('nav').getByText('Overview', { exact: true })).toHaveCount(0)
  await expect(page.locator('nav').getByText('Course Plan', { exact: true })).toBeVisible()
})

test('the campus tree in the side menu opens a campus and a plan from any page', async () => {
  await page.goto('/timetable/master-data')
  const tree = page.locator('#campus-tree')
  const arrow = tree.getByRole('button', { name: `${campus} semester plans` })
  if ((await arrow.getAttribute('aria-expanded')) === 'false') await arrow.click()
  await tree.locator(`a[href="${sectionsPath()}"]`).click()
  await expect(page).toHaveURL((u) => u.pathname === sectionsPath())
  await expect(tree.locator(`a[href="${sectionsPath()}"]`)).toHaveAttribute('aria-current', 'true') // still there inside the plan
  await tree.locator(`a[href="/timetable/campuses/${encodeURIComponent(campus)}"]`).first().click()
  await expect(page).toHaveURL((u) => u.pathname === `/timetable/campuses/${encodeURIComponent(campus)}`)
})

test('switching plans on the same screen loads the new plan\'s records', async () => {
  const other = await call(page, 'timetable_app.api.data_io.create_plan', { plan_name: `_E2E Other ${campus.slice(-5)}`, campus, start_date: '2027-08-02', end_date: '2027-12-17' })
  try {
    await page.goto(sectionsPath())
    const asked = page.waitForRequest((r) => r.url().includes('/api/') && `${decodeURIComponent(r.url())}${r.postData() || ''}`.includes(other) && !/get_overview|get_options/.test(r.url()))
    await page.locator(`#campus-tree a[href="/timetable/plans/${encodeURIComponent(other)}/sections"]`).click()
    await asked
  } finally {
    await call(page, 'frappe.client.delete', { doctype: 'TT Plan', name: other })
  }
})
