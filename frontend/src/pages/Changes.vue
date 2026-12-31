<template>
  <PageHead title="Changes to verify">
    <template v-if="session.is_manager && p">
      <button v-if="p.frozen" type="button" class="tt-btn" @click="unfreeze"><span class="lucide-sun size-4" aria-hidden="true" /> Unfreeze</button>
      <button v-else type="button" class="tt-btn primary" :disabled="!!data?.pending" :title="data?.pending ? 'Settle the pending changes first' : ''" @click="freeze">
        <span class="lucide-snowflake size-4" aria-hidden="true" /> Freeze cycle
      </button>
    </template>
  </PageHead>
  <div class="tt-page space-y-4">
    <PageIntro title="Changes to verify" />

    <ErrorMessage v-if="res.error" :message="errorMessage(res.error)" />
    <template v-else-if="data">
      <div class="flex flex-wrap items-center gap-3">
        <div class="tt-seg" role="group" aria-label="Status">
          <button v-for="s in STATUSES" :key="s" type="button" :aria-pressed="status === s" @click="status = s">
            {{ s }}<template v-if="s === 'Pending'"> ({{ data.pending }})</template>
          </button>
        </div>
        <Checkbox v-if="status === 'Pending'" v-model="onlyMine" :label="`Waiting for me (${data.waiting_for_me})`" />
        <label v-if="session.is_manager" class="ml-auto flex cursor-pointer items-center gap-2 text-[13.5px]">
          <Switch :model-value="!!p.require_verification" :disabled="!!p.frozen" @update:model-value="setVerification" />
          Changes need verification
        </label>
      </div>

      <p v-if="p.frozen" class="tt-issue soft"><span class="lucide-snowflake mt-0.5 size-4 shrink-0" aria-hidden="true" />
        <span>Frozen<template v-if="p.frozen_by_name"> by {{ p.frozen_by_name }}, {{ formatDateTime(p.frozen_on) }}</template>. The cycle's data can't be changed until it is unfrozen.</span></p>
      <p v-else-if="!p.require_verification" class="tt-notice"><span class="ic lucide-info size-4 shrink-0" aria-hidden="true" />
        <span>Verification of edits is off: only uploaded Course_Plan rows are listed here, for the other office of their school to verify. The programme office turns verification of edits on after the initial bulk upload.</span></p>

      <p v-if="capped" class="tt-notice"><span class="ic lucide-info size-4 shrink-0" aria-hidden="true" />
        <span>Showing the {{ data.changes.length }} most recent of {{ data.pending }} pending changes. Settle these and the rest appear.</span></p>

      <!-- One row per change (APU feedback: the old card per change did not scale to 300+ rows).
           The row opens the full before/after of that change; Verify and Reject also work from the row. -->
      <DataTable ref="table" table-key="changes" :columns="columns" :rows="shown" :loading="res.loading"
        :search-keys="['title', 'type_label', 'action', 'school_text', 'fields_text', 'maker_text', 'comment']"
        search-placeholder="Search record, field, person" :filters="filters" @row-click="openDetail">
        <template #toolbar>
          <template v-if="status === 'Pending' && verifiable.length">
            <Button icon-left="lucide-check-check" label="Select all I can verify" :disabled="busy" @click="selectAllShown" />
            <Button v-if="selected.size" icon-left="lucide-x" :label="`Clear (${selected.size})`" :disabled="busy" @click="selected = new Set()" />
            <Button variant="solid" icon-left="lucide-check" :label="`Verify selected (${selected.size})`" :disabled="busy || !selected.size" @click="verify([...selected])" />
          </template>
        </template>
        <!-- the checkbox lives in the first (pinned) column, so selecting stays reachable while scrolling sideways -->
        <template #cell-title="{ row }">
          <div class="flex min-w-0 items-center gap-2">
            <input v-if="row.status === 'Pending' && row.can_check" type="checkbox" class="shrink-0 rounded border-outline-gray-3" :checked="selected.has(row.name)"
              :aria-label="`Select ${row.title}`" @click.stop @change="toggleSelected(row.name)" />
            <span class="truncate" :title="row.title">{{ row.title }}</span>
          </div>
        </template>
        <!-- the raw timestamp is the cell's value, so sorting and filtering stay chronological -->
        <template #cell-changed_on="{ value }"><span class="truncate" :title="formatDateTime(value)">{{ formatDateTime(value) }}</span></template>
        <template #cell-action="{ value }">
          <span class="tt-pill" :class="{ acc: value === 'Added', warn: value === 'Changed', bad: value === 'Deleted' }">{{ value }}</span>
        </template>
        <template #cell-actions="{ row }">
          <div v-if="row.status === 'Pending'" class="flex items-center justify-end gap-1.5" @click.stop>
            <template v-if="row.can_check">
              <Button size="sm" label="Reject" :disabled="busy" @click="reject(row)" />
              <Button size="sm" variant="solid" label="Verify" :disabled="busy" @click="verify([row.name])" />
            </template>
            <span v-else class="truncate text-xs text-ink-gray-5" :title="waitsFor(row)">{{ waitsFor(row) }}</span>
          </div>
        </template>
        <template #empty>
          <div class="sticky left-0 flex flex-col items-center gap-2 text-sm text-ink-gray-5" style="width: min(100%, 70vw)">
            <span class="lucide-circle-check-big size-6 text-[var(--tt-accent)]" aria-hidden="true" />
            {{ status === 'Pending' ? (onlyMine ? 'Nothing is waiting for you.' : 'No changes are waiting for verification.') : `No ${status.toLowerCase()} changes yet.` }}
          </div>
        </template>
      </DataTable>
    </template>
    <div v-else class="h-40 animate-pulse rounded-[10px] bg-surface-gray-2" />
  </div>

  <SidePanel v-model:open="detailOpen" :title="detail?.title || ''" :subtitle="detail ? `${detail.type_label} · ${detail.action}` : ''">
    <div v-if="detail" class="space-y-4">
      <div class="flex flex-wrap items-center gap-2">
        <span class="tt-pill" :class="{ acc: detail.action === 'Added', warn: detail.action === 'Changed', bad: detail.action === 'Deleted' }">{{ detail.action }}</span>
        <span class="tt-pill">{{ detail.type_label }}</span>
        <span v-for="s in detail.schools" :key="s" class="tt-pill acc">{{ s }}</span>
      </div>
      <p class="text-[13px] text-[var(--tt-muted)]">
        {{ detail.maker_text }} ({{ detail.maker_group }}) · {{ formatDateTime(detail.changed_on) }}
        <template v-if="detail.status !== 'Pending'"> · {{ detail.status }} by {{ detail.checker_name }}, {{ formatDateTime(detail.checked_on) }}</template>
      </p>
      <p v-if="detail.comment" class="tt-issue" :class="detail.status === 'Rejected' ? 'hard' : 'ok'">
        <span class="lucide-message-square mt-0.5 size-4 shrink-0" aria-hidden="true" />{{ detail.comment }}
      </p>
      <div v-if="detail.diff.length" class="tt-tbl-wrap">
        <table class="tt-tbl">
          <thead><tr><th class="w-[28%]">Field</th><th v-if="detail.action !== 'Added'">Before</th><th v-if="detail.action !== 'Deleted'">After</th></tr></thead>
          <tbody>
            <tr v-for="d in detail.diff" :key="d.field">
              <td class="text-[var(--tt-muted)]">{{ d.label }}</td>
              <td v-if="detail.action !== 'Added'" class="break-words" :class="{ 'line-through decoration-[var(--tt-bad)]': detail.action === 'Changed' }">{{ show(d.before) }}</td>
              <td v-if="detail.action !== 'Deleted'" class="break-words font-medium">{{ show(d.after) }}</td>
            </tr>
          </tbody>
        </table>
      </div>
      <p v-else class="text-sm text-ink-gray-5">Nothing was changed on this record.</p>
    </div>
    <template v-if="detail?.status === 'Pending'" #footer>
      <span v-if="!detail.can_check" class="text-[13px] text-[var(--tt-muted)]">{{ waitsFor(detail) }}</span>
      <div v-else class="ml-auto flex gap-2">
        <Button label="Reject" :disabled="busy" @click="reject(detail, true)" />
        <Button variant="solid" icon-left="lucide-check" label="Verified" :disabled="busy" @click="verifyFromPanel" />
      </div>
    </template>
  </SidePanel>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { Button, Checkbox, ErrorMessage, Switch, createResource, dialog, toast } from 'frappe-ui'
