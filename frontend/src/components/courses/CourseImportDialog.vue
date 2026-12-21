<template>
  <Dialog v-model:open="open" title="Import courses" icon="lucide-file-up" size="2xl">
    <div class="flex flex-col gap-5">
      <!-- 1. template -->
      <section class="flex flex-col gap-2">
        <h3 class="text-sm font-semibold text-ink-gray-8">1. Fill the template</h3>
        <p class="text-p-sm text-ink-gray-6">
          One row per section on the <b>Course_Plan</b> sheet.
          Faculty named on a course are added to Faculty availability with every slot free.
        </p>
        <div class="flex flex-wrap gap-2">
          <Button icon-left="lucide-file-spreadsheet" label="Sample template" @click="download('timetable_app.api.course_plan.download_template', { plan })" />
          <Button variant="ghost" icon-left="lucide-download" label="Current course list" @click="download('timetable_app.api.course_plan.download', { plan })" />
        </div>
      </section>

      <!-- 2. file -->
      <section class="flex flex-col gap-2">
        <h3 class="text-sm font-semibold text-ink-gray-8">2. Choose the file</h3>
        <FileUploader file-types=".xlsx" :validate-file="validate" @success="onUploaded">
          <template #default="{ openFileSelector, uploading, progress, error: uploadError }">
            <div class="flex flex-wrap items-center gap-3">
              <Button :disabled="uploading" icon-left="lucide-upload" :label="uploading ? `Uploading ${progress}%` : file ? 'Choose another file' : 'Choose .xlsx file'" @click="openFileSelector" />
              <span v-if="file" class="min-w-0 truncate text-p-sm text-ink-gray-7">{{ file.file_name }}</span>
            </div>
            <ErrorMessage class="mt-2" :message="uploadError" />
          </template>
        </FileUploader>
      </section>

      <!-- 3. preview: a status line, then rows that are skipped and checks to fix, each with how to fix it -->
      <section v-if="file && !result" class="flex flex-col gap-3">
        <h3 class="text-sm font-semibold text-ink-gray-8">3. Check what will change</h3>
        <div v-if="preview.loading" class="flex items-center gap-2 text-p-sm text-ink-gray-6"><Spinner class="size-4" /> Reading the file…</div>
        <div v-else-if="preview.error" class="flex gap-2.5 rounded-[8px] bg-[var(--tt-bad-soft)] px-3 py-2.5 text-p-sm" role="alert">
          <span class="lucide-file-x mt-0.5 size-4 shrink-0 text-[var(--tt-bad)]" aria-hidden="true" />
          <div>
            <div class="font-semibold text-ink-gray-8">This file can't be read</div>
            <div class="text-ink-gray-7">{{ errorMessage(preview.error) }}</div>
            <div class="mt-1 text-ink-gray-6">Check that it is the Course_Plan template saved as .xlsx, then choose it again.</div>
          </div>
        </div>
        <template v-else-if="preview.data">
          <!-- status -->
          <div class="flex items-start gap-2.5 rounded-[8px] px-3 py-2.5 text-p-sm" :class="status.box" role="status">
            <span :class="status.icon" class="mt-0.5 size-4 shrink-0" aria-hidden="true" />
            <div>
              <div class="font-semibold text-ink-gray-9">{{ status.title }}</div>
              <div class="text-ink-gray-7">{{ status.text }}</div>
            </div>
          </div>

          <div class="grid grid-cols-1 gap-2 sm:grid-cols-2">
            <div v-for="(c, sheet) in shownCounts" :key="sheet" class="rounded-[8px] border border-[var(--tt-line-soft)] bg-[var(--tt-surface-2)] px-3 py-2">
              <div class="text-[12.5px] text-[var(--tt-muted)]">{{ sheet }}</div>
              <div class="text-[13.5px]"><b>{{ c.add || 0 }}</b> new · <b>{{ c.update || 0 }}</b> changed · {{ c.same || 0 }} unchanged<span v-if="c.error" class="text-[var(--tt-bad)]"> · <b>{{ c.error }}</b> skipped</span></div>
            </div>
          </div>

          <!-- rows that are skipped -->
          <div v-if="problems.length" class="flex flex-col gap-1.5">
            <div class="text-[13.5px] font-semibold text-ink-gray-8">
              {{ problems.length }} {{ problems.length === 1 ? 'row will be skipped' : 'rows will be skipped' }}
              <span class="font-normal text-ink-gray-6">· fix {{ problems.length === 1 ? 'it' : 'them' }} in the file and upload it again</span>
            </div>
            <div class="max-h-56 overflow-auto rounded-[8px] border border-[var(--tt-line-soft)]">
              <table class="w-full text-left text-[13px]">
                <thead class="sticky top-0 bg-[var(--tt-surface-2)] text-[12px] text-[var(--tt-muted)]">
                  <tr><th class="px-2.5 py-1.5 font-medium">Row</th><th class="px-2.5 py-1.5 font-medium">Course</th><th class="px-2.5 py-1.5 font-medium">Problem</th><th class="px-2.5 py-1.5 font-medium">How to fix</th></tr>
                </thead>
                <tbody>
                  <tr v-for="r in problems" :key="`${r.sheet}${r.row}`" class="border-t border-[var(--tt-line-soft)] align-top">
                    <td class="whitespace-nowrap px-2.5 py-1.5 tabular-nums text-ink-gray-6">{{ r.sheet }} {{ r.row }}</td>
                    <td class="px-2.5 py-1.5 font-medium">{{ r.key || '—' }}</td>
                    <td class="px-2.5 py-1.5"><div class="text-[var(--tt-bad)]">{{ problemInfo(r.code, r.message).title }}</div><div v-if="PROBLEMS[r.code]" class="text-[12px] text-ink-gray-5">{{ r.message }}</div></td>
                    <td class="px-2.5 py-1.5 text-ink-gray-7">{{ problemInfo(r.code).fix }}</td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>

          <!-- checks on the Course Plan after the import: grouped by kind, each with how to fix -->
          <div v-if="issueGroups.length" class="flex flex-col gap-1.5">
            <div class="text-[13.5px] font-semibold text-ink-gray-8">
              <template v-if="errorCount">{{ errorCount }} {{ errorCount === 1 ? 'thing' : 'things' }} to fix before generating</template>
              <template v-else>{{ issueCount }} {{ issueCount === 1 ? 'note' : 'notes' }}</template>
              <span class="font-normal text-ink-gray-6">· the import can still go ahead</span>
            </div>
            <details v-for="g in issueGroups" :key="g.code" class="group rounded-[8px] border border-[var(--tt-line-soft)] bg-[var(--tt-surface)]" :open="issueGroups.length <= 2">
              <summary class="flex cursor-pointer list-none items-center gap-2 px-3 py-2 text-[13.5px] [&::-webkit-details-marker]:hidden">
                <span class="lucide-chevron-right size-3.5 shrink-0 text-ink-gray-5 transition-transform group-open:rotate-90" aria-hidden="true" />
                <span :class="g.level === 'error' ? 'text-[var(--tt-warn)]' : 'text-ink-gray-6'" class="font-medium">{{ g.title }}</span>
                <span class="tt-pill tabular-nums">{{ g.items.length }}</span>
              </summary>
              <div class="border-t border-[var(--tt-line-soft)] px-3 py-2 text-[13px]">
                <p v-if="g.fix" class="mb-1.5 text-ink-gray-7"><b>How to fix:</b> {{ g.fix }}</p>
                <ul class="max-h-32 list-disc overflow-y-auto pl-5 text-ink-gray-6">
                  <li v-for="(i, n) in g.items" :key="n">{{ i.message }}</li>
                </ul>
              </div>
            </details>
          </div>

          <div v-if="problems.length || issueGroups.length">
            <Button size="sm" variant="ghost" icon-left="lucide-download" label="Download list of problems (CSV)" @click="downloadProblems" />
          </div>
          <p v-if="!changes && !problems.length" class="text-p-sm text-ink-gray-6">Nothing new in this file: every row is already in the course list.</p>
        </template>
      </section>

      <!-- result -->
      <section v-if="result" class="flex flex-col gap-2 rounded-[8px] bg-[var(--tt-surface-2)] p-3 text-[13.5px]">
        <div class="font-semibold">Imported</div>
        <div class="flex flex-wrap gap-x-4 gap-y-1">
          <span v-for="(n, k) in result.counts" :key="k">{{ k }}: <b>{{ n }}</b></span>
        </div>
        <p v-for="n in result.notes || []" :key="n" class="text-[var(--tt-warn)]">{{ n }}</p>
        <div v-if="result.skipped.length">
          <div class="text-[var(--tt-warn)]">{{ result.skipped.length }} {{ result.skipped.length === 1 ? 'row was' : 'rows were' }} skipped:</div>
          <ul class="max-h-32 list-disc overflow-y-auto pl-5 text-[var(--tt-muted)]"><li v-for="s in result.skipped" :key="s">{{ s }}</li></ul>
        </div>
        <p v-if="result.faculty_to_check" class="tt-notice !mt-1">
          <span class="ic lucide-calendar-clock size-4 shrink-0" aria-hidden="true" />
          <span>{{ result.faculty_to_check }} {{ result.faculty_to_check === 1 ? 'faculty member has' : 'faculty have' }} every slot free. Next, mark the slots they're busy in Faculty availability.</span>
        </p>
      </section>
    </div>

    <template #actions>
      <div class="flex flex-wrap justify-end gap-2">
        <template v-if="result">
          <Button label="Close" @click="open = false" />
          <Button v-if="result.faculty_to_check" variant="solid" icon-left="lucide-users" label="Mark faculty busy slots" @click="goFaculty" />
        </template>
        <template v-else>
          <Button label="Cancel" @click="open = false" />
          <Button variant="solid" :loading="importing" :disabled="!changes" :label="changes ? `Import ${changes} ${changes === 1 ? 'row' : 'rows'}` : 'Import'" @click="doImport" />
        </template>
      </div>
    </template>
  </Dialog>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { Button, Dialog, ErrorMessage, FileUploader, Spinner, createResource, toast } from 'frappe-ui'
