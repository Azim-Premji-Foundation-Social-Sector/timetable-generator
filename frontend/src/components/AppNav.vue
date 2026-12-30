<template>
  <nav class="flex h-full flex-col gap-0.5 overflow-y-auto overflow-x-hidden border-r border-[var(--tt-line)] bg-[var(--tt-surface)] px-2.5 pb-3 pt-3 text-[var(--tt-fg)] transition-[width] duration-150"
    :class="collapsed ? 'w-[68px]' : 'w-64'" aria-label="Modules">
    <template v-for="(g, gi) in groups" :key="g.group">
      <div v-if="!collapsed" class="px-2.5 pb-1.5 pt-3 text-[11px] font-semibold uppercase tracking-[.09em] text-[var(--tt-muted)]" :class="{ '!pt-1': gi === 0 }">{{ g.group }}</div>
      <hr v-else-if="gi" class="mx-2 my-2 border-[var(--tt-line-soft)]" />
      <template v-for="item in g.items" :key="item.label">
      <div class="relative">
      <component :is="item.action ? 'button' : 'router-link'" v-bind="item.action ? { type: 'button' } : { to: to(item) }"
        :aria-current="isCurrent(item) ? 'page' : undefined" :title="collapsed ? item.label : item.title" :aria-label="collapsed ? item.label : item.title"
        class="relative flex min-h-10 w-full items-center gap-3 rounded-[8px] px-2.5 py-2 text-left text-[14px] text-[var(--tt-fg)] no-underline hover:bg-[var(--tt-surface-2)] aria-[current=page]:bg-[var(--tt-accent-soft)] aria-[current=page]:font-semibold aria-[current=page]:text-[var(--tt-accent)] aria-[current=page]:shadow-[inset_4px_0_0_var(--tt-brand-2)]"
        :class="{ 'justify-center !px-0': collapsed, 'pr-10': hasTree(item) }" @click="onItem(item)">
        <span :class="item.icon" class="size-[18px] shrink-0 opacity-80" aria-hidden="true" />
        <span v-if="!collapsed" class="min-w-0 flex-1 truncate">{{ item.label }}</span>
        <template v-if="badge(item)">
          <span v-if="collapsed" class="absolute right-2 top-2 size-2 rounded-full" :class="badge(item).tone === 'bad' ? 'bg-[var(--tt-bad)]' : badge(item).tone === 'warn' ? 'bg-[var(--tt-brand-2)]' : 'bg-[var(--tt-accent)]'" aria-hidden="true" />
          <span v-else :title="badge(item).title" class="ml-auto rounded-full px-[7px] py-px text-[11.5px] font-medium tabular-nums"
            :class="{ 'bg-[var(--tt-surface-2)] text-[var(--tt-muted)]': !badge(item).tone, 'bg-[var(--tt-brand-2)] text-[var(--tt-on-brand-2)]': badge(item).tone === 'warn', 'bg-[var(--tt-bad-soft)] text-[var(--tt-bad)]': badge(item).tone === 'bad' }">
            {{ badge(item).text }}
          </span>
        </template>
      </component>
      <button v-if="hasTree(item)" type="button" class="absolute right-1.5 top-1.5 grid size-7 place-items-center rounded-[6px] text-[var(--tt-muted)] hover:bg-[var(--tt-surface-2)] hover:text-[var(--tt-fg)]"
        :aria-expanded="treeOpen" aria-label="Campus tree" @click="treeOpen = !treeOpen">
        <span :class="treeOpen ? 'lucide-chevron-down' : 'lucide-chevron-right'" class="size-4" aria-hidden="true" />
      </button>
      </div>
      <CampusNavTree v-if="hasTree(item) && treeOpen" @navigate="emit('navigate')" />
      </template>
    </template>

    <button type="button" class="mt-auto flex min-h-10 w-full items-center gap-3 rounded-[8px] border-t border-[var(--tt-line-soft)] px-2.5 pt-3 text-[13.5px] text-[var(--tt-muted)] hover:text-[var(--tt-fg)]"
      :class="{ 'justify-center !px-0': collapsed }" :aria-label="collapsed ? 'Expand menu' : 'Collapse menu'" @click="collapsed = !collapsed">
      <span :class="collapsed ? 'lucide-chevrons-right' : 'lucide-chevrons-left'" class="size-[18px]" aria-hidden="true" />
      <span v-if="!collapsed">Collapse menu</span>
    </button>
  </nav>
</template>

