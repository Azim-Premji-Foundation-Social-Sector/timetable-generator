<template>
  <PageHead title="Programmes">
    <Button v-if="canEdit" variant="solid" icon-left="lucide-plus" label="Add programme" @click="edit(null)" />
  </PageHead>
  <div class="tt-page space-y-4">
    <PageIntro title="Programmes" icon="lucide-graduation-cap" description="The programmes this semester plan schedules and the school each belongs to." />
    <ErrorMessage v-if="list.list.error" :message="errorMessage(list.list.error)" />
    <DataTable table-key="programmes" :columns="columns" :rows="list.data || []" :loading="list.list.loading"
      :search-keys="['program_id', 'program_name', 'school']" @row-click="edit" />
  </div>
  <RecordDialog v-model:open="open" doctype="TT Programme" label="programme" :plan="plan.name" :record="current" size="lg" :wide="false" :readonly="!canEdit"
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
const list = useRecords('TT Programme', ['program_id', 'program_name', 'school'], 'program_id asc')
const columns = [
  { key: 'program_id', label: 'ID', width: 10, sticky: true, class: 'font-medium text-ink-gray-9' },
  { key: 'program_name', label: 'Name', width: 22 },
  { key: 'school', label: 'School', width: 10 },
]
const fields = [
  { fieldname: 'program_id', label: 'Programme ID', reqd: true, setOnly: true },
  { fieldname: 'program_name', label: 'Name' },
  { fieldname: 'school', label: 'School' },
]

const open = ref(false)
const current = ref(null)
function edit(row) {
  current.value = row
  open.value = true
}
function saved() {
  list.reload()
  plan.reload() // programme options on other pages (Course Plan, Meeting Slots) come from the plan
}
</script>
