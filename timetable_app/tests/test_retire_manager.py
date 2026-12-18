"""Patch retire_timetable_manager: holders move to Super Admin, customised rights move, the role goes.

cd <bench>/sites
TT_TEST_SITE=timetable.local ../env/bin/python -m unittest timetable_app.tests.test_retire_manager
"""

import unittest

import frappe

from timetable_app.tests.test_integration import _connect

OLD = "Timetable Manager"


class RetireManager(unittest.TestCase):
	@classmethod
	def setUpClass(cls):
		cls._own_connection = _connect()

	@classmethod
	def tearDownClass(cls):
		if cls._own_connection:
			frappe.destroy()

	def setUp(self):
		frappe.set_user("Administrator")
		if not frappe.db.exists("Role", OLD):  # a site from before the patch
			frappe.get_doc({"doctype": "Role", "role_name": OLD, "desk_access": 1}).insert()
		self.user = frappe.get_doc(
			{
				"doctype": "User",
				"email": f"office-{frappe.generate_hash(length=6)}@example.com",
				"first_name": "Office",
				"send_welcome_email": 0,
			}
		).insert()
		self.user.add_roles(OLD)
		# customised rights on two DocTypes: one Admin may change, one app-wide (read-only for Admin)
		for dt in ("TT Holiday", "TT Settings"):
			frappe.db.delete(
				"Custom DocPerm",
				{"parent": dt, "role": ("in", [OLD, "Timetable Super Admin", "Timetable Admin"])},
			)
			frappe.get_doc(
				{
					"doctype": "Custom DocPerm",
					"parent": dt,
					"role": OLD,
					"permlevel": 0,
					"read": 1,
					"write": 1,
					"create": 1,
				}
			).insert()

	def tearDown(self):
		frappe.set_user("Administrator")
		frappe.db.rollback()
		frappe.clear_cache()

	def _rights(self, dt, role):
		return frappe.db.get_value(
			"Custom DocPerm", {"parent": dt, "role": role, "permlevel": 0}, ["read", "write", "create"]
		)

	def test_moves_people_and_rights_then_removes_role(self):
		from timetable_app.patches.v1_0 import retire_timetable_manager

		retire_timetable_manager.execute()
		retire_timetable_manager.execute()  # safe to run again

		self.assertFalse(frappe.db.exists("Role", OLD))
		self.assertFalse(frappe.db.exists("Has Role", {"role": OLD}))
		self.assertFalse(frappe.db.exists("Custom DocPerm", {"role": OLD}))
		self.assertTrue(
			{"Timetable Super Admin", "Timetable Viewer"} <= set(frappe.get_roles(self.user.name))
		)
		self.assertEqual(self._rights("TT Holiday", "Timetable Super Admin"), (1, 1, 1))
		self.assertEqual(self._rights("TT Holiday", "Timetable Admin"), (1, 1, 1))
		self.assertEqual(self._rights("TT Settings", "Timetable Super Admin"), (1, 1, 1))
		self.assertEqual(self._rights("TT Settings", "Timetable Admin"), (1, 0, 0))  # app-wide: read only


if __name__ == "__main__":
	unittest.main()
