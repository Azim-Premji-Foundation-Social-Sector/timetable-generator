"""Master data shared by every timetable cycle of a campus: schools, programmes, cohorts, rooms, faculty, slots."""

from __future__ import annotations

import frappe
from frappe import _

from timetable_app.api.common import check_plan, split_list

# list key -> DocType, in the order the Master Data screen shows them
MASTER_DOCTYPES = {
	"schools": "TT School",
	"programmes": "TT Programme Master",
	"cohorts": "TT Cohort",
	"rooms": "TT Room Master",
	"faculty": "TT Faculty Master",
}
# TT Time Slot is no longer a Master Data list: slots are kept in each semester plan (Semester plan setup) and a new
# plan starts from the campus's latest plan. Stored Time Slots stay as a fallback and are deleted with the campus.


def _check_campus(campus: str):
	if not campus or not frappe.db.exists("TT Campus", campus):
		frappe.throw(_("Campus {0} not found.").format(campus), frappe.DoesNotExistError)
	if not frappe.has_permission("TT Campus", "read", campus):
		frappe.throw(_("You do not have permission to view campus {0}.").format(campus), frappe.PermissionError)


@frappe.whitelist(methods=["GET"])
def get_summary(campus: str | None = None) -> dict:
	"""Campuses the user can see, and record counts per master list for one campus."""
	campuses = frappe.get_list("TT Campus", pluck="name", order_by="name asc", limit_page_length=0)
	counts = {}
	if campus:
		_check_campus(campus)
		for key, dt in MASTER_DOCTYPES.items():
			# lists the person may not read (a Timetable Viewer sees timetables only) are left out of the counts
			if frappe.has_permission(dt, "read"):
				counts[key] = len(frappe.get_list(dt, filters={"campus": campus}, pluck="name", limit_page_length=0))
	return {
		"campuses": campuses,
		"counts": counts,
		"can_edit": {key: bool(frappe.has_permission(dt, "create")) for key, dt in MASTER_DOCTYPES.items()},
		"can_add_campus": bool(frappe.has_permission("TT Campus", "create")),
		"can_delete_campus": bool(campus and frappe.has_permission("TT Campus", "delete", campus)),
	}


@frappe.whitelist(methods=["POST"])
def copy_from_plan(plan: str, campus: str) -> dict:
	"""Fill the campus master lists from a plan's data. Records that already exist are left as they are."""
	check_plan(plan)
	_check_campus(campus)
	for dt in MASTER_DOCTYPES.values():
		if not frappe.has_permission(dt, "create"):
			frappe.throw(_("You do not have permission to add {0} records.").format(dt), frappe.PermissionError)

	created = dict.fromkeys(MASTER_DOCTYPES, 0)
	existing = dict.fromkeys(MASTER_DOCTYPES, 0)

	def add(key: str, code_field: str, values: dict) -> str | None:
		dt = MASTER_DOCTYPES[key]
		found = frappe.db.get_value(dt, {"campus": campus, code_field: values[code_field]}, "name")
		if found:
			existing[key] += 1
			return found
		doc = frappe.get_doc({"doctype": dt, "campus": campus, **values}).insert()
		created[key] += 1
		return doc.name

	def get(dt, fields):
		return frappe.get_list(dt, filters={"plan": plan}, fields=fields, limit_page_length=0)

	programmes = get("TT Programme", ["meeting_id", "program_name", "school"])
	sections = get("TT Section", ["school", "required_cohorts", "optional_cohorts"])

	schools = {}
	for code in sorted({(r.school or "").strip().upper() for r in [*programmes, *sections]} - {""}):
		schools[code] = add("schools", "school_code", {"school_code": code, "school_name": code})
	for p in programmes:
		add("programmes", "meeting_id", {"meeting_id": p.meeting_id.upper(), "program_name": p.program_name,
										 "school": schools.get((p.school or "").strip().upper())})  # fmt: skip
	cohorts = set()
	for s in sections:
		cohorts.update(split_list(s.required_cohorts or "", upper=True))
		cohorts.update(split_list(s.optional_cohorts or "", upper=True))
	for c in sorted(cohorts - {"ALL"}):
		add("cohorts", "cohort_id", {"cohort_id": c})
	for r in get("TT Room", ["room_id", "room_name", "building", "room_type", "capacity", "lab_type", "layouts", "lab_layouts"]):
		add("rooms", "room_id", {k: r[k] for k in ("room_id", "room_name", "building", "room_type", "capacity", "lab_type", "layouts", "lab_layouts")})
	skipped = []
	for f in get("TT Faculty", ["faculty_id", "faculty_name", "user", "program_ids"]):
		fid = (f.faculty_id or "").strip().lower()
		# Faculty Master holds real email addresses: placeholders such as "new hire (media)@..." are left out and listed
		if not frappe.utils.validate_email_address(fid):
			skipped.append(fid)
			continue
		add("faculty", "faculty_id", {"faculty_id": fid, "faculty_name": f.faculty_name, "user": f.user, "meeting_ids": f.program_ids})
	return {"created": created, "existing": existing, "skipped_faculty": sorted(set(skipped))}


# children before the records they link to (cohort -> programme -> school, faculty -> school)
_DELETE_ORDER = ("TT Cohort", "TT Faculty Master", "TT Programme Master", "TT School", "TT Room Master", "TT Time Slot")


@frappe.whitelist(methods=["POST"])
def delete_campus(campus: str) -> dict:
	"""Delete a campus and its Master Data. Refused while the campus has terms or people limited to it."""
	_check_campus(campus)
	frappe.get_doc("TT Campus", campus).check_permission("delete")
	# counted for every user, not only the ones this user can see: a hidden term still blocks the delete
	terms = frappe.db.count("TT Plan", {"campus": campus})
	if terms:
		frappe.throw(
			_("{0} has {1} semester plan(s). Delete or move them first, then delete the campus.").format(campus, terms),
			frappe.LinkExistsError,
		)
	people = frappe.db.count("User Permission", {"allow": "TT Campus", "for_value": campus})
	if people:
		# removing the restriction would give these people every campus, so they are changed by hand
		frappe.throw(
			_("{0} person(s) are limited to {1}. Change their campus access in Settings → Roles first.").format(people, campus),
			frappe.LinkExistsError,
		)
	deleted = {}
	for dt in _DELETE_ORDER:
		names = frappe.get_all(dt, filters={"campus": campus}, pluck="name")
		if names and not frappe.has_permission(dt, "delete"):
			frappe.throw(_("You do not have permission to delete {0} records.").format(_(dt)), frappe.PermissionError)
		for name in names:
			frappe.delete_doc(dt, name)
		deleted[dt] = len(names)
	frappe.delete_doc("TT Campus", campus)
	return {"campus": campus, "deleted": deleted}