import DataTable from '@/components/DataTable.vue'
import PageHead from '@/components/PageHead.vue'
import PageIntro from '@/components/PageIntro.vue'
import SidePanel from '@/components/SidePanel.vue'
import { usePlan } from '@/composables/usePlan'
import { session } from '@/session'
import { api, errorMessage } from '@/utils/api'
import { formatDateTime } from '@/utils/time'

const STATUSES = ['Pending', 'Verified', 'Rejected']
const LABEL = { 'TT Section': 'Course', 'TT Category': 'Category', 'TT Faculty': 'Faculty', 'TT Meeting': 'Meeting' }
const plan = usePlan()
const status = ref('Pending')
const onlyMine = ref(false)
const busy = ref(false)
const res = createResource({ url: 'timetable_app.api.changes.get_changes', method: 'GET', onError: () => {} })
const load = () => res.submit({ plan: plan.name, status: status.value }).catch(() => {})
watch(status, load, { immediate: true })
const data = computed(() => res.data)
const p = computed(() => data.value?.plan)
// flat rows for the table: everything a column shows, searches or sorts on is a plain field
const shown = computed(() => (data.value?.changes || [])
  .filter((c) => !onlyMine.value || c.can_check)
  .map((c) => ({
    ...c,
    type_label: LABEL[c.ref_doctype] || c.ref_doctype,
    school_text: c.schools.join(', '),
    fields_text: c.diff.map((d) => d.label).join(', '),
    maker_text: c.mine ? 'You' : c.maker_name,
    checked_text: c.checked_on ? `${c.checker_name} · ${formatDateTime(c.checked_on)}` : '',
  })))
