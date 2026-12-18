"""Retire the Timetable Manager role: the programme office is now Timetable Super Admin (every campus) and Timetable
Admin (their campuses).

* People holding Timetable Manager get Timetable Super Admin (and Timetable Viewer, as Users & access gives it),
  so nobody loses what they could do.
* Customised permissions (Custom DocPerm) for Timetable Manager move to Super Admin (merged) and to Admin where
  Admin has no rule yet; Admin gets read-only on TT Settings, which is app-wide, not campus-scoped.
  The standard rules ship in the DocType files.
* The role is then removed. Safe to run again, and on a site that never had the role.
"""

import frappe

from timetable_app.setup import ensure_roles

OLD, SUPER_ADMIN, ADMIN, VIEWER = (
	"Timetable Manager",
	"Timetable Super Admin",
	"Timetable Admin",
	"Timetable Viewer",
)
READ_ONLY_FOR_ADMIN = {"TT Settings"}
RIGHTS = ("read", "write", "create", "delete", "submit", "cancel", "amend", "report", "export", "import", "print",
		  "email", "share", "select")  # fmt: skip
WRITE_RIGHTS = {"write", "create", "delete", "submit", "cancel", "amend", "import", "share", "email"}


def execute():
	if not frappe.db.exists("Role", OLD):
		return
	ensure_roles()  # after_migrate creates them too, but it runs after patches
	_move_holders()
	_move_custom_perms()
	# the old role's links, so it can be removed
	frappe.db.delete("Has Role", {"role": OLD})
	frappe.db.delete(
		"DocPerm", {"role": OLD}
	)  # none after model sync; left over only if a DocType file was not synced
	frappe.delete_doc("Role", OLD, ignore_permissions=True, force=True)  # system migration


def _move_holders():
	for user in frappe.get_all(
		"Has Role", filters={"role": OLD, "parenttype": "User"}, pluck="parent", distinct=True
	):
		if user == "Guest" or not frappe.db.exists("User", user):
			continue
		doc = frappe.get_doc("User", user)
		doc.flags.ignore_permissions = (
			True  # system migration: same people keep the same access under the new role
		)
		doc.add_roles(SUPER_ADMIN, VIEWER)


def _move_custom_perms():
	rows = frappe.get_all(
		"Custom DocPerm", filters={"role": OLD}, fields=["name", "parent", "permlevel", "if_owner", *RIGHTS]
	)
	for row in rows:
		key = {"parent": row.parent, "permlevel": row.permlevel, "if_owner": row.if_owner}
		granted = {r for r in RIGHTS if row.get(r)}
		_merge(key, SUPER_ADMIN, granted, only_if_missing=False)
		admin = granted - WRITE_RIGHTS if row.parent in READ_ONLY_FOR_ADMIN else granted
		_merge(key, ADMIN, admin, only_if_missing=True)  # an Admin rule set by hand is kept as it is
		frappe.delete_doc("Custom DocPerm", row.name, ignore_permissions=True, force=True)
		frappe.clear_cache(doctype=row.parent)


def _merge(key: dict, role: str, rights: set[str], only_if_missing: bool):
	if not rights:
		return
	existing = frappe.db.get_value("Custom DocPerm", {**key, "role": role})
	if existing:
		if not only_if_missing:
			frappe.db.set_value("Custom DocPerm", existing, {r: 1 for r in rights})
		return
	frappe.get_doc({"doctype": "Custom DocPerm", **key, "role": role, **{r: 1 for r in rights}}).insert(
		ignore_permissions=True
	)
