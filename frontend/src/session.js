import { reactive } from 'vue'
import { call } from 'frappe-ui'
import { applyAppearance } from './utils/theme'

export const session = reactive({
  loaded: false,
  user: null,
  full_name: '',
  roles: [],
  is_manager: false,
  school_access: null, // { view, edit } school codes for school-role holders; null = not limited
  write_doctypes: [],
  is_approver: false,
  can_manage_access: false, // Users & access page (System Manager)
  can_edit_preferences: false, // Rules & preferences weights (programme office or a school PO editor)
  has_access: false,
  timetable_only: false, // Timetable Viewer only: timetable screens, no input data (the server enforces it)
  can_open_settings: false, // Settings: Timetable Admin / Super Admin
})

// Where a semester plan opens: Course Plan, or My timetable for someone who sees timetables only
export const planHome = () => (session.timetable_only ? 'MyTimetable' : 'Sections')
// Screens a timetable-only person may open (APU feedback: Timetable Viewer sees timetables, no input data)
export const TIMETABLE_ROUTES = new Set(['Campuses', 'Campus', 'MyTimetable', 'Versions', 'Review', 'FreeSlots', 'Reports', 'NotFound'])

export async function loadSession() {
  if (session.loaded) return session
  const boot = window.tt_session
  const data = boot && boot.user ? boot : await call('timetable_app.api.session.get_session')
  Object.assign(session, data, { loaded: true })
  applyAppearance(session.appearance) // brand colours and font from TT Settings
  return session
}

export function logout() {
  call('logout').finally(() => (window.location.href = '/login'))
}
