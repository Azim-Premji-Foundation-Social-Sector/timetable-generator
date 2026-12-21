"""A room keeps only the layout that matches its type: Room layout for a classroom, Lab layout for a lab.

A room switched between Classroom and Lab kept the other layout in a field the form hides. For a lab with no Lab
layout, that hidden value was used as its lab layout, so it moves to Lab layout (where it can now be seen and changed);
any other hidden value is cleared. TT Room and TT Room Master. Safe to run again.
"""

import frappe


def execute():
	for doctype in ("TT Room", "TT Room Master"):
		for r in frappe.get_all(
			doctype,
			filters={"room_type": "LAB", "layouts": ["is", "set"]},
			fields=["name", "layouts", "lab_layouts"],
			limit_page_length=0,
		):
			frappe.db.set_value(
				doctype, r.name, {"lab_layouts": r.lab_layouts or r.layouts, "layouts": ""}, update_modified=False
			)
		for name in frappe.get_all(
			doctype, filters={"room_type": "CLASSROOM", "lab_layouts": ["is", "set"]}, pluck="name", limit_page_length=0
		):
			frappe.db.set_value(doctype, name, "lab_layouts", "", update_modified=False)
