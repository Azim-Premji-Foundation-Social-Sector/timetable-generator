"""School-scoped editing: school-role holders view every school but change only their own school's records.

Who is limited: a person holding a school role (PO_RW / PC_RW / PO_PC_RO) and no programme-office role. Each
person is tagged, per school role, with the schools they work on (TT Role School, set in Settings > Roles &
Permissions > Users). They may create, change or delete a school-tagged record only when it belongs to a school
tagged to one of their _RW roles. A school-role holder with no school tagged can view but not change.
Programme-office users (Timetable Super Admin, Timetable Admin, System Manager) and people without school roles are not
limited; for them, and for shared records (rooms, terms, plan settings, versions, master rooms and slots) the role
permission table alone decides.

Which school a record belongs to:
  TT Section, TT Programme             -> its school field
  TT Category                          -> the schools of the plan's sections that use the category (none if unused)
  TT Meeting                           -> the schools of its programmes
  TT Faculty                           -> the schools of its programmes (any one of them is enough)
  TT Programme Master, TT Cohort,
  TT Faculty Master                    -> the school_code of its School link
A new programme or faculty member with no school takes one from its Meeting ID, else the school user's own school.

Enforced in doc_events (validate, on_trash) so it holds for the app, Desk and the REST API alike, and the person
gets a message naming the schools.
"""

from __future__ import annotations

import frappe
from frappe import _

from timetable_app.engine.scenario_builder import split_list

# Hardcoded on purpose: the programme office edits every school; this boundary is what the permission table cannot express.
# A Timetable Admin is limited to their campuses by a TT Campus User Permission (permissions.py), not by school.
PROGRAMME_OFFICE_ROLES = {"System Manager", "Timetable Super Admin", "Timetable Admin"}
UNSCOPED_ROLES = PROGRAMME_OFFICE_ROLES
# the three school roles: {role: (group, group label, access label)}; which schools comes from TT Role School.
# PO and PC each have an edit role (their group decides who verifies whose changes, maker_checker.py); viewing is one
# shared read-only role (APU feedback, 2026-12-21: PO_RO and PC_RO became PO_PC_RO).
READ_ONLY_ROLE = "PO_PC_RO"
SCHOOL_ROLES = {
	"PO_RW": ("PO", "Programme Office", "Read-write"),
	"PC_RW": ("PC", "Programme Coordinator", "Read-write"),
	READ_ONLY_ROLE: ("PO_PC", "PO & PC", "Read-only"),
}
OLD_READ_ONLY_ROLES = ("PO_RO", "PC_RO")
SCOPED_DOCTYPES = (
	"TT Section", "TT Programme", "TT Category", "TT Meeting", "TT Faculty", "TT Programme Master", "TT Cohort", "TT Faculty Master",
)  # fmt: skip


def role_schools(user: str | None = None) -> dict[str, set[str]]:
	"""{school role: school codes tagged to it} for the school roles this user holds (an empty set: none tagged)."""
	user = user or frappe.session.user
	held = set(frappe.get_roles(user)) & set(SCHOOL_ROLES)
	out: dict[str, set[str]] = {r: set() for r in held}
	if not held:
		return out
	# internal lookup for the permission rule itself, so no permission filter
	tags = frappe.get_all(
		"TT Role School", filters={"user": user, "role": ("in", list(held))}, fields=["role", "school"]
	)
	codes = dict(
		frappe.get_all(
			"TT School",
			filters={"name": ("in", [t.school for t in tags] or [""])},
			fields=["name", "school_code"],
			as_list=True,
		)
	)
	for t in tags:
		code = (codes.get(t.school) or "").strip().upper()
		if code:
			out[t.role].add(code)
	return out


def school_access(user: str | None = None) -> dict | None:
	"""None when the user is not school-limited, else {"view": [...], "edit": [...]} school codes tagged to their roles."""
	user = user or frappe.session.user
	if user == "Administrator" or set(frappe.get_roles(user)) & UNSCOPED_ROLES:
		return None
	tagged = role_schools(user)
	if not tagged:
		return None
	view = set().union(*tagged.values())
	edit = set().union(*(codes for role, codes in tagged.items() if role.endswith("_RW")))
	return {"view": sorted(view), "edit": sorted(edit)}


def _programme_schools(plan: str, programme_ids: list[str]) -> set[str]:
	if not plan or not programme_ids:
		return set()
	rows = frappe.get_all(
		"TT Programme", filters={"plan": plan, "meeting_id": ("in", programme_ids)}, pluck="school"
	)
	return {(s or "").strip().upper() for s in rows} - {""}


def record_schools(doctype: str, values) -> tuple[set[str], bool]:
	"""(schools, any_of) for a record. any_of: one matching school is enough (faculty teach across schools)."""
	get = values.get
	if doctype in ("TT Section", "TT Programme"):
		return {(get("school") or "").strip().upper()} - {""}, False
	if doctype in ("TT Programme Master", "TT Cohort", "TT Faculty Master"):
		code = frappe.db.get_value("TT School", get("school"), "school_code") if get("school") else None
		return {(code or "").strip().upper()} - {""}, False
	if doctype == "TT Category":
		if not get("category_id"):
			return set(), False
		rows = frappe.get_all(
			"TT Section",
			filters={"plan": get("plan"), "category": get("category_id")},
			pluck="school",
			distinct=True,
		)
		return {(s or "").strip().upper() for s in rows} - {""}, False
	if doctype == "TT Meeting":
		return _programme_schools(get("plan"), split_list(get("meeting_id"))), False
	if doctype == "TT Faculty":
		return _programme_schools(get("plan"), split_list(get("program_ids"))), True
	return set(), False


