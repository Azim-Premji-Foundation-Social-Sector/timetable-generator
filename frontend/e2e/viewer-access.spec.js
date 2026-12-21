// A Timetable Viewer sees timetables only (APU feedback): plan opens on My timetable, the menu has only timetable
// screens, input pages send them back, the server refuses input data, and there is no Settings or Open Desk.
// The viewer is a throwaway account made here; E2E_VIEWER_SID (a session for it) is needed to sign in as them,
// so locally the test runner creates both; otherwise the test is skipped.
import { expect, test } from '@playwright/test'
import { call, login } from './helpers.js'

test.describe.configure({ mode: 'serial' })

const viewerSid = process.env.E2E_VIEWER_SID
const plan = process.env.E2E_VIEWER_PLAN

test('a Viewer sees timetables only', async ({ browser }) => {
  test.skip(!viewerSid || !plan, 'set E2E_VIEWER_SID and E2E_VIEWER_PLAN (a Timetable Viewer session and a plan it can see)')
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 800 } })
  const page = await ctx.newPage()
  const r = await page.goto(`/api/method/frappe.auth.get_logged_user?sid=${viewerSid}`)
  expect(r.ok()).toBeTruthy()

  // the plan opens on My timetable
  await page.goto(`/timetable/plans/${encodeURIComponent(plan)}`)
  await expect(page).toHaveURL(/\/my-timetable/)
  const nav = page.locator('nav')
  for (const item of ['My timetable', 'Free slots', 'Versions & review', 'Reports & exports']) await expect(nav.getByRole('link', { name: item })).toBeVisible()
  for (const item of ['Course Plan', 'Master Data', 'Faculty availability', 'Check & generate']) await expect(nav.getByRole('link', { name: item })).toHaveCount(0)
  await expect(nav.getByText('Settings')).toHaveCount(0)

  // an input page by URL goes back to My timetable
  await page.goto(`/timetable/plans/${encodeURIComponent(plan)}/sections`)
  await expect(page).toHaveURL(/\/my-timetable/)

  // no Settings or Open Desk in the name menu
  await page.getByRole('button', { name: /^Account:/ }).click()
  await expect(page.getByRole('menuitem', { name: 'Log out' })).toBeVisible()
  await expect(page.getByRole('menuitem', { name: 'Open Desk' })).toHaveCount(0)
  await expect(page.getByRole('menuitem', { name: 'Settings' })).toHaveCount(0)
  await page.keyboard.press('Escape')

  // Reports: no input workbook; the server refuses input data either way
  await page.goto(`/timetable/plans/${encodeURIComponent(plan)}/reports`)
  await expect(page.getByRole('button', { name: 'Download input workbook' })).toHaveCount(0)
  const sections = await page.request.get('/api/method/frappe.client.get_list', { params: { doctype: 'TT Section', filters: JSON.stringify({ plan }) } })
  expect(sections.status()).toBe(403)
  await expect(call(page, 'timetable_app.api.data_io.export_inputs', { plan }, 'GET')).rejects.toThrow(/403/)
  await ctx.close()
})

test('an admin still has Settings, without Open Desk', async ({ page }) => {
  await login(page)
  await page.getByRole('button', { name: /^Account:/ }).click()
  await expect(page.getByRole('menuitem', { name: 'Settings' })).toBeVisible()
  await expect(page.getByRole('menuitem', { name: 'Open Desk' })).toHaveCount(0)
})
