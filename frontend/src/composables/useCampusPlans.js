import { computed } from 'vue'
import { createResource } from 'frappe-ui'

// Campuses and their semester plans: one shared request for the side menu's campus tree, the top bar's plan switcher
// and the Campuses pages, so they always show the same list.
const plans = createResource({ url: 'timetable_app.api.session.list_plans', onError: () => {} })
const masters = createResource({ url: 'timetable_app.api.master_data.get_summary', method: 'GET', onError: () => {} })

const newestFirst = (a, b) => String(b.start_date || '').localeCompare(String(a.start_date || ''))
const campuses = computed(() => {
  const names = [...new Set([...(masters.data?.campuses || []), ...(plans.data || []).map((p) => p.campus).filter(Boolean)])].sort()
  return names.map((name) => ({ name, terms: (plans.data || []).filter((p) => p.campus === name).sort(newestFirst) }))
})
const orphans = computed(() => (plans.data || []).filter((p) => !p.campus)) // plans without a campus

// Called by each screen that shows the list when it opens; screens opening together share the running request.
let running = null
function refresh() {
  running ||= Promise.allSettled([plans.reload(), masters.reload()]).finally(() => (running = null))
  return running
}

export function useCampusPlans() {
  return { plans, masters, campuses, orphans, refresh }
}
