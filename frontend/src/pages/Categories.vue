<template>
  <PageHead title="Categories">
    <Button v-if="canEdit" variant="solid" icon-left="lucide-plus" label="New category" @click="edit(null)" />
  </PageHead>
  <div class="tt-page space-y-4">
    <PageIntro title="Categories" icon="lucide-tags" />
    <PendingNote :count="pendingCount" />
    <div class="grid gap-2 sm:grid-cols-3">
      <div v-for="c in CHOICE_TYPES" :key="c.value" class="rounded-xl border border-outline-gray-2 bg-surface-base p-3 text-sm">
        <div class="flex items-center gap-2">
          <span class="font-medium text-ink-gray-8">{{ c.label }}</span>
          <span class="ml-auto tabular-nums text-ink-gray-5">{{ rows.filter((r) => r.choice_type === c.value).length }}</span>
        </div>
        <p class="mt-0.5 text-xs text-ink-gray-5">{{ c.help }}</p>
      </div>
    </div>
    <DataTable :pending="pending" table-key="categories" :columns="columns" :rows="rows" :loading="list.list.loading" :search-keys="['category_id', 'category_name']"
      :filters="[pendingFilter, { key: 'choice_type', label: 'Scheduling_Type', options: CHOICE_TYPES.map((c) => ({ label: c.label, value: c.value })) }]" @row-click="edit">
      <template #cell-category_id="{ value }"><CategoryChip :id="value" /></template>
      <template #cell-choice_type="{ value }"><span v-if="value">{{ choiceLabel(value) }}</span><span v-else class="tt-pill warn" title="Set it before generating">Not set</span></template>
    </DataTable>
  </div>
  <RecordDialog v-model:open="open" doctype="TT Category" label="category" :plan="plan.name" :record="current" :fields="fields" :slots="slots"
    :defaults="{ choice_type: 'NONE' }" :readonly="!canEditRow(current)" @saved="saved" @deleted="saved" />
</template>

<script setup>
import { computed, ref } from 'vue'
import { Button } from 'frappe-ui'
import CategoryChip from '@/components/CategoryChip.vue'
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
import { CHOICE_TYPES, choiceLabel } from '@/utils/timetable'

const plan = usePlan()
const { pending, filter: pendingFilter, reload: reloadPending } = usePending('TT Category')
const pendingCount = computed(() => pending.value.size)
const { canEdit, canEditRow, slots } = useEditing('TT Category')
const week = useWeek()
// allowed_slots is edited in the dialog, so it is still read; it is not a column.
const list = useRecords('TT Category', ['category_id', 'category_name', 'choice_type', 'choice_count', 'cross_school', 'allowed_slots'], 'category_id asc')
const rows = computed(() => list.data || [])
// Only the workbook's Categories sheet: Name, ID, Scheduling_Type, Scheduling_Count.
// No allowed slots / allowed days / preferred slots / sections columns (APU feedback).
const columns = [
  { key: 'category_name', label: 'Name', width: 18, sticky: true, class: 'font-medium text-ink-gray-9' },
  { key: 'category_id', label: 'ID', width: 16, essential: true },
  { key: 'choice_type', label: 'Scheduling_Type', width: 13, essential: true },
  { key: 'choice_count', label: 'Scheduling_Count', width: 13, align: 'right', essential: true, format: (r) => r.choice_count || '' },
]
const fields = computed(() => [
  { fieldname: 'category_id', label: 'Category ID', reqd: true, setOnly: true },
  { fieldname: 'category_name', label: 'Name', setOnly: true, description: 'Change which category a course uses on the Course Plan.' },
  { fieldname: 'choice_type', label: 'Scheduling_Type', type: 'select', reqd: true, options: CHOICE_TYPES.map((c) => ({ label: c.label, value: c.value, description: c.help })) },
  { fieldname: 'choice_count', label: 'Scheduling_Count', type: 'int', description: 'How many courses of this category a student takes. Needed before generating for Constrained, Grouped and Virtual types.' },
  { fieldname: 'cross_school', label: 'Cross-school category', type: 'check', description: 'Courses of several schools use it (e.g. CRX); exempt from one school per category.' },
  { fieldname: 'allowed_slots', label: 'Allowed start slots (empty = regular weekday slots)', type: 'slots', emptyText: week.value.regularText },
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
