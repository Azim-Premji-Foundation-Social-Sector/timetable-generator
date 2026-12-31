# Roles

Managed on **Users & access** (`/timetable/access`). Role rights ship in the DocType files; a System Manager can
change them on the Roles tab (Custom DocPerm).

## App roles

| Role | Who | What they can do |
|---|---|---|
| Timetable Super Admin | Programme office, every campus | Semester plans, import, generate, review & adjust, submit versions, freeze / verification switches, change requests, Settings; schools and Master Data; people's school access. |
| Timetable Admin | Programme office, their campuses | Same as Super Admin, limited to the campuses set on the person (TT Campus User Permission). **Settings is read-only** because it is app-wide. Cannot add or change campuses (TT Campus is read-only). |
| Timetable Approver | Reviewers | Approves or rejects submitted timetable versions. **Hidden** from Users & access (APU feedback, 2026-12-21); a System Manager gives it in Desk. |
| Timetable Viewer | Everyone who signs in | **Timetables only, no input data**: My timetable, Versions & review, Free slots, Reports (not the input workbook). Rights only on TT Campus, TT Plan, TT Version and TT Entry, so the server refuses input records too. A plan opens on My timetable; other screens send them back. Given automatically with an admin or school role, and as the only role when someone is first added, including a **New account** closed without choosing anything. |

An account with no role at all (all access removed, or created before December 2026 without a role) stays on the People
tab as **No access**, for every admin, and does not count under *People with access*. Open it to give access again. A user
who holds only roles from outside the app is not listed; **Add people** finds them by name or email.

**New account** has an optional **Password**. It must meet the site's password policy (System Settings). Left empty, the
person sets their own from the welcome email, which needs an outgoing Email Account on the site.

The People tab filters by role, campus and **status** (Active, Needs school level access, No access, Disabled).

**Set password** in a person's side panel changes an existing person's password and signs them out everywhere. System
Manager only (button and server), because whoever sets a password can sign in as that person.

App roles are given and taken away by a System Manager only. **Settings** opens for Timetable Super Admin and Admin
only (TT Settings rights); only Super Admin can change it, including the app name. The name menu has no *Open Desk*.

## School roles

Three roles, shown as **Programme office and Programme Co-ordinator roles**, tagged per person with the schools they work on (see
`school_scope.py`). Admins can give these on their campuses.

| Role | Description |
|---|---|
| `PO_RW` | Programme Office · Read-write: can change records of their schools |
| `PC_RW` | Programme Coordinator · Read-write: can change records of their schools |
| `PO_PC_RO` | PO & PC · Read-only: can view only |

All three ship with read rights on the input records (they no longer rely on Timetable Viewer); the RW roles also
create / change / delete school-scoped records. A person with a school role but no school shows **Needs school level
access** on the People tab.

Patch `v1_0.one_read_only_school_role` (2026-12-21, safe to run again): moves holders and school tags of the old
`PO_RO` / `PC_RO` to `PO_PC_RO` and deletes the old roles; on DocTypes with customised rights it adds the school roles'
shipped rules where they have none, removes Viewer's rules on input records, and leaves TT Settings to the admin roles.

## Roles tab

The permission grid lists **screens** (with the record underneath) and only Read / Write / Create / Delete. Records the
app keeps itself (TT Change, TT Change Request, TT Entry, TT Version, TT Room Booking) and TT Role School are not
listed. Filter: All / Granted / Not granted.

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