import { api, download, errorMessage } from '@/utils/api'
import { PROBLEMS, problemInfo, problemsCsv } from '@/config/importProblems'

// Course_Plan / Categories upload from the Course list: same endpoints and rules as Bulk upload ("add" mode).
const props = defineProps({ plan: { type: String, required: true } })
const emit = defineEmits(['imported'])
const open = defineModel('open', { type: Boolean, default: false })
const router = useRouter()
const file = ref(null)
const result = ref(null)
const importing = ref(false)
const preview = createResource({ url: 'timetable_app.api.course_plan.preview', method: 'GET', onError: () => {} })
const changes = computed(() => Object.values(preview.data?.counts || {}).reduce((n, c) => n + (c.add || 0) + (c.update || 0), 0))
const problems = computed(() => (preview.data?.rows || []).filter((r) => r.action === 'error'))
// only the sheets the file has rows on (a Course_Plan-only file does not show an empty Categories box)
const shownCounts = computed(() => Object.fromEntries(Object.entries(preview.data?.counts || {}).filter(([sheet, c]) => Object.keys(c).length || preview.data?.sheets?.[sheet])))
const issues = computed(() => preview.data?.issues || [])
const issueCount = computed(() => issues.value.length)
const errorCount = computed(() => issues.value.filter((i) => i.level === 'error').length)
const issueGroups = computed(() => {
  const groups = {}
  for (const i of issues.value) {
    const g = (groups[i.code] ||= { code: i.code, level: i.level, ...problemInfo(i.code, i.code), items: [] })
    if (i.level === 'error') g.level = 'error'
    g.items.push(i)
  }
  // errors first, then by size
  return Object.values(groups).sort((a, b) => (a.level === b.level ? b.items.length - a.items.length : a.level === 'error' ? -1 : 1))
})
const status = computed(() => {
  const n = changes.value
  const rows = `${n} ${n === 1 ? 'row' : 'rows'}`
  if (!n && problems.value.length)
    return { box: 'bg-[var(--tt-bad-soft)]', icon: 'lucide-circle-x text-[var(--tt-bad)]', title: 'Nothing can be imported yet', text: 'Every row with data has a problem. Fix the rows below and upload the file again.' }
  if (!n)
    return { box: 'bg-[var(--tt-surface-2)]', icon: 'lucide-info text-ink-gray-6', title: 'Nothing to import', text: 'Every row is already in the course list as it is in the file.' }
  if (problems.value.length)
    return { box: 'bg-[var(--tt-warn-soft)]', icon: 'lucide-triangle-alert text-[var(--tt-warn)]', title: `${rows} ready to import, ${problems.value.length} will be skipped`, text: 'You can import now and upload the skipped rows later, or fix the file first.' }
  if (errorCount.value)
    return { box: 'bg-[var(--tt-warn-soft)]', icon: 'lucide-circle-check text-[var(--tt-ok)]', title: `${rows} ready to import`, text: 'Some details need fixing before you generate a timetable; see the list below.' }
  return { box: 'bg-[var(--tt-ok-soft)]', icon: 'lucide-circle-check text-[var(--tt-ok)]', title: `${rows} ready to import`, text: issueCount.value ? 'No problems found; see the notes below.' : 'No problems found.' }
})
function downloadProblems() {
  const blob = new Blob(['\ufeff' + problemsCsv(problems.value, issues.value)], { type: 'text/csv;charset=utf-8' })
  const a = Object.assign(document.createElement('a'), { href: URL.createObjectURL(blob), download: `${props.plan}_import_problems.csv` })
  a.click()
  URL.revokeObjectURL(a.href)
}
const validate = (f) => (!f.name.toLowerCase().endsWith('.xlsx') ? 'Choose an .xlsx file' : null)

watch(open, (o) => {
  if (!o) return
  file.value = null
  result.value = null
  preview.reset()
})
function onUploaded(f) {
  file.value = f
  result.value = null
  preview.submit({ plan: props.plan, file_url: f.file_url }).catch(() => {})
}
async function doImport() {
  importing.value = true
  try {
    result.value = await api('timetable_app.api.course_plan.import_upload', { plan: props.plan, file_url: file.value.file_url })
    toast.success('Courses imported')
    emit('imported', result.value)
  } finally {
    importing.value = false
  }
}
function goFaculty() {
  open.value = false
  router.push({ name: 'Faculty', params: { plan: props.plan } })
}
</script>
