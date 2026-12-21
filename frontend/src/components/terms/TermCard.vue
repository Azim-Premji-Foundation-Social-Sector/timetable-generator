<template>
  <router-link :to="{ name: planHome(), params: { plan: term.name } }" class="tt-card tt-plan">
    <div class="flex items-start gap-3">
      <span class="grid size-10 shrink-0 place-items-center rounded-[8px] bg-[var(--tt-accent-soft)] text-[var(--tt-accent)]">
        <span class="lucide-calendar-days size-5" aria-hidden="true" />
      </span>
      <div class="min-w-0 flex-1">
        <h3 class="truncate text-[16px] font-semibold" :title="term.plan_name">{{ term.plan_name }}</h3>
        <p class="truncate text-[13.5px] text-[var(--tt-muted)]">{{ term.academic_year || 'Cycle not set' }}</p>
      </div>
      <span class="tt-pill" :class="term.running ? 'acc' : STATUS_PILL[term.status]">{{ term.running ? 'Generating' : term.status }}</span>
    </div>
    <dl class="grid grid-cols-3 gap-2">
      <div v-for="t in [['Sections', term.sections], ['Faculty', term.faculty], ['Versions', term.versions]]" :key="t[0]" class="rounded-[8px] border border-[var(--tt-line-soft)] bg-[var(--tt-surface-2)] px-3 py-2">
        <dt class="text-[12px] text-[var(--tt-muted)]">{{ t[0] }}</dt>
        <dd class="text-[20px] font-semibold tabular-nums">{{ t[1] }}</dd>
      </div>
    </dl>
    <!-- the term's published timetable (APU workflow); no progress bar or inputs download on the card -->
    <div v-if="term.active_version" class="flex flex-wrap gap-2 text-[12.5px]">
      <button type="button" class="tt-btn sm" @click.stop.prevent="download('timetable_app.api.reports.download', { version: term.active_version, report: 'full' })">
        <span class="lucide-calendar-range size-3.5" aria-hidden="true" /> Timetable (Excel)
      </button>
    </div>
    <div class="mt-auto flex items-center text-[12.5px] text-[var(--tt-muted)]">
      <span>{{ term.start_date ? `${fmtDate(term.start_date)} to ${fmtDate(term.end_date)}` : 'Dates not set' }}</span>
      <span class="ml-auto inline-flex items-center gap-1 font-medium text-[var(--tt-accent)]">Open <span class="lucide-arrow-right size-3.5" aria-hidden="true" /></span>
    </div>
  </router-link>
</template>

<script setup>
import { download } from '@/utils/api'
import { planHome } from '@/session'

defineProps({ term: { type: Object, required: true } })
const STATUS_PILL = { Setup: '', Ready: 'acc', Generated: 'warn', Finalised: 'ok' }
const fmtDate = (d) => (d ? new Date(`${d}T00:00`).toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' }) : '…')
</script>
