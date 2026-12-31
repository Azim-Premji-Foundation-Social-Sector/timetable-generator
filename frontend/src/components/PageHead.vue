<template>
  <PageHeader class="!min-h-[60px] !px-4 lg:!px-6">
    <div class="flex w-full flex-wrap items-center gap-3 py-2">
      <div class="flex min-w-0 flex-col">
        <small v-if="trail.length || ctxLine" class="truncate text-xs text-ink-gray-6">
          <template v-for="t in trail" :key="t.label"><router-link :to="t.route" class="hover:text-ink-gray-8 hover:underline">{{ t.label }}</router-link> / </template>{{ ctxLine }}
        </small>
        <b class="truncate text-[15px] font-semibold text-ink-gray-9">{{ title }}</b>
      </div>
      <!-- search covers input data (courses, faculty, rooms): not for a timetable-only person, and not on a
           page whose own table already has a search box (APU feedback: two searches on one screen) -->
      <div v-if="plan && !session.timetable_only && !pageHasOwnSearch" class="order-5 w-full lg:order-none lg:ml-auto lg:w-[340px] lg:min-w-[180px] lg:shrink">
        <GlobalSearch />
      </div>
      <div class="ml-auto flex items-center gap-2" :class="{ 'lg:ml-0': plan }">
        <slot />
        <button v-if="session.can_open_settings" type="button" class="grid size-9 place-items-center rounded-[7px] text-ink-gray-6 hover:bg-surface-gray-2 hover:text-ink-gray-8" aria-label="Settings" title="Settings" @click="openSettings">
          <span class="lucide-settings size-[18px]" aria-hidden="true" />
        </button>
      </div>
    </div>
  </PageHeader>
</template>

<script setup>
import { computed } from 'vue'
import { PageHeader } from 'frappe-ui'
import GlobalSearch from '@/components/GlobalSearch.vue'
import { pageHasOwnSearch } from '@/composables/usePageSearch'
import { useOptionalPlan } from '@/composables/usePlan'
import { useSettingsDialog } from '@/composables/useSettingsDialog'
import { session } from '@/session'

defineProps({
  title: { type: String, required: true },
  // [{ label, route }] parent pages, shown before the context line
  trail: { type: Array, default: () => [] },
})
const plan = useOptionalPlan()
const { openSettings } = useSettingsDialog()
const ctxLine = computed(() => {
  // outside a semester plan there is no context line: these pages are used by schools too, not only the Programme Office
  if (!plan) return ''
  const p = plan.overview.data?.plan
  return [p?.campus, p?.plan_name || plan.name].filter(Boolean).join(' · ')
})
</script>
