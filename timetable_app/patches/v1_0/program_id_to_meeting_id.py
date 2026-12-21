"""The Programme / Meeting Slots field ``program_id`` is now ``meeting_id`` (APU: "Meeting ID", as on the Course Plan).

Copies the old column into the new one where the new one is still empty, and moves saved list/report settings and
property setters to the new name. Model sync keeps the old ``program_id`` column, so this can run after it, and
running it again changes nothing (rows already filled are skipped).
"""

import frappe
from frappe.model.utils.rename_field import (
	update_property_setters,
	update_reports,
	update_user_settings,
	update_users_report_view_settings,
)

DOCTYPES = ("TT Programme Master", "TT Programme", "TT Meeting")


def execute():
	for doctype in DOCTYPES:
		if not frappe.db.has_column(doctype, "program_id") or not frappe.db.has_column(doctype, "meeting_id"):
			continue
		table = frappe.qb.DocType(doctype)
		(
			frappe.qb.update(table)
			.set(table.meeting_id, table.program_id)
			.where((table.meeting_id.isnull()) | (table.meeting_id == ""))
			.where(table.program_id.isnotnull())
		).run()
		update_reports(doctype, "program_id", "meeting_id")
		update_users_report_view_settings(doctype, "program_id", "meeting_id")
		update_property_setters(doctype, "program_id", "meeting_id")
		update_user_settings(doctype, "program_id", "meeting_id")