const verifiable = computed(() => shown.value.filter((c) => c.can_check))
// the server sends at most 300 changes at a time: say so instead of quietly dropping the rest
const capped = computed(() => status.value === 'Pending' && data.value && data.value.pending > data.value.changes.length)
const show = (v) => (v === null || v === undefined || v === '' ? '—' : v)
const waitsFor = (c) => `${c.mine ? 'Your change: ' : ''}waits for a ${c.maker_group === 'PO' ? 'PC' : 'PO'} of ${c.schools.join(', ') || 'the school'}`

const columns = computed(() => [
  { key: 'title', label: 'Record', width: 18, sticky: true, class: 'font-medium text-ink-gray-9' },
  { key: 'type_label', label: 'Type', width: 7 },
  { key: 'action', label: 'Action', width: 7.5 },
  { key: 'fields_text', label: 'What changed', width: 20 },
  { key: 'school_text', label: 'School', width: 7 },
  { key: 'maker_text', label: 'Changed by', width: 11 },
  { key: 'changed_on', label: 'When', width: 11 },
  ...(status.value === 'Pending' ? [] : [{ key: 'checked_text', label: `${status.value} by`, width: 14 }]),
  ...(status.value === 'Pending' ? [{ key: 'actions', label: 'Actions', width: 11, locked: true, sortable: false, filterable: false }] : []),
])
const filters = computed(() => [
  { key: 'type_label', label: 'Type', options: [...new Set(shown.value.map((c) => c.type_label))].sort() },
  { key: 'action', label: 'Action', options: [...new Set(shown.value.map((c) => c.action))].sort() },
  { key: 'school_text', label: 'School', options: [...new Set(shown.value.flatMap((c) => c.schools))].sort(),
    match: (r, v) => r.schools.includes(v) },
])

function refresh() {
  load()
  plan.reload()
}
// several changes can be picked and verified at once (APU workflow)
const table = ref(null)
const selected = ref(new Set())
const rowsShown = () => table.value?.filteredRows() || shown.value
function toggleSelected(name) {
  const next = new Set(selected.value)
  next.has(name) ? next.delete(name) : next.add(name)
  selected.value = next
}
// "all I can verify" means the rows the table shows now, so a search or filter narrows it
function selectAllShown() {
  selected.value = new Set(rowsShown().filter((c) => c.can_check && c.status === 'Pending').map((c) => c.name))
}
watch([status, onlyMine], () => (selected.value = new Set()))

const detailOpen = ref(false)
const detail = ref(null)
function openDetail(row) {
  detail.value = row
  detailOpen.value = true
}
async function verify(names) {
  busy.value = true
  try {
    const n = await api('timetable_app.api.changes.verify', { changes: names })
    toast.success(n === 1 ? 'Change verified' : `${n} changes verified`)
    selected.value = new Set()
    refresh()
  } finally {
    busy.value = false
  }
}
function verifyFromPanel() {
  const c = detail.value
  detailOpen.value = false
  verify([c.name])
}
function reject(c, fromPanel = false) {
  dialog.prompt({
    title: `Reject the change to ${c.title}?`,
    message: c.action === 'Added' ? 'The added record is removed.' : c.action === 'Deleted' ? 'The deleted record is put back.' : 'The record goes back to its values before this change.',
    fields: [{ name: 'comment', label: 'Why', type: 'textarea', required: true, placeholder: 'So the person who made it knows what to fix' }],
    confirmLabel: 'Reject change',
    onConfirm: async ({ values }) => {
      await api('timetable_app.api.changes.reject', { change: c.name, comment: values.comment }, { silent: true })
      toast.success('Change rejected and undone')
      if (fromPanel) detailOpen.value = false
      refresh()
    },
  })
}
async function setVerification(on) {
  try {
    await api('timetable_app.api.changes.set_verification', { plan: plan.name, enabled: on ? 1 : 0 })
    toast.success(on ? 'Changes now need verification' : 'Verification turned off')
    refresh()
  } catch {
    // api() showed the error
  }
}
function freeze() {
  dialog.confirm({
    title: 'Freeze this cycle?',
    message: 'Courses, categories, faculty, rooms, meeting slots and terms can no longer be changed or uploaded until the cycle is unfrozen. Generating and approving timetables still works.',
    confirmLabel: 'Freeze',
    onConfirm: async () => {
      await api('timetable_app.api.changes.freeze', { plan: plan.name }, { silent: true })
      toast.success('Cycle frozen')
      refresh()
    },
  })
}
async function unfreeze() {
  try {
    await api('timetable_app.api.changes.unfreeze', { plan: plan.name })
    toast.success('Cycle unfrozen')
    refresh()
  } catch {
    // api() showed the error
  }
}
</script>
