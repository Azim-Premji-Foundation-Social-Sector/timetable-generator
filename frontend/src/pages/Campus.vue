<template>
  <PageHead :title="`${campus} campus`" :trail="[{ label: 'Campuses', route: { name: 'Campuses' } }]" />
  <div class="tt-view">
    <div class="tt-ph">
      <div>
        <h1>{{ campus }} campus</h1>
      </div>
      <div class="tt-actions items-center">
        <button v-if="masters.data?.can_delete_campus" type="button" class="tt-btn danger" @click="deleteCampus"><span class="lucide-trash-2 size-[18px]" aria-hidden="true" /> Delete campus</button>
        <button v-if="session.is_manager" type="button" class="tt-btn primary" @click="showNew = true"><span class="lucide-plus size-[18px]" aria-hidden="true" /> New semester plan</button>
      </div>
    </div>

    <div v-if="masters.error" class="tt-card"><ErrorMessage :message="errorMessage(masters.error)" /></div>
    <template v-else>
      <section class="flex flex-col gap-3">
        <div class="flex items-center gap-2 border-b border-[var(--tt-line)] pb-2">
          <span class="lucide-calendar-days size-[18px] text-[var(--tt-accent)]" aria-hidden="true" />
          <h2 class="tt-heading text-[18px] font-semibold">Semester plans</h2>
          <span class="tt-pill tabular-nums">{{ terms.length }}</span>
          <TextInput v-if="terms.length > PAGE" v-model="q" type="search" placeholder="Search semester plans" class="ml-auto w-full max-w-56" aria-label="Search semester plans" />
        </div>
        <div v-if="!plans.data" class="tt-card-grid"><div v-for="n in 2" :key="n" class="h-56 animate-pulse rounded-[10px] bg-surface-gray-2" /></div>
        <div v-else-if="!terms.length" class="tt-card items-center py-8 text-center text-[var(--tt-muted)]">
          No semester plans on this campus yet.
          <span v-if="!masterTotal">Fill its <router-link class="text-[var(--tt-accent)] underline" :to="{ name: 'MasterData', query: { campus } }">Master Data</router-link> first, then create the first semester plan.</span>
          <button v-if="session.is_manager" type="button" class="tt-btn primary mt-2" @click="showNew = true">Create the first semester plan</button>
        </div>
        <template v-else>
          <div v-if="shownTerms.length" class="tt-card-grid"><TermCard v-for="t in shownTerms" :key="t.name" :term="t" /></div>
          <p v-else class="tt-card py-6 text-center text-[var(--tt-muted)]">No semester plans match “{{ q }}”.</p>
          <button v-if="hiddenCount" type="button" class="tt-btn self-center" @click="showAll = true">
            Show all {{ matched.length }} semester plans <span class="lucide-chevron-down size-4" aria-hidden="true" />
          </button>
        </template>
      </section>
    </template>
  </div>
  <NewTermDialog v-model:open="showNew" :campus="campus" :terms="plans.data || []" />
</template>

<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { ErrorMessage, TextInput, call, createResource, dialog, toast } from 'frappe-ui'
import { useRouter } from 'vue-router'
import PageHead from '@/components/PageHead.vue'
import NewTermDialog from '@/components/terms/NewTermDialog.vue'
import TermCard from '@/components/terms/TermCard.vue'
import { useCampusPlans } from '@/composables/useCampusPlans'
import { session } from '@/session'
import { errorMessage } from '@/utils/api'

const props = defineProps({ campus: { type: String, required: true } })
const { plans, refresh } = useCampusPlans()
onMounted(refresh) // also puts a campus that was just created in the side menu
// Master Data counts: only for the delete check and the empty-state hint (no Master Data cards on this page)
const masters = createResource({ url: 'timetable_app.api.master_data.get_summary', method: 'GET', onError: () => {} })
watch(() => props.campus, (c) => masters.submit({ campus: c }).catch(() => {}), { immediate: true })
const terms = computed(() => (plans.data || []).filter((p) => p.campus === props.campus).sort((a, b) => String(b.start_date || '').localeCompare(String(a.start_date || ''))))
const masterTotal = computed(() => Object.values(masters.data?.counts || {}).reduce((a, b) => a + b, 0))
const showNew = ref(false)
const router = useRouter()

// newest first; older terms fold away once a campus has more than two rows of them
const PAGE = 8
const q = ref('')
const showAll = ref(false)
const matched = computed(() => {
  const t = q.value.trim().toLowerCase()
  return t ? terms.value.filter((p) => [p.plan_name, p.academic_year, p.status].some((v) => String(v || '').toLowerCase().includes(t))) : terms.value
})
const shownTerms = computed(() => (showAll.value || q.value.trim() ? matched.value : matched.value.slice(0, PAGE)))
const hiddenCount = computed(() => matched.value.length - shownTerms.value.length)
watch(() => props.campus, () => { q.value = ''; showAll.value = false })

function deleteCampus() {
  const c = props.campus
  if (terms.value.length) {
    // the server refuses too; say why before asking for the name
    const [first] = terms.value
    const names = terms.value.slice(0, 5).map((t) => t.plan_name).join(', ')
    const more = terms.value.length > 5 ? ` and ${terms.value.length - 5} more` : ''
    return dialog.confirm({
      title: `${c} still has semester plans`,
      message: `Delete these first: ${names}${more}. Use Delete semester plan on each one's Semester plan setup, or choose another campus there to move it.`,
      icon: 'lucide-info',
      actions: [
        { label: 'Close' },
        { label: terms.value.length === 1 ? 'Open the plan' : 'Open the first plan', variant: 'solid', onClick: ({ close }) => { close(); router.push({ name: 'PlanSetup', params: { plan: first.name } }) } },
      ],
    })
  }
  dialog.prompt({
    title: `Delete ${c} campus?`,
    message: masterTotal.value
      ? `This deletes the campus and its ${masterTotal.value} Master Data ${masterTotal.value === 1 ? 'record' : 'records'} (schools, programmes, cohorts, rooms, faculty, slots). It cannot be undone.`
      : 'This deletes the campus. It cannot be undone.',
    theme: 'red',
    fields: [{
      name: 'confirm', label: `Type ${c} to confirm`, placeholder: c, required: true,
      validate: (v) => ((v || '').trim() === c ? null : `Type ${c} exactly.`),
    }],
    confirmLabel: 'Delete campus',
    onConfirm: async () => {
      await call('timetable_app.api.master_data.delete_campus', { campus: c })
      toast.success(`${c} deleted`)
      await refresh()
      router.push({ name: 'Campuses' })
    },
  })
}
</script>
