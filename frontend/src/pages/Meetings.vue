<template>
  <PageHead title="Meeting Slots">
    <Button v-if="canEdit" variant="solid" icon-left="lucide-plus" label="New meeting slot" @click="edit(null)" />
  </PageHead>
  <div class="tt-page space-y-4">
    <PageIntro title="Meeting Slots" />
    <PendingNote :count="pendingCount" />
    <DataTable :pending="pending" table-key="meetings" :columns="columns" :rows="rows" :loading="list.list.loading" :search-keys="['program_id', 'term_id']" :filters="[pendingFilter]" @row-click="edit">
      <template #cell-meeting_slots="{ value }">
        <div class="flex flex-wrap gap-1">
          <span v-for="s in parseInts(value)" :key="s" class="rounded bg-surface-gray-2 px-1.5 py-0.5 text-xs">{{ slotName(s, slots, week.slots_per_day, week.days) }}</span>
        </div>
      </template>
    </DataTable>
  </div>
  <RecordDialog v-model:open="open" doctype="TT Meeting" label="meeting slot" :plan="plan.name" :record="current" :fields="fields" :slots="slots"
    :defaults="{ term_id: 'FULL', attendee_type: 'BOTH' }" :readonly="!canEditRow(current)" @saved="saved" @deleted="saved" />
</template>

<script setup>
import { computed, ref } from 'vue'
import { Button } from 'frappe-ui'
import DataTable from '@/components/DataTable.vue'
import PageHead from '@/components/PageHead.vue'
import PageIntro from '@/components/PageIntro.vue'
import PendingNote from '@/components/PendingNote.vue'
import { usePending } from '@/composables/usePending'
import RecordDialog from '@/components/RecordDialog.vue'
import { useEditing } from '@/composables/useEditing'
import { usePlan } from '@/composables/usePlan'
import { useRecords } from '@/composables/useRecords'
import { useWeek } from '@/composables/useWeek'
import { parseInts, slotName } from '@/utils/timetable'

const plan = usePlan()
const { pending, filter: pendingFilter, reload: reloadPending } = usePending('TT Meeting')
const pendingCount = computed(() => pending.value.size)
const { canEdit, canEditRow, slots } = useEditing('TT Meeting')
const week = useWeek()
// attendee_type values as in the Meeting Slots sheet (APU workflow doc)
const ATTENDEE = [['STUDENT_ONLY', 'Students only'], ['FACULTY_ONLY', 'Faculty only'], ['BOTH', 'Students and faculty']]
const list = useRecords('TT Meeting', ['program_id', 'term_id', 'attendee_type', 'meeting_slots'], 'program_id asc')
const rows = computed(() => list.data || [])
const opt = computed(() => plan.options.data || {})
// The workbook's Meeting Slots sheet, in the same order; headings in capitals, no Description in the table or form (APU feedback).
// program_id is shown as MEETING_ID: it is what a section's meeting_id on the Course Plan matches.
const columns = [
  { key: 'program_id', label: 'MEETING_ID', width: 8, sticky: true, class: 'font-medium text-ink-gray-9' },
  { key: 'term_id', label: 'TERM_ID', width: 12 },
  { key: 'meeting_slots', label: 'MEETING_SLOTS', width: 16, sortable: false },
  { key: 'attendee_type', label: 'ATTENDEE_TYPE', width: 9 },
]
const fields = computed(() => [
  { fieldname: 'program_id', label: 'MEETING_ID', type: 'select', reqd: true, options: [{ label: 'GLOBAL (all programmes)', value: 'GLOBAL' }, ...(opt.value.programmes || []).map((p) => ({ label: `${p.program_name} (${p.program_id})`, value: p.program_id }))] },
  { fieldname: 'term_id', label: 'TERM_ID', type: 'select', options: [{ label: 'FULL (whole semester)', value: 'FULL' }, ...(opt.value.terms || []).map((t) => ({ label: t.term_id, value: t.term_id }))] },
  { fieldname: 'attendee_type', label: 'ATTENDEE_TYPE', type: 'select', reqd: true, options: ATTENDEE.map(([value, help]) => ({ label: value, value, description: help })) },
  { fieldname: 'meeting_slots', label: 'MEETING_SLOTS', type: 'slots', reqd: true },
])
const open = ref(false)
const current = ref(null)
function edit(row) {
  current.value = row
  open.value = true
}
function saved() {
  reloadPending()
  list.reload()
  plan.reload()
}
</script>
