"""Roles & Permissions: which roles are listed, rights with their dependencies, members, staff users, removal.

    cd <bench>/sites
    TT_TEST_SITE=timetable.local ../env/bin/python -m unittest timetable_app.tests.test_roles
"""

import unittest

import frappe

from timetable_app.tests.test_integration import _connect


class RolesAndPermissions(unittest.TestCase):
	@classmethod
	def setUpClass(cls):
		cls._own_connection = _connect()
		frappe.set_user("Administrator")

	@classmethod
	def tearDownClass(cls):
		if cls._own_connection:
			frappe.destroy()

	def setUp(self):
		self.code = f"ZT{frappe.generate_hash(length=4).upper()}"
		campus = f"_TT Campus {frappe.generate_hash(length=6)}"
		frappe.get_doc({"doctype": "TT Campus", "campus_name": campus}).insert()
		self.campus = campus
		self.school = frappe.get_doc({"doctype": "TT School", "campus": campus, "school_code": self.code, "school_name": "Test School"}).insert().name
		self.code2 = f"{self.code}B"
		self.school2 = frappe.get_doc({"doctype": "TT School", "campus": campus, "school_code": self.code2, "school_name": "Other"}).insert().name
		self.user = self._user(f"{self.code.lower()}@example.com")

	def tearDown(self):
		frappe.set_user("Administrator")
		frappe.db.rollback()
		frappe.clear_cache(doctype="TT Room")

	def _user(self, email):
		return frappe.get_doc({"doctype": "User", "email": email, "first_name": "Test", "send_welcome_email": 0}).insert().name

	def rights(self, role, doctype="TT Room"):
		from timetable_app.api import roles

		return next(d for d in roles.get_role_permissions(role) if d["doctype"] == doctype)

	def test_roles_listed(self):
		from timetable_app.api import roles

		data = roles.get_roles()
		listed = {r["role"]: r for r in data["roles"]}
		self.assertTrue(listed["Timetable Super Admin"]["locked"])
		self.assertNotIn("Timetable Manager", listed)  # retired: Super Admin / Admin are the programme office
		self.assertEqual(listed["PC_RW"]["kind"], "school")
		self.assertTrue(listed["PC_RW"]["locked"])
		self.assertEqual(listed["Timetable Super Admin"]["description"], "Admin access to every campus")
		self.assertEqual(listed["Timetable Admin"]["description"], "Admin access to their campus")
		self.assertEqual(listed["PC_RW"]["description"], "Programme Coordinator · Read-write: can change records of their schools")
		self.assertTrue(listed["Timetable Viewer"]["description"])
		self.assertNotIn("System Manager", listed)  # never edited here
		self.assertIn(self.school, [s["name"] for s in data["schools"]])
		self.assertNotIn("TT Role School", [d["doctype"] for d in roles.get_role_permissions("PO_RW")])

	def test_rights_follow_their_dependencies(self):
		from timetable_app.api import roles

		role = roles.create_role(f"ZT Tester {self.code}")
		self.assertEqual(self.rights(role)["rights"]["read"], 0)
		r = roles.set_permission(role, "TT Room", "create", 1)  # create needs read and write
		self.assertEqual((r["read"], r["write"], r["create"], r["delete"]), (1, 1, 1, 0))
		self.assertTrue(self.rights(role)["customised"])
		r = roles.set_permission(role, "TT Room", "read", 0)  # everything needs read
		self.assertEqual((r["read"], r["write"], r["create"]), (0, 0, 0))
		with self.assertRaises(frappe.ValidationError):  # TT Room is not submittable
			roles.set_permission(role, "TT Room", "submit", 1)
		with self.assertRaises(frappe.ValidationError):
			roles.set_permission(role, "User", "read", 1)  # not a Timetable DocType

	def test_turn_off_standard_right_and_reset(self):
		from timetable_app.api import roles

		self.assertEqual(self.rights("PO_PC_RO")["rights"]["read"], 1)  # shipped in the DocType
		roles.set_permission("PO_PC_RO", "TT Room", "read", 0)
		self.assertEqual(self.rights("PO_PC_RO")["rights"]["read"], 0)
		self.assertEqual(self.rights("Timetable Super Admin")["rights"]["write"], 1)  # other roles keep theirs
		roles.reset_doctype("TT Room")
		r = self.rights("PO_PC_RO")
		self.assertEqual((r["rights"]["read"], r["customised"]), (1, False))

	def test_members_and_staff_users(self):
		from timetable_app.api import roles

		role = "PO_RW"
		roles.add_member(role, self.user)
		self.assertTrue({role, "Timetable Viewer"} <= set(frappe.get_roles(self.user)))  # school roles also get Viewer
		mine = lambda: [(u.name, u.schools) for u in roles.get_role_users(role) if u.name == self.user]  # noqa: E731
		self.assertEqual(mine(), [(self.user, [])])  # others on the site may hold the role too
		roles.remove_member(role, self.user)
		self.assertNotIn(role, frappe.get_roles(self.user))
		with self.assertRaises(frappe.ValidationError):
			roles.add_member("System Manager", self.user)

		new = roles.create_staff_user(f"new.{self.code.lower()}@example.com", "New", role=role, send_welcome_email=0, schools=[self.school])
		self.assertIn(role, frappe.get_roles(new))
		self.assertEqual(next(u.schools for u in roles.get_role_users(role) if u.name == new), [self.school])
		with self.assertRaises(frappe.ValidationError):
			roles.create_staff_user(new, "Again")
		with self.assertRaises(frappe.ValidationError):  # schools only go with a school role
			roles.create_staff_user(f"x.{self.code.lower()}@example.com", "X", role="Timetable Viewer", send_welcome_email=0, schools=[self.school])

	def test_account_without_a_role_can_be_found(self):
		from timetable_app.api import roles

		email = f"norole.{self.code.lower()}@example.com"
		new = roles.create_staff_user(email, "New", send_welcome_email=0)
		row = next(p for p in roles.get_people() if p["name"] == new)
		self.assertEqual([r["role"] for r in row["roles"]], ["Timetable Viewer"])
		self.assertEqual(frappe.db.get_value("User", new, "user_type"), "System User")

		# all access removed: still listed, without roles, and Add people finds the account too
		row = roles.save_person_access(new, roles=[], campuses=[])
		self.assertEqual((row["name"], row["roles"], row["campuses"]), (new, [], []))
		self.assertIn(new, [p["name"] for p in roles.get_people()])
		frappe.get_doc("User", self.user).add_roles("Website Manager")  # another app's user: not ours to list
		self.assertNotIn(self.user, [p["name"] for p in roles.get_people()])
		self.assertIn(new, [u.name for u in roles.search_users(email)])
		with self.assertRaisesRegex(frappe.ValidationError, "use Add people"):
			roles.create_staff_user(email, "New", send_welcome_email=0)
		roles.save_person_access(new, roles=[{"role": "Timetable Viewer"}], campuses=[])
		self.assertIn(new, [p["name"] for p in roles.get_people()])

		frappe.db.set_value("User", new, "enabled", 0)
		with self.assertRaisesRegex(frappe.ValidationError, "disabled"):
			roles.create_staff_user(email, "New", send_welcome_email=0)

	def test_first_password(self):
		from frappe.utils.password import check_password

		from timetable_app.api import roles

		email = f"pw.{self.code.lower()}@example.com"
		frappe.db.set_single_value("System Settings", {"enable_password_policy": 1, "minimum_password_score": 2})
		in_test, frappe.in_test = frappe.in_test, False  # Frappe skips its password policy in tests
		try:
			for bad in ("password", "   "):
				with self.assertRaises(frappe.ValidationError):
					roles.create_staff_user(email, "New", send_welcome_email=0, password=bad)
			self.assertFalse(frappe.db.exists("User", {"email": email}))
			new = roles.create_staff_user(email, "New", send_welcome_email=0, password="Violet-Kettle-Orbit-93")
		finally:
			frappe.in_test = in_test
		self.assertEqual(check_password(new, "Violet-Kettle-Orbit-93"), new)
		self.assertFalse(frappe.db.get_value("User", new, "new_password"))  # only the hash is kept, in __Auth

	def test_set_password_for_existing_person(self):
		from frappe.utils.password import check_password, update_password

		from timetable_app.api import roles

		update_password(self.user, "Old-Lantern-Harbor-41")
		frappe.db.set_single_value("System Settings", {"enable_password_policy": 1, "minimum_password_score": 2})
		in_test, frappe.in_test = frappe.in_test, False  # Frappe skips its password policy in tests
		try:
			for bad in ("password", "   ", "", "Violet-Kettle-Orbit-93" * 30):
				with self.assertRaises(frappe.ValidationError):
					roles.set_user_password(self.user, bad)
			self.assertEqual(check_password(self.user, "Old-Lantern-Harbor-41"), self.user)  # unchanged
			roles.set_user_password(self.user, "Violet-Kettle-Orbit-93")
		finally:
			frappe.in_test = in_test
		self.assertEqual(check_password(self.user, "Violet-Kettle-Orbit-93"), self.user)
		with self.assertRaises(frappe.AuthenticationError):
			check_password(self.user, "Old-Lantern-Harbor-41")
		with self.assertRaises(frappe.ValidationError):
			roles.set_user_password("Administrator", "Violet-Kettle-Orbit-93")
		frappe.db.set_value("User", self.user, "enabled", 0)
		with self.assertRaises(frappe.ValidationError):
			roles.set_user_password(self.user, "Violet-Kettle-Orbit-93")

	def test_tag_schools(self):
		from timetable_app.api import roles
		from timetable_app.school_scope import school_access

		roles.add_member("PO_RW", self.user)
		roles.add_member("PO_PC_RO", self.user)
		self.assertEqual(school_access(self.user), {"view": [], "edit": []})  # nothing tagged: view only
		self.assertEqual(roles.set_user_schools("PO_RW", self.user, [self.school]), [self.school])
		self.assertEqual(roles.set_user_schools("PO_PC_RO", self.user, [self.school2]), [self.school2])
		self.assertEqual(school_access(self.user), {"view": sorted([self.code, self.code2]), "edit": [self.code]})
		roles.set_user_schools("PO_RW", self.user, [])
		self.assertEqual(school_access(self.user)["edit"], [])
		with self.assertRaises(frappe.ValidationError):  # not a school role
			roles.set_user_schools("Timetable Viewer", self.user, [self.school])
		with self.assertRaises(frappe.ValidationError):  # does not hold the role
			roles.set_user_schools("PC_RW", self.user, [self.school])
		with self.assertRaises(frappe.ValidationError):
			roles.set_user_schools("PO_PC_RO", self.user, ["no-such-school"])
		roles.remove_member("PO_PC_RO", self.user)  # their tags go with the role
		self.assertFalse(frappe.db.exists("TT Role School", {"user": self.user, "role": "PO_PC_RO"}))

	def test_people_and_add_access(self):
		from timetable_app.api import roles

		other = f"_TT Campus {frappe.generate_hash(length=6)}"
		frappe.get_doc({"doctype": "TT Campus", "campus_name": other}).insert()
		far = frappe.get_doc({"doctype": "TT School", "campus": other, "school_code": self.code, "school_name": "Far"}).insert().name

		roles.add_access(self.user, "PO_RW", campuses=[self.campus], schools=[self.school])
		with self.assertRaises(frappe.ValidationError):  # school on a campus they cannot see
			roles.add_access(self.user, "PO_PC_RO", schools=[far])
		roles.add_access(self.user, "Timetable Viewer")  # campuses None: left as they are
		person = next(p for p in roles.get_people() if p["name"] == self.user)
		self.assertEqual(person["campuses"], [self.campus])
		by_role = {r["role"]: r for r in person["roles"]}
		self.assertEqual(by_role["PO_RW"]["schools"], [self.school])
		self.assertTrue(by_role["PO_RW"]["school_role"])
		self.assertFalse(by_role["Timetable Viewer"]["school_role"])
		with self.assertRaises(frappe.ValidationError):  # schools only go with a school role
			roles.add_access(self.user, "Timetable Viewer", schools=[self.school])

		# moving the person to the other campus drops their schools on the first one
		res = roles.set_user_campuses(self.user, [other])
		self.assertEqual(res, {"campuses": [other], "removed_schools": [self.code]})
		self.assertFalse(frappe.db.exists("TT Role School", {"user": self.user}))
		self.assertEqual(roles.set_user_schools("PO_RW", self.user, [far]), [far])
		self.assertEqual(roles.set_user_campuses(self.user, [])["removed_schools"], [])  # all campuses: nothing dropped

	def test_save_person_access(self):
		from timetable_app.api import roles

		row = roles.save_person_access(self.user, roles=[{"role": "PC_RW", "schools": [self.school]}], campuses=[self.campus])
		held = {r["role"]: r["schools"] for r in row["roles"]}
		self.assertEqual(held, {"Timetable Viewer": [], "PC_RW": [self.school]})  # Viewer added so they can sign in
		self.assertEqual(row["campuses"], [self.campus])

		row = roles.save_person_access(self.user, roles=[{"role": "Timetable Viewer"}], campuses=[])
		self.assertEqual([r["role"] for r in row["roles"]], ["Timetable Viewer"])  # others taken away
		self.assertFalse(frappe.db.exists("TT Role School", {"user": self.user}))
		self.assertEqual(row["campuses"], [])
		for bad in ([{"role": "System Manager"}], [{"role": "Timetable Approver"}], [{"role": "Timetable Viewer", "schools": [self.school]}]):
			with self.assertRaises(frappe.ValidationError):
				roles.save_person_access(self.user, roles=bad)

	def test_patch_adds_default_rights_and_keeps_admin_choices(self):
		from frappe.core.page.permission_manager import permission_manager as pm
		from frappe.permissions import setup_custom_perms

		from timetable_app.patches.v1_0 import school_role_default_rights

		def rule(role):
			return frappe.db.get_value("Custom DocPerm", {"parent": "TT Section", "role": role, "permlevel": 0}, ["read", "write", "create", "delete"])

		setup_custom_perms("TT Section")  # as if an admin had customised it
		frappe.db.delete("Custom DocPerm", {"parent": "TT Section", "role": ("in", ["PO_RW", "PC_RW"])})
		pm.add("TT Section", "PO_RW", 0)
		pm.update("TT Section", "PO_RW", 0, "read", 1)  # admin chose read only
		school_role_default_rights.execute()
		self.assertEqual(rule("PC_RW"), (1, 1, 1, 1))  # missing: added
		self.assertEqual(rule("PO_RW"), (1, 0, 0, 0))  # admin choice kept
		school_role_default_rights.execute()  # safe to run again
		self.assertEqual(frappe.db.count("Custom DocPerm", {"parent": "TT Section", "role": "PC_RW"}), 1)
		frappe.clear_cache(doctype="TT Section")

	def test_patch_moves_old_school_roles(self):
		from timetable_app.patches.v1_0 import school_roles_to_tags
		from timetable_app.school_scope import school_access

		old = f"{self.code}_PC_RW"
		frappe.get_doc({"doctype": "Role", "role_name": old, "desk_access": 1}).insert()
		frappe.get_doc("User", self.user).add_roles("Timetable Viewer", old)
		school_roles_to_tags.execute()
		self.assertFalse(frappe.db.exists("Role", old))
		self.assertIn("PC_RW", frappe.get_roles(self.user))
		self.assertEqual(school_access(self.user), {"view": [self.code], "edit": [self.code]})
		school_roles_to_tags.execute()  # safe to run again

	def test_remove_role(self):
		from timetable_app.api import roles

		role = roles.create_role(f"ZT Remove {self.code}")
		roles.set_permission(role, "TT Room", "read", 1)
		roles.add_member(role, self.user)
		with self.assertRaises(frappe.ValidationError):  # still held by someone
			roles.delete_role(role)
		roles.remove_member(role, self.user)
		roles.delete_role(role)
		self.assertFalse(frappe.db.exists("Role", role))
		self.assertFalse(frappe.db.exists("Custom DocPerm", {"role": role}))
		for shipped in ("Timetable Viewer", "PO_RW"):  # come with the app
			with self.assertRaises(frappe.ValidationError):
				roles.delete_role(shipped)

	def test_viewer_sees_timetables_only(self):
		from timetable_app.api import data_io, session

		plan = frappe.get_doc({"doctype": "TT Plan", "plan_name": f"_TT Plan {self.code}", "campus": self.campus}).insert().name
		frappe.get_doc("User", self.user).add_roles("Timetable Viewer")
		frappe.set_user(self.user)
		try:
			for dt in ("TT Plan", "TT Version", "TT Entry", "TT Campus"):  # what a timetable screen needs
				self.assertTrue(frappe.has_permission(dt, "read"), dt)
			for dt in ("TT Section", "TT Faculty", "TT Room", "TT Category", "TT Meeting", "TT School", "TT Settings"):
				self.assertFalse(frappe.has_permission(dt, "read"), dt)  # input data and Settings
			with self.assertRaises(frappe.PermissionError):
				data_io.export_inputs(plan)
			me = session.get_session()
			self.assertEqual((me["timetable_only"], me["can_open_settings"]), (True, False))
			session.get_overview(plan)  # the plan's frame still loads
		finally:
			frappe.set_user("Administrator")
		frappe.get_doc("User", self.user).add_roles("PO_PC_RO")
		frappe.set_user(self.user)
		try:
			self.assertTrue(frappe.has_permission("TT Section", "read"))  # school roles read input data themselves
			self.assertFalse(frappe.has_permission("TT Section", "write"))
			self.assertFalse(session.get_session()["timetable_only"])
		finally:
			frappe.set_user("Administrator")

	def test_custom_role_with_input_rights_keeps_input_screens(self):
		from frappe.permissions import add_permission

		from timetable_app.api import session

		role = frappe.get_doc({"doctype": "Role", "role_name": f"_TT Editor {self.code}", "desk_access": 1}).insert().name
		add_permission("TT Faculty", role, 0)  # read on plan faculty only
		frappe.clear_cache(doctype="TT Faculty")
		frappe.get_doc("User", self.user).add_roles("Timetable Viewer", role)
		frappe.set_user(self.user)
		try:
			self.assertFalse(session.get_session()["timetable_only"])  # decided by rights, not role names
		finally:
			frappe.set_user("Administrator")

	def test_role_screen_lists(self):
		from timetable_app.api import roles

		listed = {r["role"] for r in roles.get_roles()["roles"]}
		self.assertTrue({"PO_RW", "PC_RW", "PO_PC_RO", "Timetable Viewer", "Timetable Admin"} <= listed)
		self.assertFalse(listed & {"Timetable Approver", "Timetable Manager", "PO_RO", "PC_RO"})
		grid = roles.get_role_permissions("PO_PC_RO")
		self.assertFalse({d["doctype"] for d in grid} & {"TT Change", "TT Change Request", "TT Entry", "TT Version", "TT Room Booking"})
		self.assertEqual(set(grid[0]["rights"]), {"read", "write", "create", "delete"})
		self.assertEqual(roles.get_roles()["roles"][[r["role"] for r in roles.get_roles()["roles"]].index("PO_PC_RO")]["description"],
						 "PO & PC · Read-only: can view only")  # fmt: skip

	def test_patch_merges_old_read_only_roles(self):
		from timetable_app.patches.v1_0.one_read_only_school_role import execute

		for old in ("PO_RO", "PC_RO"):
			if not frappe.db.exists("Role", old):
				frappe.get_doc({"doctype": "Role", "role_name": old}).insert()
		frappe.get_doc("User", self.user).add_roles("PO_RO", "PC_RO")
		for role, school in (("PO_RO", self.school), ("PC_RO", self.school2)):
			frappe.get_doc({"doctype": "TT Role School", "user": self.user, "role": role, "school": school}).db_insert()
		execute()
		execute()  # safe to run twice
		self.assertTrue({"PO_PC_RO", "Timetable Viewer"} <= set(frappe.get_roles(self.user)))
		self.assertFalse(frappe.db.exists("Role", "PO_RO") or frappe.db.exists("Role", "PC_RO"))
		tags = set(frappe.get_all("TT Role School", filters={"user": self.user}, fields=["role", "school"], as_list=True))
		self.assertEqual(tags, {("PO_PC_RO", self.school), ("PO_PC_RO", self.school2)})

	def test_only_system_manager(self):
		from timetable_app.api import roles

		manager = frappe.get_doc("User", self._user(f"m{self.code.lower()}@example.com"))
		manager.add_roles("Timetable Approver")  # an app role, but not an admin one
		frappe.set_user(manager.name)
		for call in (roles.get_roles, lambda: roles.set_permission("Timetable Viewer", "TT Room", "read", 0),
					 lambda: roles.create_role("X"), lambda: roles.reset_doctype("TT Room"), lambda: roles.search_users("a"),
					 lambda: roles.set_user_password(self.user, "Violet-Kettle-Orbit-93"),
					 lambda: roles.set_user_schools("PO_RW", manager.name, [self.school]), roles.get_people,
					 lambda: roles.add_access(manager.name, "PO_RW"), lambda: roles.save_person_access(manager.name, [])):  # fmt: skip
			with self.assertRaises(frappe.PermissionError):
				call()
