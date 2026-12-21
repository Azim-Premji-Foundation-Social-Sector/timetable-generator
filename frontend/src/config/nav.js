// Side menu, in the same groups and order as the prototype. `viewer`: shown to a timetable-only person (Timetable
// Viewer); `settings`: only for people who may open Settings (Timetable Admin / Super Admin).
export const NAV = [
  {
    group: 'Workspace',
    items: [
      // Overview is skipped (the plan opens on Course Plan); kept hidden so its page title stays defined
      { label: 'Overview', icon: 'lucide-house', route: 'Overview', hidden: true },
      { label: 'My timetable', icon: 'lucide-user', route: 'MyTimetable', viewer: true },
    ],
  },
  {
    group: 'Setup & data',
    items: [
      { label: 'Master Data', icon: 'lucide-database', route: 'MasterData', app: true },
      { label: 'Semester plan setup', icon: 'lucide-calendar', route: 'PlanSetup' },
      { label: 'Terms', icon: 'lucide-calendar-range', route: 'Terms' },
      { label: 'Programmes', icon: 'lucide-graduation-cap', route: 'Programmes' },
      // hidden from the menu for now; the page still opens by URL (/plans/<plan>/calendar)
      { label: 'Semester calendar', icon: 'lucide-clock', route: 'Calendar', hidden: true },
      { label: 'Course Plan', icon: 'lucide-book-open', route: 'Sections', badge: 'sections' },
      { label: 'Meeting Slots', icon: 'lucide-users', route: 'Meetings' },
      { label: 'Faculty availability', icon: 'lucide-user-round', route: 'Faculty', badge: 'faculty' },
      { label: 'Classrooms & labs', icon: 'lucide-door-open', route: 'Rooms' },
      { label: 'Categories', icon: 'lucide-tag', route: 'Categories' },
      // Bulk upload (Import) is hidden from the menu: Course Plan has its own upload (APU workflow doc). The page still opens by URL.
      { label: 'Changes to verify', icon: 'lucide-badge-check', route: 'Changes', badge: 'changes' },
    ],
  },
  {
    group: 'Scheduling',
    items: [
      { label: 'Rules & preferences', icon: 'lucide-sliders-horizontal', route: 'Rules' },
      { label: 'Check & generate', icon: 'lucide-play', route: 'Generate', badge: 'generate' },
      { label: 'Timetable checks', icon: 'lucide-check', route: 'Checks', badge: 'checks' },
      { label: 'Free slots', icon: 'lucide-calendar-search', route: 'FreeSlots', viewer: true },
      { label: 'What-if', icon: 'lucide-flask-conical', route: 'WhatIf' },
      { label: 'Change requests', icon: 'lucide-move', route: 'ChangeRequests', badge: 'requests' },
      { label: 'Versions & review', icon: 'lucide-layers', route: 'Versions', badge: 'versions', viewer: true },
      { label: 'Reports & exports', icon: 'lucide-file-text', route: 'Reports', viewer: true },
    ],
  },
  {
    group: 'Admin',
    items: [
      { label: 'Activity & messages', icon: 'lucide-bell', route: 'Activity' },
      { label: 'Users & access', icon: 'lucide-key-round', route: 'Access', app: true, adminOnly: true },
      { label: 'Settings', icon: 'lucide-settings', action: 'settings', settings: true },
    ],
  },
]

// Side menu outside a term (campuses, a campus's terms, Master Data)
export const HOME_NAV = [
  { group: 'Workspace', items: [{ label: 'Campuses', icon: 'lucide-map-pin', route: 'Campuses', app: true, viewer: true }] },
  { group: 'Setup & data', items: [{ label: 'Master Data', icon: 'lucide-database', route: 'MasterData', app: true }] },
  {
    group: 'Admin',
    items: [
      { label: 'Users & access', icon: 'lucide-key-round', route: 'Access', app: true, adminOnly: true },
      { label: 'Settings', icon: 'lucide-settings', action: 'settings', settings: true },
    ],
  },
]

export const PAGE_TITLES = Object.fromEntries(
  NAV.flatMap((g) => g.items).filter((i) => !i.app && !i.action).map((i) => [i.route, i.label]),
)
