"""Install / migrate hooks."""

import frappe

from timetable_app.school_scope import SCHOOL_ROLES

ROLES = {
	# shown on Users & access; the Super Admin and Admin wording is APU's
	"Timetable Super Admin": "Admin access to every campus",
	"Timetable Admin": "Admin access to their campus",
	"Timetable Approver": "Reviews and approves timetable versions.",
	"Timetable Viewer": "Can sign in and view timetables on their campus.",
	# school roles: which schools each holder works on is tagged per person (TT Role School)
	**{role: f"{group} · {access}" for role, (_g, group, access) in SCHOOL_ROLES.items()},
}


def ensure_roles():
	for role in ROLES:
		if not frappe.db.exists("Role", role):
			frappe.get_doc({"doctype": "Role", "role_name": role, "desk_access": 1}).insert(
				ignore_permissions=True
			)


def after_install():
	ensure_roles()
	# the installing administrator can use the app straight away
	if frappe.db.exists("User", "Administrator"):
		frappe.get_doc("User", "Administrator").add_roles("Timetable Super Admin", "Timetable Approver")


def after_migrate():
	ensure_roles()
