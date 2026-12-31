# Table columns and filters

Every list table (`DataTable`) lets each viewer choose which columns stay fixed on the left while the table
scrolls sideways, how wide they are, in what order they come, and which filters are on screen. The Course
Plan is the main user: it has 25 columns.

## What the viewer can do
- **Columns** (toolbar) lists every column with a pin button. Click it to pin or unpin. The top of the menu
  shows *Pinned on the left: …* and a **Reset** button that brings back the page's default pins.
- **Column header:** the filter menu of each column has **Pin on the left** / **Unpin column**. A pinned column
  shows a pin button in its header; click it to unpin.
- Pinned columns move to the left in their normal order. The last one gets a shadow edge while scrolled.
- Pinning a hidden column shows it, and it stays shown after unpinning. Hiding a pinned column unpins it.
  *Default columns* keeps pinned columns shown.

## Defaults and memory
- A page's default pins are its columns marked `sticky: true` (Course Plan: **SI no**, **Course_ID**). Sticky
  columns are also always shown, even when unpinned.
- Choices are kept per browser and per table in `localStorage` (`tt-pins:<tableKey>`), next to the shown
  columns (`tt-cols:<tableKey>`). Pins for a column that no longer exists are dropped. A table without
  `tableKey` doesn't remember anything.

## Small screens
Pinned columns stay fixed only while they take up at most **60%** of the table's visible width, so the rest can
still scroll. The first pinned column always stays fixed. Pins that don't fit scroll with the rest. Their
header pin is faded, and the Columns menu says how many don't fit.

## Column width and order
- **Width:** drag the right edge of a column header. Double-click that edge puts the column back to the
  page's width. Widths are kept per browser and table in `tt-widths:<tableKey>` (rem per column key);
  **Reset widths** in the Columns menu clears them.
- **Order:** drag a column header onto another to drop it in that place, or use **Move left** / **Move right**
  in the column header's filter menu (the keyboard-reachable way). The order covers hidden columns too, so a
  column keeps its place when it is shown again. Kept in `tt-order:<tableKey>`; **Reset order** clears it.
- Pinned columns always come first, whatever the order: the sticky offsets are measured from the left edge.

## Filters
No filter is shown until the viewer adds one. **Add filter** lists, A–Z, both the page's own filters
(Verification, Seats, Availability …) and every column; ticking one puts its dropdown in the toolbar.
The choice is kept in `tt-filters:<tableKey>`. Each column header also keeps its own filter menu
(contains / pick values), which does not need to be added first. Pages that turn a filter on themselves
(`setFilter`) also make it appear in the toolbar.

## One search box a screen
A page's table carries the search for its own records, so the top bar hides the global search while such a
page is open (`src/composables/usePageSearch.js`: `DataTable` registers itself, `PageHead` reads the flag).

## How it works
- `src/composables/usePinnedColumns.js`: `usePins` keeps the pinned set; `useStickyOffsets` measures the
  rendered header cells (on mount, on column, density or pin changes, and through a `ResizeObserver`) and sets
  each fixed column's `left` in px. Offsets used to come from the configured rem widths, which overlapped once the
  table stretched to fill a wide screen.
- `DataTable.vue` wires both in; `ColumnChooser.vue` and `ColumnFilter.vue` hold the pin controls. The Columns
  menu is never taller than the room on screen, and its list scrolls.

## Tests
`frontend/e2e/pinned-columns.spec.js` (Playwright, against a running site; see `playwright.config.js`).
