"""Access roles after the APU feedback of 2026-12-21.

* PO_RO and PC_RO become one read-only school role, PO_PC_RO: holders and their school tags move over, then the old
  roles are removed.
* Timetable Viewer sees timetables only: on input records (Course Plan, faculty, rooms, Master Data, ...) its rights are
  taken away. School roles now carry their own read rights instead of relying on Viewer.
* Settings (TT Settings) is for Timetable Admin and Super Admin only: other roles' rules on it go.

Rights ship in the DocType files. A DocType whose permissions were customised (Roles & permissions screen) ignores
those, so its custom rules are brought in line too: the school roles get the shipped rules where they have none yet
(a choice an admin made is kept), and Viewer's rules go on input records. Safe to run again.
"""

import frappe

from timetable_app.school_scope import OLD_READ_ONLY_ROLES, READ_ONLY_ROLE, SCHOOL_ROLES
from timetable_app.setup import ensure_roles

VIEWER = "Timetable Viewer"
VIEWER_KEEPS = {"TT Campus", "TT Plan", "TT Version", "TT Entry"}  # what a timetable screen needs
SETTINGS_ROLES = {"System Manager", "Timetable Super Admin", "Timetable Admin"}
RIGHTS = ("read", "write", "create", "delete", "submit", "cancel", "amend", "report", "export", "import", "print",
		  "email", "share", "select")  # fmt: skip


def execute():
	ensure_roles()  # after_migrate creates them too, but it runs after patches
	_merge_read_only_roles()
	_custom_rules()


def _merge_read_only_roles():
	old = [r for r in OLD_READ_ONLY_ROLES if frappe.db.exists("Role", r)]
	if not old:
		return
	for user in frappe.get_all("Has Role", filters={"role": ("in", old), "parenttype": "User"}, pluck="parent", distinct=True):
		if user == "Guest" or not frappe.db.exists("User", user):
			continue
		doc = frappe.get_doc("User", user)
		doc.flags.ignore_permissions = True  # system migration: the same people keep the same (read-only) access
		doc.add_roles(READ_ONLY_ROLE, VIEWER)
	for t in frappe.get_all("TT Role School", filters={"role": ("in", old)}, fields=["name", "user", "school"]):
		if frappe.db.exists("TT Role School", {"user": t.user, "role": READ_ONLY_ROLE, "school": t.school}):
			frappe.delete_doc("TT Role School", t.name, ignore_permissions=True, force=True)
		else:
			frappe.db.set_value("TT Role School", t.name, "role", READ_ONLY_ROLE, update_modified=False)
	for name, parent in frappe.get_all("Custom DocPerm", filters={"role": ("in", old)}, fields=["name", "parent"], as_list=True):
		frappe.delete_doc("Custom DocPerm", name, ignore_permissions=True, force=True)
		frappe.clear_cache(doctype=parent)
	frappe.db.delete("Has Role", {"role": ("in", old)})
	frappe.db.delete("DocPerm", {"role": ("in", old)})  # none after model sync; left over only if a file was not synced
	for role in old:
		frappe.delete_doc("Role", role, ignore_permissions=True, force=True)  # system migration


def _custom_rules():
	for doctype in sorted(set(frappe.get_all("Custom DocPerm", filters={"parent": ("like", "TT %")}, pluck="parent"))):
		if doctype == "TT Settings":
			for name in frappe.get_all("Custom DocPerm", filters={"parent": doctype, "role": ("not in", list(SETTINGS_ROLES))}, pluck="name"):
				frappe.delete_doc("Custom DocPerm", name, ignore_permissions=True, force=True)
			frappe.clear_cache(doctype=doctype)
			continue
		for role in SCHOOL_ROLES:
			if frappe.db.exists("Custom DocPerm", {"parent": doctype, "role": role, "permlevel": 0}):
				continue
			shipped = frappe.db.get_value("DocPerm", {"parent": doctype, "role": role, "permlevel": 0}, RIGHTS, as_dict=True)
			if shipped and any(shipped.values()):
				frappe.get_doc({"doctype": "Custom DocPerm", "parent": doctype, "parenttype": "DocType", "parentfield": "permissions",
								"role": role, "permlevel": 0, **{r: 1 for r in RIGHTS if shipped.get(r)}}).insert(ignore_permissions=True)  # fmt: skip
		if doctype not in VIEWER_KEEPS:
			for name in frappe.get_all("Custom DocPerm", filters={"parent": doctype, "role": VIEWER}, pluck="name"):
				frappe.delete_doc("Custom DocPerm", name, ignore_permissions=True, force=True)
		frappe.clear_cache(doctype=doctype)
