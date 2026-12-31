// Does the page already have its own search box?
// A list page's table carries a search over its own records, so the top bar does not show the
// global one as well (APU feedback: two search boxes on every semester plan screen).
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'

const boxes = ref(0)

// called by a component that shows a search box of its own (DataTable)
export function useOwnSearch() {
  onMounted(() => boxes.value++)
  onBeforeUnmount(() => boxes.value--)
}

export const pageHasOwnSearch = computed(() => boxes.value > 0)
