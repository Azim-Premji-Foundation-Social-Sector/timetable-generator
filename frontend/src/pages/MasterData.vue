<template>
  <PageHead title="Master Data" />
  <div class="tt-view">
    <div class="tt-ph">
      <div>
        <h1>Master Data</h1>
      </div>
      <div v-if="campus" class="tt-actions items-center">
        <label class="flex items-center gap-2 text-[13px] font-medium text-[var(--tt-muted)]">
          Campus <Select v-model="campusModel" class="min-w-[180px]" :options="campuses" aria-label="Campus" />
        </label>
        <Select v-if="navCollapsed" v-model="listModel" class="min-w-[200px]" :options="listOptions" aria-label="List" />
        <button v-if="canCopy && defs[active].upload !== false" type="button" class="tt-btn" @click="uploadOpen = true">
          <span class="lucide-file-spreadsheet size-[18px]" aria-hidden="true" /> Upload Excel
        </button>
        <!-- small lists (schools, programmes, slots) are kept by hand: no Upload Excel and no Copy (APU feedback) -->
        <button v-if="canCopy && defs[active].upload !== false" type="button" class="tt-btn" @click="copyOpen = true">
          <span class="lucide-copy size-[18px]" aria-hidden="true" /> Copy from a semester plan
        </button>
      </div>
    </div>

    <div v-if="summary.error" class="tt-card"><ErrorMessage :message="errorMessage(summary.error)" /></div>
    <div v-else-if="!summary.data" class="h-80 animate-pulse rounded-[10px] bg-surface-gray-2" />

    <section v-else-if="!campus" class="tt-card">
      <!-- campuses are created on the Campuses page, not here -->
      <EmptyState icon="lucide-map-pin" title="No campus yet" description="Master data is kept per campus. Create the campus on the Campuses page first.">
        <router-link class="tt-btn primary" :to="{ name: 'Campuses' }">Go to Campuses</router-link>
      </EmptyState>
    </section>

    <MasterList v-else :key="`${campus}:${active}:${reloads}`" :campus="campus" :list-key="active" :def="defs[active]"
      :can-edit="!!summary.data.can_edit[active]" @changed="refresh" />

    <MasterUpload v-if="campus && defs[active].upload !== false" v-model:open="uploadOpen" :campus="campus" :list="active" :label="defs[active].label"
      :count="summary.data?.counts?.[active] || 0" @imported="afterImport" />
    <Dialog v-model:open="copyOpen" title="Copy master data from a semester plan" size="md">
      <div class="space-y-4">
        <p class="text-p-sm text-ink-gray-6">Adds the semester plan’s schools, programmes, cohorts, rooms and faculty to <b>{{ campus }}</b>. Records that already exist are left unchanged.</p>
        <Select v-model="copyPlan" class="w-full" label="Semester plan" :options="(plans.data || []).map((p) => ({ label: p.plan_name, value: p.name }))" placeholder="Choose a semester plan" />
        <ErrorMessage :message="copyError" />
        <div class="flex justify-end gap-2">
          <Button label="Cancel" @click="copyOpen = false" />
          <Button variant="solid" label="Copy" :loading="copying" :disabled="!copyPlan" @click="copy" />
        </div>
      </div>
    </Dialog>
  </div>
</template>