def _allowed(doctype: str, values, edit: set[str]) -> bool:
	schools, any_of = record_schools(doctype, values)
	if doctype == "TT Category" and not schools:
		return True  # not used by any course yet: any school may set it up; it is checked again once courses use it
	if not schools:
		return False  # no school: only the programme office may change it
	return bool(schools & edit) if any_of else schools <= edit


def _deny(doctype: str, values, access: dict, action: str):
	schools, _any = record_schools(doctype, values)
	theirs = ", ".join(sorted(schools)) or _("no school")
	mine = ", ".join(access["edit"]) or _("none")
	frappe.throw(
		_("You can only {0} records of your own school. This {1} belongs to {2}; you can edit: {3}.").format(
			action, _(doctype.removeprefix("TT ")), theirs, mine
		),
		frappe.PermissionError,
		title=_("Not your school"),
	)


# The forms and the faculty upload no longer ask for a school (APU feedback). A record with none takes it from its
# Meeting ID (_school_from_meeting_ids), for everyone; failing that, a school user's own school is filled in
# (_fill_school). {doctype: True if the field links TT School, False if it holds the school code}
SCHOOL_FIELD = {"TT Programme Master": True, "TT Faculty Master": True, "TT Programme": False}


def _school_from_meeting_ids(doc, prefer: set[str]):
	"""A faculty member takes the school of their Meeting IDs' programmes (one the user edits first, then the first
	Meeting ID's); a plan programme takes the school of the campus programme with its Meeting ID."""
	if doc.get("school"):
		return
	# internal lookups of Master Data schools, to tag the record itself; no permission filter
	if doc.doctype == "TT Faculty Master":
		ids = split_list(doc.get("meeting_ids"), upper=True)
		if not ids or not doc.get("campus"):
			return
		rows = frappe.get_all(
			"TT Programme Master",
			filters={"campus": doc.campus, "meeting_id": ("in", ids), "school": ("is", "set")},
			fields=["meeting_id", "school"],
		)
		by_id = {(r.meeting_id or "").upper(): r.school for r in rows}
		schools = [by_id[i] for i in ids if i in by_id]
		if not schools:
			return
		if prefer:
			codes = dict(
				frappe.get_all("TT School", filters={"name": ("in", schools)}, fields=["name", "school_code"], as_list=True)
			)
			schools = [s for s in schools if (codes.get(s) or "").upper() in prefer] or schools
		doc.school = schools[0]
	elif doc.doctype == "TT Programme" and doc.get("meeting_id") and doc.get("plan"):
		campus = frappe.db.get_value("TT Plan", doc.plan, "campus")
		school = campus and frappe.db.get_value(
			"TT Programme Master", {"campus": campus, "meeting_id": doc.meeting_id}, "school"
		)
		if school:
			doc.school = frappe.db.get_value("TT School", school, "school_code")


def _fill_school(doc, edit: set[str]):
	if doc.doctype not in SCHOOL_FIELD or doc.get("school") or not edit:
		return
	if len(edit) > 1:
		frappe.throw(
			(
				_("You edit more than one school ({0}). Give this faculty member a Meeting ID of your school, or choose the School.")
				if doc.doctype == "TT Faculty Master"
				else _("You edit more than one school ({0}). Choose the School for this {1}.")
			).format(", ".join(sorted(edit)), _(doc.doctype.removeprefix("TT "))),
			title=_("Choose a school"),
		)
	(code,) = edit
	if SCHOOL_FIELD[doc.doctype]:
		# internal lookup of the user's own tagged school
		doc.school = frappe.db.get_value("TT School", {"school_code": code, "campus": doc.get("campus")}, "name")
	else:
		doc.school = code


def validate(doc, method=None):
	if doc.doctype not in SCOPED_DOCTYPES or doc.flags.tt_system or frappe.flags.in_install or frappe.flags.in_migrate:
		return
	access = school_access()
	if doc.doctype in SCHOOL_FIELD:
		_school_from_meeting_ids(doc, set(access["edit"]) if access else set())
	if access is None:
		return
	edit = set(access["edit"])
	if doc.is_new():
		_fill_school(doc, edit)
	before = None if doc.is_new() else doc.get_doc_before_save()
	if before is not None and not _allowed(doc.doctype, before, edit):
		_deny(doc.doctype, before, access, _("change"))
	if not _allowed(doc.doctype, doc, edit):
		_deny(doc.doctype, doc, access, _("create") if doc.is_new() else _("change"))


def on_trash(doc, method=None):
	if doc.doctype not in SCOPED_DOCTYPES:
		return
	access = school_access()
	if access is not None and not _allowed(doc.doctype, doc, set(access["edit"])):
		_deny(doc.doctype, doc, access, _("delete"))
