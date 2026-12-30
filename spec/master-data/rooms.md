# Classrooms & labs

Rooms live in two places with the same fields:

- **Master Data → Classrooms & labs** (`TT Room Master`): every room on a campus.
- **A semester plan's Classrooms & labs** (`TT Room`): the rooms that plan schedules into, from the plan workbook
  or copied into Master Data with *Copy from a semester plan*.

## Type

| Type | Needs | Used for |
|---|---|---|
| Classroom | a capacity | theory sessions |
| Lab | a lab type (e.g. COMPUTER LAB) | lab sessions of that lab type |

A lab without a lab type is refused in both places, and in the Master Data upload (its preview lists the row). In an
upload, an empty `lab_type` cell keeps the lab type already stored for that room.

A classroom without a capacity (empty or 0) is refused in the same places. An empty `capacity` cell keeps the
capacity already stored; a row without a type counts as a classroom.

Every room is either a Classroom or a Lab. Both "New room" forms, the type filter, the Master Data upload
(`room_type` column) and the plan workbook import accept only these two.

## Layouts

A room has two layout fields, named to match the Course Plan:

| Field | Label | Excel column | Shown for | Matched with (Course Plan) |
|---|---|---|---|---|
| `layouts` | Room layout | `room_layout` | Classrooms | `preferred_theory_layouts` |
| `lab_layouts` | Lab layout | `lab_layout` | Labs | `preferred_lab_layouts` |

Both are on the plan's Classrooms & labs and on Master Data (table columns and form; the form shows the one that
fits the room's type). The solver and the upload checks use a classroom's Room layout and a lab's Lab layout. An
older workbook with only `room_layout` (or a Master Data upload with `layouts`) still works: a lab with no
`lab_layout` uses that column. Course Plan offers the plan's room layouts for theory and lab layouts for labs.

## Changes

- **December 2026:** rooms got a separate **Lab layout**. Patch `v1_0.room_lab_layouts` moves a lab's old layout
  into Lab layout (plan rooms and Master Data); safe to run again.

- **December 2026:** the type **Either** (a room usable as classroom or lab) was removed. A room or workbook row
  that still says `EITHER` is refused with "type Either is no longer used. Choose Classroom or Lab." Existing
  records keep their value until edited; when edited, choose Classroom or Lab. The solver still reads `EITHER`
  if it gets one, so older generated versions are unaffected.
- **December 2026:** the "Upload checks compare…" sentence was removed from the Master Data rooms intro.
