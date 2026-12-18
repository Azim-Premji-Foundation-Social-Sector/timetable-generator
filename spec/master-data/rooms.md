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

Every room is either a Classroom or a Lab. Both "New room" forms, the type filter, the Master Data upload
(`room_type` column) and the plan workbook import accept only these two.

## Changes

- **December 2026:** the type **Either** (a room usable as classroom or lab) was removed. A room or workbook row
  that still says `EITHER` is refused with "type Either is no longer used. Choose Classroom or Lab." Existing
  records keep their value until edited; when edited, choose Classroom or Lab. The solver still reads `EITHER`
  if it gets one, so older generated versions are unaffected.
