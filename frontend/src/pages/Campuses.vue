<template>
  <PageHead title="Campuses" />
  <div class="tt-view">
    <div class="tt-ph">
      <div>
        <h1>Campuses</h1>
        <p>Click a semester plan to open it, or a campus to see all its semester plans. Each campus has its own Master Data and a semester plan for every timetable cycle.</p>
      </div>
      <div class="tt-actions items-center">
        <TextInput v-if="campuses.length > 6" v-model="q" type="search" placeholder="Search campuses" class="w-56" aria-label="Search campuses" />
        <button v-if="masters.data?.can_add_campus" type="button" class="tt-btn primary" @click="newCampus">
          <span class="lucide-map-pin-plus size-[18px]" aria-hidden="true" /> New campus
        </button>
      </div>
    </div>

    <div v-if="plans.error || masters.error" class="tt-card"><ErrorMessage :message="errorMessage(plans.error || masters.error)" /></div>
    <div v-else-if="!plans.data || !masters.data" class="tt-card-grid">
      <div v-for="n in 3" :key="n" class="h-40 animate-pulse rounded-[10px] bg-surface-gray-2" />
    </div>
    <section v-else-if="!campuses.length" class="tt-card">
      <EmptyState icon="lucide-map-pin" title="Start with a campus"
        description="Create the campus first, fill its Master Data (schools, programmes, rooms, faculty, slots), then create a semester plan for the cycle.">
        <button v-if="masters.data.can_add_campus" type="button" class="tt-btn primary" @click="newCampus"><span class="lucide-map-pin-plus size-[18px]" aria-hidden="true" /> New campus</button>
      </EmptyState>
    </section>
    <template v-else>
      <div class="tt-card-grid">
        <!-- one click to a plan: each campus card lists its newest semester plans, which open on Course Plan;
             the campus name (and "All N") opens the Campus page. Not one big link, so the plan links can sit inside. -->
        <div v-for="c in shown" :key="c.name" class="tt-card tt-plan">
          <router-link :to="{ name: 'Campus', params: { campus: c.name } }" class="flex items-start gap-3" :title="`${c.name} campus: all its semester plans`">
            <span class="grid size-11 shrink-0 place-items-center rounded-[10px] bg-[var(--tt-accent-soft)] text-[var(--tt-accent)]">
              <span class="lucide-map-pin size-5" aria-hidden="true" />
            </span>
            <div class="min-w-0 flex-1">
              <h2 class="tt-heading truncate text-[18px] font-semibold">{{ c.name }}</h2>
              <p class="text-[13.5px] text-[var(--tt-muted)]">{{ c.terms.length }} {{ c.terms.length === 1 ? 'semester plan' : 'semester plans' }}</p>
            </div>
            <span class="lucide-arrow-right size-[18px] text-[var(--tt-accent)]" aria-hidden="true" />
          </router-link>
          <div v-if="c.terms.length" class="mt-auto flex flex-col gap-1.5">
            <router-link v-for="t in c.terms.slice(0, PLANS_ON_CARD)" :key="t.name" :to="{ name: 'Sections', params: { plan: t.name } }"
              class="flex items-center gap-2 rounded-[8px] border border-[var(--tt-line-soft)] bg-[var(--tt-surface-2)] px-3 py-2 hover:border-[var(--tt-accent)]"
              :title="`Open ${t.plan_name}`">
              <span class="lucide-calendar-days size-4 shrink-0 text-[var(--tt-accent)]" aria-hidden="true" />
              <b class="min-w-0 flex-1 truncate text-[14px]">{{ t.plan_name }}</b>
              <span class="tt-pill" :class="t.running ? 'acc' : STATUS_PILL[t.status]">{{ t.running ? 'Generating' : t.status }}</span>
            </router-link>
            <router-link v-if="c.terms.length > PLANS_ON_CARD" :to="{ name: 'Campus', params: { campus: c.name } }" class="self-start text-[12.5px] font-medium text-[var(--tt-accent)]">
              All {{ c.terms.length }} semester plans
            </router-link>
          </div>
          <p v-else class="mt-auto text-[13px] text-[var(--tt-muted)]">No semester plans yet. Open the campus to create the first one.</p>
        </div>
      </div>

      <section v-if="orphans.length" class="flex flex-col gap-3">
        <div class="flex items-center gap-2 border-b border-[var(--tt-line)] pb-2">
          <h2 class="tt-heading text-[17px] font-semibold">Semester plans without a campus</h2>
          <span class="text-[13px] text-[var(--tt-muted)]">Set the campus in each semester plan's Semester plan setup.</span>
        </div>
        <div class="tt-card-grid"><TermCard v-for="t in orphans" :key="t.name" :term="t" /></div>
      </section>
    </template>
  </div>
</template>

<script setup>
import { computed, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ErrorMessage, TextInput, call, createResource, dialog, toast } from 'frappe-ui'
import EmptyState from '@/components/EmptyState.vue'
import PageHead from '@/components/PageHead.vue'
import TermCard from '@/components/terms/TermCard.vue'
import { errorMessage } from '@/utils/api'

const STATUS_PILL = { Setup: '', Ready: 'acc', Generated: 'warn', Finalised: 'ok' }
const PLANS_ON_CARD = 3 // newest first; the rest are on the Campus page
const router = useRouter()
const plans = createResource({ url: 'timetable_app.api.session.list_plans', auto: true, onError: () => {} })
const masters = createResource({ url: 'timetable_app.api.master_data.get_summary', method: 'GET', auto: true, onError: () => {} })
const q = ref('')
const campuses = computed(() => {
  const names = [...new Set([...(masters.data?.campuses || []), ...(plans.data || []).map((p) => p.campus).filter(Boolean)])].sort()
  return names.map((name) => {
    const terms = (plans.data || []).filter((p) => p.campus === name).sort((a, b) => String(b.start_date || '').localeCompare(String(a.start_date || '')))
    return { name, terms }
  })
})
const shown = computed(() => campuses.value.filter((c) => !q.value || c.name.toLowerCase().includes(q.value.toLowerCase())))
const orphans = computed(() => (plans.data || []).filter((p) => !p.campus))

function newCampus() {
  dialog.prompt({
    title: 'New campus',
    message: 'A campus has its own Master Data (schools, programmes, cohorts, rooms, faculty, slots) and its own semester plans.',
    fields: [{ name: 'name', label: 'Campus name', placeholder: 'e.g. Bhopal', required: true }],
    confirmLabel: 'Create campus',
    onConfirm: async ({ values }) => {
      const doc = await call('frappe.client.insert', { doc: { doctype: 'TT Campus', campus_name: values.name.trim() } })
      toast.success(`${doc.name} created`)
      router.push({ name: 'Campus', params: { campus: doc.name } })
    },
  })
}
</script>
