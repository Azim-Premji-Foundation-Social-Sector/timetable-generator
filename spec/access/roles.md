# Roles

Managed on **Users & access** (`/timetable/access`). Role rights ship in the DocType files; a System Manager can
change them on the Roles tab (Custom DocPerm).

## App roles

| Role | Who | What they can do |
|---|---|---|
| Timetable Super Admin | Programme office, every campus | Semester plans, import, generate, review & adjust, submit versions, freeze / verification switches, change requests, Settings; schools and Master Data; people's school access. |
| Timetable Admin | Programme office, their campuses | Same as Super Admin, limited to the campuses set on the person (TT Campus User Permission). **Settings is read-only** because it is app-wide. Cannot add or change campuses (TT Campus is read-only). |
| Timetable Approver | Reviewers | Reviews and approves timetable versions. |
| Timetable Viewer | Everyone who signs in | Views plans and timetables. Given automatically with an admin or school role. |

App roles are given and taken away by a System Manager only.

## School roles

`PO_RO`, `PO_RW`, `PC_RO`, `PC_RW`: Programme Office or Coordinator, read-only or read-write, tagged per person
with the schools they work on (see `school_scope.py`). Admins can give these on their campuses.

## Programme office in code

- `school_scope.PROGRAMME_OFFICE_ROLES` = System Manager, Timetable Super Admin, Timetable Admin.
  These people edit every school's records (not school-scoped) and count as **PO** in maker-checker.
- `api.common.is_manager()` / `require_manager()` gate the programme-office actions (generate, import, submit,
  reopen, freeze, …). Each call is paired with `check_plan` / `check_version`, which applies the campus limit,
  so an Admin cannot act on another campus's plan.
- The SPA reads `session.is_manager` for the same buttons.

## Timetable Manager (retired, December 2026)

Timetable Manager used to be the programme-office role. It overlapped with Super Admin / Admin and is removed.
Patch `v1_0.retire_timetable_manager` (runs on migrate, safe to run again):

1. Gives everyone who held it **Timetable Super Admin** and Timetable Viewer, so nobody loses access.
   Narrow someone to **Timetable Admin** on Users & access if they should only work on their campuses.
2. Moves customised rights (Custom DocPerm) for the role to Super Admin (merged) and to Admin where Admin had no
   rule yet (TT Settings: read-only for Admin).
3. Deletes the role.
