<template>
  <PageHead title="Terms">
    <Button v-if="canEdit" variant="solid" icon-left="lucide-plus" label="Add term" @click="edit(null)" />
  </PageHead>
  <div class="tt-page space-y-4">
    <PageIntro title="Terms" icon="lucide-calendar-range"
      description="Parts of the semester with their own dates (e.g. MA Development has two). Courses in terms whose dates don’t overlap may share rooms, slots and faculty." />
    <ErrorMessage v-if="list.list.error" :message="errorMessage(list.list.error)" />
    <DataTable table-key="terms" :columns="columns" :rows="list.data || []" :loading="list.list.loading" :search-keys="['term_id']" @row-click="edit" />
  </div>
  <RecordDialog v-model:open="open" doctype="TT Term" label="term" :plan="plan.name" :record="current" size="lg" :wide="false" :readonly="!canEdit"
    :fields="fields" @saved="saved" @deleted="saved" />
</template>

<script setup>
import { ref } from 'vue'
import { Button, ErrorMessage } from 'frappe-ui'
import DataTable from '@/components/DataTable.vue'
import PageHead from '@/components/PageHead.vue'
import PageIntro from '@/components/PageIntro.vue'
import RecordDialog from '@/components/RecordDialog.vue'
import { useEditing } from '@/composables/useEditing'
import { usePlan } from '@/composables/usePlan'
import { useRecords } from '@/composables/useRecords'
import { errorMessage } from '@/utils/api'

const plan = usePlan()
const { canEdit } = useEditing() // programme office, while the plan is open (as on Semester plan setup before)
const list = useRecords('TT Term', ['term_id', 'start_date', 'end_date'], 'start_date asc')
const columns = [
  { key: 'term_id', label: 'Term ID', width: 14, sticky: true, class: 'font-medium text-ink-gray-9' },
  { key: 'start_date', label: 'Start date', width: 10 },
  { key: 'end_date', label: 'End date', width: 10 },
]
const fields = [
  { fieldname: 'term_id', label: 'Term ID', reqd: true, setOnly: true },
  { fieldname: 'start_date', label: 'Start date', type: 'date', reqd: true },
  { fieldname: 'end_date', label: 'End date', type: 'date', reqd: true },
]

const open = ref(false)
const current = ref(null)
function edit(row) {
  current.value = row
  open.value = true
}
function saved() {
  list.reload()
  plan.reload() // the Setup step and menu counts depend on terms
}
</script>
