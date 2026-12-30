<template>
  <PageHead title="Semester plan setup">
    <Button v-if="plan.overview.data?.can_delete" variant="ghost" theme="red" icon-left="lucide-trash-2" label="Delete semester plan" @click="deletePlan" />
    <Button v-if="canEdit" variant="solid" label="Save" :loading="saving" :disabled="!doc" @click="save" />
  </PageHead>
  <div v-if="!doc" class="flex justify-center py-20"><Spinner class="size-6" /></div>
  <div v-else class="tt-page tt-narrow space-y-8">
    <PageIntro title="Semester plan setup" icon="lucide-calendar-cog" />
    <section class="space-y-4">
      <h2 class="font-medium text-ink-gray-8">Semester plan</h2>
      <div class="grid gap-4 sm:grid-cols-3">
        <TextInput :model-value="doc.plan_name" label="Semester plan name" disabled />
        <Select v-model="doc.campus" class="w-full" label="Campus" :options="campusOptions" :disabled="!canEdit" placeholder="Choose a campus"
          description="People limited to a campus see only its plans." />
        <div class="grid grid-cols-3 gap-2">
          <Select v-model="doc.plan_year" label="Year" :options="YEARS" :disabled="!canEdit" />
          <Select v-model="doc.plan_month" label="Month" :options="MONTHS" :disabled="!canEdit" />
          <Select v-model="doc.career" label="Career" :options="['ALL', 'UG', 'PG']" :disabled="!canEdit" />
        </div>
        <TextInput v-model="doc.start_date" type="date" label="Semester starts" :disabled="!canEdit" />
        <TextInput v-model="doc.end_date" type="date" label="Semester ends" :disabled="!canEdit" />
        <!-- "Slots blocked every day" is not used any more (APU feedback): shown only on an older plan that still has a value, so it can be cleared -->
        <TextInput v-if="hadLunchSlots" v-model="doc.lunch_slots" label="Slots blocked every day" placeholder="e.g. 3" :description="`Consecutive slot numbers (0–${Math.max(0, (doc.slots?.length || 1) - 1)}) no class may use, e.g. a lunch slot.`" :disabled="!canEdit" />
      </div>
    </section>

    <section class="space-y-4">
      <h2 class="font-medium text-ink-gray-8">Week structure</h2>
      <div class="grid gap-4 sm:grid-cols-2">
        <div>
          <div class="mb-1.5 text-xs text-ink-gray-5">Teaching days</div>
          <div class="flex flex-wrap gap-1.5">
            <button v-for="d in ALL_DAYS" :key="d" type="button" :disabled="!canEdit" class="rounded-md border px-3 py-1 text-sm transition"
              :class="days.includes(d) ? 'border-[var(--tt-accent)] bg-[var(--tt-accent-soft)] font-medium text-[var(--tt-accent)]' : 'border-[var(--tt-line)] text-[var(--tt-muted)] hover:bg-[var(--tt-surface-2)]'"
              :aria-pressed="days.includes(d)" @click="toggleDay(d)">{{ d }}</button>
          </div>
        </div>
        <div>
          <div class="mb-1.5 text-xs text-ink-gray-5">Regular days</div>
          <div class="flex flex-wrap gap-1.5">
            <button v-for="d in days" :key="d" type="button" :disabled="!canEdit" class="rounded-md border px-3 py-1 text-sm transition"
              :class="regularDays.includes(d) ? 'border-transparent bg-[var(--tt-accent)] font-medium text-white' : 'border-[var(--tt-line)] text-[var(--tt-muted)] hover:bg-[var(--tt-surface-2)]'"
              :aria-pressed="regularDays.includes(d)" @click="toggleRegularDay(d)">{{ d }}</button>
          </div>
        </div>
      </div>
      <div class="overflow-x-auto rounded-xl border border-outline-gray-2 bg-surface-base">
        <table class="w-full text-sm">
          <thead class="bg-surface-gray-1 text-left text-ink-gray-6">
            <tr><th class="w-14 px-3 py-2 font-medium">Slot</th><th class="px-3 py-2 font-medium">Label</th><th class="px-3 py-2 font-medium">Starts</th><th class="px-3 py-2 font-medium">Ends</th><th class="px-3 py-2 font-medium">Regular</th><th class="w-32"></th></tr>
          </thead>
          <tbody>
            <tr v-for="(s, i) in doc.slots" :key="s.name || s._key" class="border-t border-outline-gray-1">
              <td class="px-3 py-1.5 tabular-nums text-ink-gray-6">{{ i }}</td>
              <td class="px-3 py-1.5"><TextInput v-model="s.label" :disabled="!canEdit" /></td>
              <td class="px-3 py-1.5"><TextInput v-model="s.start_time" type="time" :disabled="!canEdit" /></td>
              <td class="px-3 py-1.5"><TextInput v-model="s.end_time" type="time" :disabled="!canEdit" /></td>
              <td class="px-3 py-1.5"><Checkbox v-model="s.regular" :disabled="!canEdit" /></td>
              <td class="px-3 py-1.5">
                <div v-if="canEdit" class="flex justify-end gap-0.5">
                  <Button icon="lucide-arrow-up" label="Move up" variant="ghost" :disabled="i === 0" @click="move(i, -1)" />
                  <Button icon="lucide-arrow-down" label="Move down" variant="ghost" :disabled="i === doc.slots.length - 1" @click="move(i, 1)" />
                  <Button icon="lucide-trash-2" label="Remove slot" variant="ghost" theme="red" :disabled="doc.slots.length <= 1" @click="doc.slots.splice(i, 1)" />
                </div>
              </td>
            </tr>
          </tbody>
        </table>
        <div v-if="canEdit" class="flex items-center gap-3 border-t border-outline-gray-1 px-3 py-2">
          <Button icon-left="lucide-plus" label="Add slot" :disabled="doc.slots.length >= 12" @click="addSlot" />
          <span class="text-xs text-ink-gray-5">{{ days.length }} days × {{ doc.slots.length }} slots = {{ days.length * doc.slots.length }} slots a week (up to 12 per day)</span>
        </div>
      </div>
      <!-- the day's slots repeated on every teaching day, with the slot number each one gets (day × slots a day + slot) -->
      <div v-if="days.length && doc.slots.length" class="space-y-2">
        <div class="flex flex-wrap items-baseline gap-x-3">
          <h3 class="text-sm font-medium text-ink-gray-8">Whole week with slot numbers</h3>
          <span class="text-xs text-ink-gray-5">The slots above repeat on every teaching day. Use these numbers for allowed slots and meeting slots.</span>
        </div>
        <div class="overflow-x-auto rounded-xl border border-outline-gray-2 bg-surface-base">
          <table class="w-full text-sm" aria-label="Slot numbers for the whole week">
            <thead class="bg-surface-gray-1 text-ink-gray-6">
              <tr>
                <th class="px-3 py-2 text-left font-medium">Slot</th>
                <th v-for="d in days" :key="d" class="px-2 py-2 text-center font-medium" :class="regularDays.includes(d) ? '' : 'text-ink-gray-4'">{{ d }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="(s, i) in doc.slots" :key="s.name || s._key" class="border-t border-outline-gray-1">
                <td class="whitespace-nowrap px-3 py-1.5">
                  <div class="text-ink-gray-8">{{ s.label || `Slot ${i}` }}</div>
                  <div v-if="s.start_time || s.end_time" class="text-xs tabular-nums text-ink-gray-5">{{ s.start_time || '…' }}–{{ s.end_time || '…' }}</div>
                </td>
                <td v-for="(d, di) in days" :key="d" class="px-2 py-1.5 text-center">
                  <span class="inline-block min-w-9 rounded-md px-2 py-0.5 tabular-nums"
                    :class="regularDays.includes(d) && s.regular ? 'bg-[var(--tt-accent-soft)] font-medium text-[var(--tt-accent)]' : 'text-ink-gray-5'"
                    :title="`${d} · ${s.label || `Slot ${i}`}: slot ${di * doc.slots.length + i}${regularDays.includes(d) && s.regular ? ' (regular)' : ''}`">{{ di * doc.slots.length + i }}</span>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
        <p class="text-xs text-ink-gray-5"><span class="inline-block size-2.5 rounded-sm bg-[var(--tt-accent-soft)] align-middle" aria-hidden="true" /> Regular slot on a regular day</p>
      </div>
    </section>
  </div>
</template>

<script setup>
import { computed, ref } from 'vue'
import { useRouter } from 'vue-router'
import { Button, Checkbox, Select, Spinner, TextInput, call, createResource, dialog, toast } from 'frappe-ui'
import PageHead from '@/components/PageHead.vue'
import PageIntro from '@/components/PageIntro.vue'
import { useEditing } from '@/composables/useEditing'
import { useCampusPlans } from '@/composables/useCampusPlans'
import { usePlan } from '@/composables/usePlan'
import { api } from '@/utils/api'

const MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December']
const YEARS = Array.from({ length: 8 }, (_, i) => new Date().getFullYear() - 3 + i).map((y) => ({ label: String(y), value: y }))
import { ALL_DAYS } from '@/utils/timetable'

const plan = usePlan()
const router = useRouter()
const { refresh } = useCampusPlans()
const { canEdit } = useEditing()
const doc = ref(null)
const campusList = createResource({ url: 'timetable_app.api.master_data.get_summary', method: 'GET', auto: true, onError: () => {} })
const campusOptions = computed(() => {
  const list = [...(campusList.data?.campuses || [])]
  if (doc.value?.campus && !list.includes(doc.value.campus)) list.push(doc.value.campus)
  return list.map((c) => ({ label: c, value: c }))
})
const saving = ref(false)
const days = ref([])
const regularDays = ref([])
const hadLunchSlots = ref(false)
// days and slot rows as last saved: removing one drops its availability and slots on Save (TTPlan.detect_week_change)
const saved = ref({ days: [], slots: [] })
let keySeq = 0
// '6:30:00' -> '06:30' (what <input type="time"> and the server expect)
function toHHMM(t) {
  if (!t) return ''
  const [h = '', m = '00'] = String(t).split(':')
  return h === '' ? '' : `${h.padStart(2, '0')}:${m.padStart(2, '0').slice(0, 2)}`
}

async function load() {
  const d = await call('frappe.client.get', { doctype: 'TT Plan', name: plan.name })
  d.slots = (d.slots || []).map((s) => ({ ...s, regular: !!s.regular, start_time: toHHMM(s.start_time), end_time: toHHMM(s.end_time) }))
  doc.value = d
  hadLunchSlots.value = !!d.lunch_slots
  days.value = (d.teaching_days || 'Mon,Tue,Wed,Thu,Fri,Sat').split(',').filter(Boolean)
  regularDays.value = (d.regular_days || 'Mon,Tue,Wed,Thu,Fri').split(',').filter(Boolean)
  saved.value = { days: [...days.value], slots: d.slots.filter((s) => s.name).map((s) => ({ name: s.name, label: s.label })) }
}
load()

function toggleDay(d) {
  days.value = days.value.includes(d) ? days.value.filter((x) => x !== d) : ALL_DAYS.filter((x) => x === d || days.value.includes(x))
  regularDays.value = regularDays.value.filter((x) => days.value.includes(x))
}
function toggleRegularDay(d) {
  regularDays.value = regularDays.value.includes(d) ? regularDays.value.filter((x) => x !== d) : days.value.filter((x) => x === d || regularDays.value.includes(x))
}
function move(i, step) {
  const rows = doc.value.slots
  ;[rows[i], rows[i + step]] = [rows[i + step], rows[i]]
}
function addSlot() {
  doc.value.slots.push({ _key: `new-${++keySeq}`, label: `Slot ${doc.value.slots.length}`, start_time: '', end_time: '', regular: false })
}

// Removed days and slots lose their faculty availability, allowed slots and meeting slots on Save, so ask first.
function removedParts() {
  const kept = new Set(doc.value.slots.map((s) => s.name).filter(Boolean))
  return [
    ...saved.value.days.filter((d) => !days.value.includes(d)),
    ...saved.value.slots.filter((s) => !kept.has(s.name)).map((s) => s.label || 'a slot'),
  ]
}
function save() {
  if (!days.value.length) return toast.error('Choose at least one teaching day.')
  if (!regularDays.value.length) return toast.error('Choose at least one regular day.')
  const removed = removedParts()
  if (!removed.length) return doSave()
  dialog.confirm({
    title: `Remove ${removed.join(', ')}?`,
    message: 'Faculty availability, allowed slots and meeting slots on what you removed will be lost when you save.',
    confirmLabel: 'Save',
    onConfirm: doSave,
  })
}
// The server refuses a published, frozen or generating plan too (TTPlan.on_trash); say why before asking for the name.
function deletePlan() {
  const { plan: p, counts, version_count: versions } = plan.overview.data
  const blocked = p.status === 'Finalised'
    ? { why: 'It has a published timetable. Reopen it on Versions & review first.', label: 'Open Versions & review', route: 'Versions' }
    : p.frozen ? { why: 'It is frozen. Unfreeze it on Changes to verify first.', label: 'Open Changes to verify', route: 'Changes' } : null
  if (blocked)
    return dialog.confirm({
      title: "This semester plan can't be deleted yet",
      message: blocked.why,
      icon: 'lucide-info',
      actions: [
        { label: 'Close' },
        { label: blocked.label, variant: 'solid', onClick: ({ close }) => { close(); router.push({ name: blocked.route, params: { plan: p.name } }) } },
      ],
    })
  const n = (count, one) => `${count || 0} ${one}${count === 1 ? '' : 's'}`
  dialog.prompt({
    title: `Delete ${p.plan_name}?`,
    message: `This deletes the semester plan with its ${n(counts['TT Section'], 'course section')}, ${n(versions, 'timetable version')} and all its other data. Master Data is kept. It cannot be undone.`,
    theme: 'red',
    fields: [{
      name: 'confirm', label: `Type ${p.plan_name} to confirm`, placeholder: p.plan_name, required: true,
      validate: (v) => ((v || '').trim() === p.plan_name.trim() ? null : `Type ${p.plan_name} exactly.`),
    }],
    confirmLabel: 'Delete semester plan',
    onConfirm: async () => {
      await call('frappe.client.delete', { doctype: 'TT Plan', name: p.name })
      toast.success(`${p.plan_name} deleted`)
      await router.push(p.campus ? { name: 'Campus', params: { campus: p.campus } } : { name: 'Campuses' })
      refresh()
    },
  })
}
async function doSave() {
  saving.value = true
  try {
    const d = doc.value
    await api('frappe.client.set_value', {
      doctype: 'TT Plan',
      name: plan.name,
      fieldname: {
        campus: d.campus, plan_year: d.plan_year || null, plan_month: d.plan_month || '', career: d.career || 'ALL',
        // the cycle shown on cards ("January 2027") follows month and year
        academic_year: d.plan_month && d.plan_year ? `${d.plan_month} ${d.plan_year}` : d.academic_year, start_date: d.start_date || null, end_date: d.end_date || null, lunch_slots: d.lunch_slots || '',
        teaching_days: days.value.join(','), regular_days: regularDays.value.join(','),
        // existing rows keep their id so the server can follow moved / removed slots
        slots: d.slots.map((s, i) => ({ ...(s.name ? { name: s.name } : {}), idx: i + 1, slot_index: i, label: s.label, start_time: s.start_time || null, end_time: s.end_time || null, regular: s.regular ? 1 : 0 })),
      },
    })
    toast.success('Saved')
    await load()
    plan.reload()
  } finally {
    saving.value = false
  }
}
</script>
