<template>
  <div id="campus-tree" class="mb-1 ml-[21px] flex flex-col border-l border-[var(--tt-line)] pl-2" role="group" aria-label="Campuses and semester plans">
    <p v-if="!plans.data && !plans.error" class="px-2 py-1.5 text-[13px] text-[var(--tt-muted)]">Loading…</p>
    <p v-else-if="plans.error" class="px-2 py-1.5 text-[13px] text-[var(--tt-muted)]">
      Could not load. <button type="button" class="text-[var(--tt-accent)] underline" @click="refresh">Try again</button>
    </p>
    <template v-for="c in branches" v-else :key="c.name">
      <div class="flex items-center">
        <button type="button" class="grid size-7 shrink-0 place-items-center rounded-[6px] text-[var(--tt-muted)] hover:text-[var(--tt-fg)]"
          :aria-expanded="expanded.has(c.name)" :aria-label="`${c.label} semester plans`" @click="toggle(c.name)">
          <span :class="expanded.has(c.name) ? 'lucide-chevron-down' : 'lucide-chevron-right'" class="size-3.5" aria-hidden="true" />
        </button>
        <component :is="c.name ? 'router-link' : 'span'" v-bind="c.name ? { to: { name: 'Campus', params: { campus: c.name } } } : {}" :title="c.label"
          :aria-current="c.name && route.params.campus === c.name ? 'page' : undefined"
          class="flex min-h-9 min-w-0 flex-1 items-center gap-2 rounded-[7px] px-1.5 py-1.5 text-[13.5px] font-medium text-[var(--tt-fg)] no-underline aria-[current=page]:bg-[var(--tt-accent-soft)] aria-[current=page]:font-semibold aria-[current=page]:text-[var(--tt-accent)]"
          :class="{ 'hover:bg-[var(--tt-surface-2)]': c.name }" @click="c.name && emit('navigate')">
          <span class="min-w-0 flex-1 truncate">{{ c.label }}</span>
          <span class="rounded-full bg-[var(--tt-surface-2)] px-[7px] py-px text-[11.5px] tabular-nums text-[var(--tt-muted)]">{{ c.terms.length }}</span>
        </component>
      </div>
      <div v-if="expanded.has(c.name)" class="mb-1 ml-3.5 flex flex-col border-l border-[var(--tt-line-soft)] pl-2">
        <router-link v-for="t in visible(c)" :key="t.name" :to="{ name: planHome(), params: { plan: t.name } }" :title="t.plan_name"
          :aria-current="t.name === currentPlan ? 'true' : undefined"
          class="flex min-h-8 items-center gap-2 rounded-[7px] px-2 py-1 text-[13px] text-[var(--tt-fg)] no-underline hover:bg-[var(--tt-surface-2)] aria-[current=true]:bg-[var(--tt-accent-soft)] aria-[current=true]:font-semibold aria-[current=true]:text-[var(--tt-accent)]"
          @click="emit('navigate')">
          <span class="lucide-calendar-days size-3.5 shrink-0 opacity-80" aria-hidden="true" />
          <span class="min-w-0 flex-1 truncate">{{ t.plan_name }}</span>
        </router-link>
        <router-link v-if="c.name && c.terms.length > visible(c).length" :to="{ name: 'Campus', params: { campus: c.name } }"
          class="px-2 py-1 text-[12.5px] font-medium text-[var(--tt-accent)] no-underline hover:underline" @click="emit('navigate')">
          All {{ c.terms.length }} semester plans
        </router-link>
        <p v-if="!c.terms.length" class="px-2 py-1 text-[12.5px] text-[var(--tt-muted)]">No semester plans yet</p>
      </div>
    </template>
  </div>
</template>

<script setup>
import { computed, reactive, watch } from 'vue'
import { useRoute } from 'vue-router'
import { useCampusPlans } from '@/composables/useCampusPlans'
import { planHome } from '@/session'

// Campuses with their semester plans under the side menu's Campuses item (APU feedback): the arrow opens a campus's
// plans, its name opens the Campus page, a plan opens the plan.
const emit = defineEmits(['navigate'])
const PLANS_SHOWN = 5 // newest first; the rest are on the Campus page
const route = useRoute()
const { plans, campuses, orphans, refresh } = useCampusPlans()

const branches = computed(() => [
  ...campuses.value.map((c) => ({ ...c, label: c.name })),
  ...(orphans.value.length ? [{ name: '', label: 'No campus', terms: orphans.value }] : []),
])
const currentPlan = computed(() => route.params.plan || '')
// the campus being worked on: its page, its plan, or its Master Data
const currentCampus = computed(() => {
  if (!currentPlan.value) return route.params.campus || route.query.campus
  const p = (plans.data || []).find((x) => x.name === currentPlan.value)
  return p ? p.campus || '' : undefined
})

// the newest plans, plus the open one when it is older
function visible(c) {
  if (!c.name) return c.terms // no Campus page to list the rest
  const top = c.terms.slice(0, PLANS_SHOWN)
  const current = c.terms.find((t) => t.name === currentPlan.value)
  return !current || top.includes(current) ? top : [...top, current]
}

const expanded = reactive(new Set())
const toggle = (name) => (expanded.has(name) ? expanded.delete(name) : expanded.add(name))
watch(currentCampus, (name) => name !== undefined && expanded.add(name), { immediate: true })
// a single campus needs no extra click
watch(branches, (b, old) => b.length === 1 && !old?.length && expanded.add(b[0].name), { immediate: true })
</script>