<script setup>
import { computed, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import CampusNavTree from '@/components/CampusNavTree.vue'
import { MASTER_GROUPS } from '@/config/masterData'
import { HOME_NAV, NAV } from '@/config/nav'
import { useCampusPlans } from '@/composables/useCampusPlans'
import { useCampusTreeOpen } from '@/composables/useCampusTreeOpen'
import { useMasterSummary } from '@/composables/useMasterSummary'
import { useOptionalPlan } from '@/composables/usePlan'
import { useSettingsDialog } from '@/composables/useSettingsDialog'
import { useNavCollapsed } from '@/composables/useNavCollapsed'
import { session } from '@/session'

const props = defineProps({ drawer: Boolean }) // the mobile drawer is never collapsed
const emit = defineEmits(['navigate'])
const stored = useNavCollapsed()
const collapsed = computed({ get: () => !props.drawer && stored.value, set: (v) => (stored.value = v) })
const plan = useOptionalPlan() // null on the plans list and Master Data
const route = useRoute()
const { summary } = useMasterSummary()
const masterKeys = new Set(MASTER_GROUPS.flatMap((g) => g.lists)) // no list in the address: the page opens Schools
const treeOpen = useCampusTreeOpen()
const hasTree = (item) => item.route === 'Campuses' && !collapsed.value
const { refresh } = useCampusPlans()
onMounted(refresh) // the menu opens with each layout: a new plan or campus shows up

// adminOnly items (Users & access) only for people who can manage access; the server checks again.
// hidden items keep their route (and page title) but are left out of the menu. A timetable-only person (Timetable
// Viewer) sees only `viewer` items; Settings only for those who may open it. Empty groups are dropped.
const shown = (i) => !i.hidden && (!i.adminOnly || session.can_manage_access) && (!i.settings || session.can_open_settings) && (!session.timetable_only || i.viewer)
const groups = computed(() => (plan ? NAV : HOME_NAV).map((g) => ({ ...g, items: (collapsed.value && g.single ? [g.single] : g.items).filter(shown) })).filter((g) => g.items.length))
const ov = computed(() => plan?.overview.data)

function to(item) {
  // Master Data opens on the campus being worked on: the plan's, or the one on screen
  if (item.route === 'MasterData') {
    const campus = ov.value?.plan?.campus || route.params.campus || route.query.campus
    return { name: item.route, params: item.list ? { list: item.list } : {}, query: campus ? { campus } : {} }
  }
  if (item.app) return { name: item.route }
  const params = { plan: plan.name }
  return { name: item.route, params }
}

const { openSettings } = useSettingsDialog()
function onItem(item) {
  if (item.action === 'settings') openSettings()
  emit('navigate')
}

function isCurrent(item) {
  if (item.action) return false
  if (item.list) return route.name === 'MasterData' && item.list === (masterKeys.has(route.params.list) ? route.params.list : 'schools')
  // a version's review grid belongs to Versions & review
  return route.name === item.route || (item.route === 'Versions' && route.name === 'Review') || (item.route === 'Campuses' && route.name === 'Campus')
}

function badge(item) {
  // records per list, for the campus open on the Master Data page
  if (item.list) return route.name === 'MasterData' && summary.data?.counts?.[item.list] != null ? { text: summary.data.counts[item.list] } : null
  const o = ov.value
  if (!o) return null
  const b = o.badges || {}
  switch (item.badge) {
    case 'sections':
      return o.counts?.['TT Section'] ? { text: o.counts['TT Section'] } : null
    case 'faculty':
      return b.faculty_no_availability ? { text: b.faculty_no_availability, tone: 'warn', title: `${b.faculty_no_availability} without availability` } : null
    case 'generate':
      if (o.running) return { text: 'Running' }
      if (o.readiness?.errors) return { text: o.readiness.errors, tone: 'bad', title: `${o.readiness.errors} readiness errors` }
      if (o.readiness?.warnings) return { text: o.readiness.warnings, tone: 'warn', title: `${o.readiness.warnings} readiness warnings` }
      return null
    case 'checks':
      return b.hard_issues ? { text: b.hard_issues, tone: 'bad', title: `${b.hard_issues} hard issues` } : null
    case 'changes':
      return b.changes_pending ? { text: b.changes_pending, tone: 'warn', title: `${b.changes_pending} changes waiting for verification` } : null
    case 'requests':
      return b.requests_open ? { text: b.requests_open, tone: 'warn', title: `${b.requests_open} open change requests` } : null
    case 'versions':
      return b.submitted ? { text: b.submitted, title: `${b.submitted} waiting for approval` } : null
    default:
      return null
  }
}

</script>