<script setup>
import { computed, ref, shallowRef, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { Button, call, createListResource, createResource, Dialog, dialog, ErrorMessage, Select, toast } from 'frappe-ui'
import EmptyState from '@/components/EmptyState.vue'
import MasterList from '@/components/master/MasterList.vue'
import MasterUpload from '@/components/master/MasterUpload.vue'
import PageHead from '@/components/PageHead.vue'
import { useMasterSummary } from '@/composables/useMasterSummary'
import { useNavCollapsed } from '@/composables/useNavCollapsed'
import { MASTER_GROUPS, masterLists } from '@/config/masterData'
import { session } from '@/session'
import { errorMessage } from '@/utils/api'

const props = defineProps({ list: { type: String, default: '' } })
const route = useRoute()
const router = useRouter()

// the side menu has a Master Data section with one line per list; with the menu collapsed, a picker in the header does instead
const { summary, campus: summaryCampus } = useMasterSummary()
const navCollapsed = useNavCollapsed()
const campuses = computed(() => summary.data?.campuses || [])
const campus = computed(() => {
  const q = route.query.campus
  return campuses.value.includes(q) ? q : campuses.value[0] || ''
})
const campusModel = computed({
  get: () => campus.value,
  set: (c) => router.replace({ name: 'MasterData', params: { list: active.value }, query: { campus: c } }),
})
const active = computed(() => (defs.value[props.list] ? props.list : 'schools'))
const listOptions = computed(() => MASTER_GROUPS.flatMap((g) => g.lists.map((k) => ({ label: `${g.group} · ${defs.value[k].label}`, value: k }))))
const listModel = computed({
  get: () => active.value,
  set: (k) => router.push({ name: 'MasterData', params: { list: k }, query: { campus: campus.value } }),
})

// display names for linked records, and options for the edit forms
const linked = (doctype, fields) =>
  createListResource({ doctype, fields: ['name', ...fields], filters: { campus: campus.value }, pageLength: 5000, onError: () => {} })
const schools = shallowRef(null)
const programmes = shallowRef(null)
function loadLookups() {
  if (!campus.value) return
  schools.value = linked('TT School', ['school_code', 'school_name'])
  programmes.value = linked('TT Programme Master', ['meeting_id', 'program_name'])
  schools.value.reload()
  programmes.value.reload()
}
function mySchools(rows) {
  const edit = session.school_access?.edit || []
  if (edit.length < 2) return []
  return rows.filter((r) => edit.includes(r.school_code)).map((r) => ({ label: `${r.school_code} · ${r.school_name}`, value: r.name }))
}
const defs = computed(() => {
  const s = schools.value?.data || []
  const p = programmes.value?.data || []
  const byName = (rows, label) => Object.fromEntries(rows.map((r) => [r.name, label(r)]))
  const sName = byName(s, (r) => r.school_code)
  const pName = byName(p, (r) => r.meeting_id)
  return masterLists(
    { school: (n) => sName[n] || '', programme: (n) => pName[n] || '' },
    {
      schools: s.map((r) => ({ label: `${r.school_code} · ${r.school_name}`, value: r.name })),
      programmes: p.map((r) => ({ label: `${r.meeting_id} · ${r.program_name}`, value: r.name })),
      meetingIds: p.map((r) => ({ label: `${r.meeting_id} · ${r.program_name}`, value: r.meeting_id })),
      layouts: [],
      // a school user who edits several schools picks one for a new programme or faculty member
      mySchools: mySchools(s),
    },
  )
})

function refresh() {
  summary.reload().catch(() => {})
  loadLookups()
}
summaryCampus.value = route.query.campus || ''
summary.reload().catch(() => {})
watch(campus, (c, old) => {
  summaryCampus.value = c
  if (c && c !== old) refresh()
})

const uploadOpen = ref(false)
const reloads = ref(0) // re-mounts the visible list after an import or copy
function afterImport() {
  reloads.value++
  refresh()
}

const canCopy = computed(() => Object.values(summary.data?.can_edit || {}).every(Boolean))
const plans = createResource({ url: 'timetable_app.api.session.list_plans', auto: true, onError: () => {} })
const copyOpen = ref(false)
const copyPlan = ref('')
const copying = ref(false)
const copyError = ref('')
async function copy() {
  copying.value = true
  copyError.value = ''
  try {
    const r = await call('timetable_app.api.master_data.copy_from_plan', { plan: copyPlan.value, campus: campus.value })
    const added = Object.values(r.created).reduce((a, b) => a + b, 0)
    const kept = Object.values(r.existing).reduce((a, b) => a + b, 0)
    toast.success(`Added ${added} records${kept ? `; ${kept} already existed` : ''}`)
    if (r.skipped_faculty?.length) {
      dialog.confirm({
        title: `${r.skipped_faculty.length} faculty not added`,
        message: `These faculty IDs are not valid email addresses, so they were left out of Master Data. Correct them on the semester plan's Course Plan and Faculty availability, then copy again: ${r.skipped_faculty.join(', ')}`,
        actions: [{ label: 'OK', variant: 'solid' }],
      })
    }
    copyOpen.value = false
    afterImport()
  } catch (e) {
    copyError.value = errorMessage(e)
  } finally {
    copying.value = false
  }
}
</script>
