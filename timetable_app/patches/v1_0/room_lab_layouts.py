"""Rooms now have two layouts: Room layout (``layouts``, for classrooms) and Lab layout (``lab_layouts``, for labs).

A lab's single old layout was its lab layout, so it moves to ``lab_layouts``. Only labs with a layout and no lab
layout yet, in a semester plan's rooms (TT Room) and the campus Master Data (TT Room Master). Safe to run again.
"""

import frappe


def execute():
	for doctype in ("TT Room", "TT Room Master"):
		for r in frappe.get_all(
			doctype,
			filters={"room_type": "LAB", "layouts": ["is", "set"], "lab_layouts": ["is", "not set"]},
			fields=["name", "layouts"],
			limit_page_length=0,
		):
			frappe.db.set_value(doctype, r.name, {"lab_layouts": r.layouts, "layouts": ""}, update_modified=False)
