import { ref, watch } from 'vue'

// Campus tree in the side menu shown or folded away; remembered per browser (best effort).
const KEY = 'tt-campus-tree-closed'
let closed = false
try {
  closed = localStorage.getItem(KEY) === '1'
} catch {
  /* private mode */
}
const open = ref(!closed)
watch(open, (v) => {
  try {
    localStorage.setItem(KEY, v ? '0' : '1')
  } catch {
    /* private mode */
  }
})

export function useCampusTreeOpen() {
  return open
}
