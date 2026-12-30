"""Master data: per-campus uniqueness, campus checks, permissions and copying from a plan.

    cd <bench>/sites
    TT_TEST_SITE=timetable.local ../env/bin/python -m unittest timetable_app.tests.test_master_data
"""

import unittest

import frappe

from timetable_app.tests.test_integration import _connect, _workbook_bytes


class MasterData(unittest.TestCase):
	@classmethod
	def setUpClass(cls):
		cls._own_connection = _connect()
		frappe.set_user("Administrator")
		# The program_id -> meeting_id patch test needs the old column. Upgraded sites still have it, new ones never did.
		# Added here, before any test data: a table change commits the open transaction.
		cls._added_program_id = not frappe.db.has_column("TT Programme Master", "program_id")
		if cls._added_program_id:
			cls._change_programme_table("add column `program_id` varchar(140)")

	@classmethod
	def _change_programme_table(cls, change):
		frappe.db.sql_ddl("alter table `tabTT Programme Master` " + change)
		frappe.client_cache.delete_value("table_columns::tabTT Programme Master")  # has_column reads this

	@classmethod
	def tearDownClass(cls):
		if cls._added_program_id:
			cls._change_programme_table("drop column `program_id`")
		if cls._own_connection:
			frappe.destroy()

	def setUp(self):
		self.campus = f"_TT Campus {frappe.generate_hash(length=6)}"
		self.other = f"_TT Campus {frappe.generate_hash(length=6)}"
		for c in (self.campus, self.other):
			frappe.get_doc({"doctype": "TT Campus", "campus_name": c}).insert()

	def tearDown(self):
		frappe.set_user("Administrator")
		frappe.db.rollback()

	def _school(self, code="sod", campus=None):
		return frappe.get_doc({"doctype": "TT School", "campus": campus or self.campus, "school_code": code}).insert()

	def test_codes_unique_per_campus(self):
		s = self._school()
		self.assertEqual((s.school_code, s.school_name), ("SOD", "SOD"))  # upper-cased, name defaults to code
		with self.assertRaises(frappe.DuplicateEntryError):
			self._school("SOD")
		self._school("SOD", campus=self.other)  # same code on another campus is fine

	def test_link_must_be_same_campus(self):
		s = self._school(campus=self.other)
		with self.assertRaises(frappe.ValidationError):
			frappe.get_doc({"doctype": "TT Programme Master", "campus": self.campus, "meeting_id": "madev", "school": s.name}).insert()

	def test_cohort_fetches_school(self):
		s = self._school()
		p = frappe.get_doc({"doctype": "TT Programme Master", "campus": self.campus, "meeting_id": "madev", "school": s.name}).insert()
		c = frappe.get_doc({"doctype": "TT Cohort", "campus": self.campus, "cohort_id": "madev26", "programme": p.name}).insert()
		self.assertEqual((p.meeting_id, c.cohort_id, c.school), ("MADEV", "MADEV26", s.name))

	def test_slot_times(self):
		doc = {"doctype": "TT Time Slot", "campus": self.campus, "slot_index": 1}
		frappe.get_doc({**doc, "start_time": "9:00", "end_time": "10:30"}).insert()  # 9:00 < 10:30 as times, not strings
		with self.assertRaises(frappe.ValidationError):
			frappe.get_doc({**doc, "slot_index": 2, "start_time": "11:00", "end_time": "10:00"}).insert()

	def test_summary_and_viewer_cannot_edit(self):
		from timetable_app.api import master_data

		self._school()
		s = master_data.get_summary(self.campus)
		self.assertIn(self.campus, s["campuses"])
		self.assertEqual(s["counts"]["schools"], 1)
		self.assertTrue(s["can_edit"]["schools"])
		frappe.set_user("Guest")
		with self.assertRaises(frappe.PermissionError):
			master_data.get_summary(self.campus)

	def test_room_type_either_is_not_offered(self):
		"""Every room is a Classroom or a Lab: Either is refused in Master Data, plan rooms and the upload."""
		from timetable_app.api import data_io, master_upload

		self.assertEqual(frappe.get_meta("TT Room Master").get_field("room_type").options.split("\n"), ["CLASSROOM", "LAB"])
		self.assertEqual(frappe.get_meta("TT Room").get_field("room_type").options.split("\n"), ["CLASSROOM", "LAB"])
		room = {"room_id": "R1", "room_type": "EITHER", "capacity": 40, "lab_type": "COMPUTER LAB"}
		with self.assertRaisesRegex(frappe.ValidationError, "Either is no longer used"):
			frappe.get_doc({"doctype": "TT Room Master", "campus": self.campus, **room}).insert()
		plan = data_io.create_plan(f"_TT Test {frappe.generate_hash(length=6)}", campus=self.campus)
		with self.assertRaisesRegex(frappe.ValidationError, "Either is no longer used"):
			frappe.get_doc({"doctype": "TT Room", "plan": plan, **room}).insert()
		url = self._file({"Rooms": (["room_id", "room_type", "capacity", "lab_type"], [["R1", "either", 40, ""], ["R2", "lab", 30, "CHEM"]])})
		pv = master_upload.preview(self.campus, url)
		self.assertEqual({(e["sheet"], e["row"]) for e in pv["errors"]}, {("Rooms", 2)}, pv["errors"])

	def test_copy_from_plan(self):
		from timetable_app.api import data_io, master_data

		plan = data_io.create_plan(f"_TT Test {frappe.generate_hash(length=6)}", campus=self.campus)
		f = frappe.get_doc({"doctype": "File", "file_name": "tt_md.xlsx", "content": _workbook_bytes(), "is_private": 1}).insert()
		data_io.import_workbook(plan, f.file_url)
		first = master_data.copy_from_plan(plan, self.campus)
		self.assertTrue(all(first["created"][k] > 0 for k in ("programmes", "cohorts", "rooms", "faculty")), first)
		self.assertNotIn("slots", first["created"])  # slots stay in the semester plan
		self.assertFalse(any(first["existing"].values()), first)
		again = master_data.copy_from_plan(plan, self.campus)  # safe to run twice
		self.assertFalse(any(again["created"].values()), again)
		self.assertEqual(again["existing"], first["created"])

	# ------------------------------------------------------------------ delete a campus
	def test_delete_campus_with_master_data(self):
		from timetable_app.api import master_data

		s = self._school()
		p = frappe.get_doc({"doctype": "TT Programme Master", "campus": self.campus, "meeting_id": "madev", "school": s.name}).insert()
		frappe.get_doc({"doctype": "TT Cohort", "campus": self.campus, "cohort_id": "madev26", "programme": p.name}).insert()
		frappe.get_doc({"doctype": "TT Time Slot", "campus": self.campus, "slot_index": 1, "start_time": "9:00", "end_time": "10:00"}).insert()
		other_school = self._school(campus=self.other)
		self.assertTrue(master_data.get_summary(self.campus)["can_delete_campus"])

		res = master_data.delete_campus(self.campus)
		self.assertEqual((res["deleted"]["TT School"], res["deleted"]["TT Cohort"], res["deleted"]["TT Time Slot"]), (1, 1, 1))
		self.assertFalse(frappe.db.exists("TT Campus", self.campus))
		for dt in master_data.MASTER_DOCTYPES.values():
			self.assertFalse(frappe.db.exists(dt, {"campus": self.campus}), dt)
		self.assertTrue(frappe.db.exists("TT School", other_school.name))  # other campuses are untouched

	def test_delete_campus_refused_with_terms_or_limited_people(self):
		from timetable_app.api import data_io, master_data

		plan = data_io.create_plan(f"_TT Test {frappe.generate_hash(length=6)}", campus=self.campus)
		with self.assertRaises(frappe.LinkExistsError):
			master_data.delete_campus(self.campus)
		self.assertTrue(frappe.db.exists("TT Plan", plan))

		user = frappe.get_doc({"doctype": "User", "email": f"del-{frappe.generate_hash(length=6)}@example.com", "first_name": "Del", "send_welcome_email": 0}).insert()
		frappe.get_doc({"doctype": "User Permission", "user": user.name, "allow": "TT Campus", "for_value": self.other, "apply_to_all_doctypes": 1}).insert()
		with self.assertRaises(frappe.LinkExistsError):
			master_data.delete_campus(self.other)
		self.assertTrue(frappe.db.exists("TT Campus", self.other))

	def test_delete_campus_needs_delete_permission(self):
		from timetable_app.api import master_data

		def as_role(role):
			user = frappe.get_doc({"doctype": "User", "email": f"r-{frappe.generate_hash(length=6)}@example.com", "first_name": role, "send_welcome_email": 0}).insert()
			user.add_roles(role, "Timetable Viewer")  # as Users & access gives them
			frappe.set_user(user.name)

		# only System Manager and Timetable Super Admin may delete a campus: the button is hidden and the call refused
		# for everyone else, including a Timetable Admin on that campus
		for role in ("Timetable Admin", "Timetable Approver", "Timetable Viewer", "PO_RW", "PC_RW"):
			as_role(role)
			self.assertFalse(master_data.get_summary(self.campus)["can_delete_campus"], role)
			with self.assertRaises(frappe.PermissionError, msg=role):
				master_data.delete_campus(self.campus)
			frappe.set_user("Administrator")
			self.assertTrue(frappe.db.exists("TT Campus", self.campus))
		for role in ("Timetable Super Admin", "System Manager"):
			as_role(role)
			self.assertTrue(master_data.get_summary(self.campus)["can_delete_campus"], role)
			frappe.set_user("Administrator")

	# ------------------------------------------------------------------ Excel upload
	def _file(self, sheets):
		from timetable_app.engine.workbook import write_workbook

		return frappe.get_doc({"doctype": "File", "file_name": "tt_master.xlsx", "content": write_workbook(sheets), "is_private": 1}).insert().file_url

	def _good_sheets(self):
		import datetime

		return {
			"Schools": (["school_code", "school_name"], [["sod", "School of Development"]]),
			"Programmes": (["program_id", "program_name", "school_code", "level"], [["madev", "MA Development", "SOD", "pg"]]),
			"Cohorts": (["cohort_id", "program_id", "intake_year"], [["madev26", "MADEV", 2026]]),  # intake_year: old column, ignored
			"Rooms": (["room_id", "room_name", "room_type", "capacity"], [["B3-1-08", "Hampi 108", "classroom", 50]]),
			# school_code, evening, department: old columns, ignored
			"Faculty": (["faculty_id", "faculty_name", "meeting_id", "school_code", "evening", "department"], [["Jane.Doe@apu.edu.in", "Jane Doe", "madev, ug", "sod", "yes", "Economics"]]),
			"Slots": (["slot_index", "label", "start_time", "end_time", "regular"], [[1, "Slot 1", datetime.time(8, 30), "10:30", 1]]),
		}

	def test_upload_creates_then_updates(self):
		from timetable_app.api import master_upload

		url = self._file(self._good_sheets())
		pv = master_upload.preview(self.campus, url)
		self.assertEqual(pv["total_errors"], 0, pv["errors"])
		self.assertTrue(all(v["create"] == 1 for v in pv["lists"].values()), pv["lists"])
		res = master_upload.import_file(self.campus, url)
		self.assertEqual(res["total_errors"], 0, res["errors"])
		self.assertEqual(sum(res["created"].values()), 6)
		school = frappe.db.get_value("TT School", {"campus": self.campus, "school_code": "SOD"}, "name")
		prog = frappe.get_value("TT Programme Master", {"campus": self.campus, "meeting_id": "MADEV"}, ["school", "level"], as_dict=True)
		self.assertEqual((prog.school, prog.level), (school, "PG"))
		cohort = frappe.get_value("TT Cohort", {"campus": self.campus, "cohort_id": "MADEV26"}, ["school"], as_dict=True)
		self.assertEqual(cohort.school, school)
		self.assertFalse(frappe.get_meta("TT Cohort").has_field("intake_year"))  # removed from cohorts
		fac = frappe.get_value("TT Faculty Master", {"campus": self.campus}, ["faculty_id", "meeting_ids", "school"], as_dict=True)
		sod = frappe.db.get_value("TT School", {"campus": self.campus, "school_code": "SOD"})
		# no school column: the school comes from the first Meeting ID's programme (MADEV, of SOD)
		self.assertEqual((fac.faculty_id, fac.meeting_ids, fac.school), ("jane.doe@apu.edu.in", "MADEV, UG", sod))
		meta = frappe.get_meta("TT Faculty Master")
		self.assertFalse(meta.has_field("department") or meta.has_field("evening"))  # removed from faculty
		self.assertEqual(str(frappe.db.get_value("TT Time Slot", {"campus": self.campus, "slot_index": 1}, "start_time")), "8:30:00")

		# second upload: a new name, an empty cell (kept) and one new room
		url2 = self._file({"Rooms": (["room_id", "room_name", "capacity"], [["B3-1-08", "Hampi 108 (new)", None], ["B3-1-09", "", 30]])})
		res = master_upload.import_file(self.campus, url2)
		self.assertEqual((res["created"]["rooms"], res["updated"]["rooms"]), (1, 1))
		room = frappe.get_value("TT Room Master", {"campus": self.campus, "room_id": "B3-1-08"}, ["room_name", "capacity"], as_dict=True)
		self.assertEqual((room.room_name, room.capacity), ("Hampi 108 (new)", 50))

	def test_upload_reports_bad_rows_and_keeps_good_ones(self):
		from timetable_app.api import master_upload

		url = self._file({
			"Schools": (["school_code"], [["SOD"], [""], ["SOD"]]),
			"Programmes": (["program_id", "school_code"], [["MADEV", "SOD"], ["MAEDU", "SOE"]]),
			"Slots": (["slot_index", "start_time", "end_time"], [[1, "9:00", "25:00"], ["x", "", ""], [2, "11:00", "10:00"]]),
		})  # fmt: skip
		pv = master_upload.preview(self.campus, url)
		rows = {(e["sheet"], e["row"]) for e in pv["errors"]}
		# row 3 of Schools is blank and simply skipped; row 4 repeats SOD
		self.assertEqual(rows, {("Schools", 4), ("Programmes", 3), ("Slots", 2), ("Slots", 3)}, pv["errors"])
		res = master_upload.import_file(self.campus, url)
		self.assertEqual((res["created"]["schools"], res["created"]["programmes"]), (1, 1))
		self.assertEqual(res["created"]["slots"], 0)  # slot 2 passes the file check but the controller rejects 11:00-10:00
		self.assertIn(("Slots", 4), {(e["sheet"], e["row"]) for e in res["errors"]})

	def test_lab_needs_a_lab_type(self):
		"""Same rule as a semester plan's rooms: on the form, in the upload preview and on import."""
		from timetable_app.api import master_upload

		lab = {"doctype": "TT Room Master", "campus": self.campus, "room_id": "L1", "room_type": "LAB"}
		for blank in ("", "  "):
			with self.assertRaisesRegex(frappe.ValidationError, "Labs need a lab type"):
				frappe.get_doc({**lab, "lab_type": blank}).insert()
		doc = frappe.get_doc({**lab, "lab_type": "CHEM"}).insert()
		doc.lab_type = ""
		with self.assertRaisesRegex(frappe.ValidationError, "Labs need a lab type"):
			doc.save()
		room = frappe.get_doc({**lab, "room_id": "C1", "room_type": "CLASSROOM", "capacity": 30}).insert()  # classrooms don't
		room.room_type = "LAB"
		with self.assertRaisesRegex(frappe.ValidationError, "Labs need a lab type"):
			room.save()

		# L1 keeps its stored lab type when the cell is empty; L2 is new and C1 has none stored
		url = self._file({"Rooms": (["room_id", "room_type", "lab_type"], [["L1", "LAB", ""], ["L2", "LAB", ""], ["C1", "LAB", ""], ["L3", "LAB", "BIO"]])})
		for res in (master_upload.preview(self.campus, url, lists="rooms"), master_upload.import_file(self.campus, url, lists="rooms")):
			self.assertEqual([e["code"] for e in res["errors"]], ["L2", "C1"], res["errors"])
		self.assertEqual((res["created"]["rooms"], res["updated"]["rooms"]), (1, 1))

	def test_classroom_needs_a_capacity(self):
		"""Same rule as a semester plan's rooms: on the form, in the upload preview and on import."""
		from timetable_app.api import master_upload

		room = {"doctype": "TT Room Master", "campus": self.campus, "room_id": "C1", "room_type": "CLASSROOM"}
		for bad in (None, 0, -5):
			with self.assertRaisesRegex(frappe.ValidationError, "Classrooms need a capacity"):
				frappe.get_doc({**room, "capacity": bad}).insert()
		frappe.get_doc({**room, "capacity": 40}).insert()
		lab = frappe.get_doc({**room, "room_id": "L1", "room_type": "LAB", "lab_type": "CHEM"}).insert()  # labs don't
		lab.room_type = "CLASSROOM"
		with self.assertRaisesRegex(frappe.ValidationError, "Classrooms need a capacity"):
			lab.save()

		# C1 keeps its stored capacity; C2 has none, C3 has no type (a classroom by default), C4 is 0
		url = self._file({"Rooms": (["room_id", "room_type", "capacity", "lab_type"],
									[["C1", "", None, ""], ["C2", "CLASSROOM", None, ""], ["C3", "", None, ""], ["C4", "CLASSROOM", 0, ""], ["L2", "LAB", None, "BIO"]])})  # fmt: skip
		for res in (master_upload.preview(self.campus, url, lists="rooms"), master_upload.import_file(self.campus, url, lists="rooms")):
			self.assertEqual([e["code"] for e in res["errors"]], ["C2", "C3", "C4"], res["errors"])
		self.assertEqual((res["created"]["rooms"], res["updated"]["rooms"]), (1, 1))

	def test_upload_accepts_input_workbook_names_and_template_round_trip(self):
		from timetable_app.api import master_upload

		url = self._file({
			"Programs": (["program_id", "program_name"], [["MADEV", "MA Development"]]),
			"Rooms": (["id", "name", "type", "classroom_capacity", "room_layout", "lab_type", "Mon"], [["R1", "Room 1", "LAB", 30, "U-SHAPE", "CHEM", "ALL"]]),
			"Faculty": (["id", "name", "Evening?"], [["a@x.edu", "A", "No"]]),
		})  # fmt: skip
		res = master_upload.import_file(self.campus, url)
		self.assertEqual(res["total_errors"], 0, res["errors"])
		self.assertEqual((res["created"]["programmes"], res["created"]["rooms"], res["created"]["faculty"]), (1, 1, 1))

		master_upload.import_file(self.campus, self._file(self._good_sheets()))
		master_upload.download_template(self.campus)
		f = frappe.get_doc({"doctype": "File", "file_name": "tt_back.xlsx", "content": frappe.local.response.filecontent, "is_private": 1}).insert()
		pv = master_upload.preview(self.campus, f.file_url)
		self.assertEqual(pv["total_errors"], 0, pv["errors"])
		self.assertFalse(any(v["create"] for v in pv["lists"].values()), pv["lists"])  # everything matches existing records

	def test_rooms_have_room_and_lab_layouts(self):
		import io

		import openpyxl

		from timetable_app.api import master_upload

		url = self._file({"Rooms": (["room_id", "room_type", "capacity", "lab_type", "room_layout", "lab_layout"],
									[["C1", "CLASSROOM", 40, "", "u-shape", ""], ["L1", "LAB", 20, "chem", "", "wet, dry"]])})  # fmt: skip
		res = master_upload.import_file(self.campus, url)
		self.assertEqual(res["total_errors"], 0, res["errors"])
		get = lambda rid: frappe.db.get_value("TT Room Master", {"campus": self.campus, "room_id": rid}, ["layouts", "lab_layouts"])  # noqa: E731
		self.assertEqual(get("C1"), ("u-shape", ""))  # Master Data keeps layouts as typed
		self.assertEqual(get("L1"), ("", "wet, dry"))
		master_upload.download_template()
		ws = openpyxl.load_workbook(io.BytesIO(frappe.local.response.filecontent), read_only=True)["Rooms"]
		header = list(next(ws.iter_rows(values_only=True)))
		self.assertIn("room_layout", header)
		self.assertIn("lab_layout", header)

	def test_old_one_layout_column_is_a_labs_lab_layout(self):
		from timetable_app.api import data_io, master_upload

		old = {"Rooms": (["room_id", "room_type", "capacity", "lab_type", "room_layout"],
						 [["C1", "CLASSROOM", 40, "", "U-SHAPE"], ["L1", "LAB", 20, "CHEM", "WET"]])}  # fmt: skip
		res = master_upload.import_file(self.campus, self._file(old))
		self.assertEqual(res["total_errors"], 0, res["errors"])
		get = lambda rid: frappe.db.get_value("TT Room Master", {"campus": self.campus, "room_id": rid}, ["layouts", "lab_layouts"])  # noqa: E731
		self.assertEqual((get("C1"), get("L1")), (("U-SHAPE", ""), ("", "WET")))
		# the semester plan's input workbook, older format: same
		plan = data_io.create_plan(f"_TT Test {frappe.generate_hash(length=6)}", campus=self.campus)
		old = {"Rooms": (["id", "type", "classroom_capacity", "lab_type", "room_layout"],
						 [["C1", "CLASSROOM", 40, "", "U-SHAPE"], ["L1", "LAB", 20, "CHEM", "WET"]]),
			   **{s: (["id"], []) for s in ("Course_Plan", "Faculty", "Categories")}}  # required sheets, empty  # fmt: skip
		data_io.import_workbook(plan, self._file(old))
		get = lambda rid: frappe.db.get_value("TT Room", {"plan": plan, "room_id": rid}, ["layouts", "lab_layouts"])  # noqa: E731
		self.assertEqual((get("C1"), get("L1")), (("U-SHAPE", ""), ("", "WET")))

	def test_room_keeps_only_the_layout_of_its_type(self):
		from timetable_app.patches.v1_0 import clear_hidden_room_layouts

		room = frappe.get_doc({"doctype": "TT Room Master", "campus": self.campus, "room_id": "B3-108", "room_type": "CLASSROOM",
							   "capacity": 30, "layouts": "U-SHAPE", "lab_layouts": "WET"}).insert()  # fmt: skip
		self.assertEqual((room.layouts, room.lab_layouts), ("U-SHAPE", ""))
		room.update({"room_type": "LAB", "lab_type": "CHEM"})
		room.save()
		self.assertEqual((room.layouts, room.lab_layouts), ("", ""))  # the classroom layout does not become a lab layout
		# rooms saved before: a hidden classroom layout on a lab without one moves to Lab layout; other hidden values go
		lab = frappe.get_doc({"doctype": "TT Room Master", "campus": self.campus, "room_id": "L9", "room_type": "LAB", "lab_type": "CHEM"}).insert()
		frappe.db.set_value("TT Room Master", lab.name, "layouts", "BENCH")
		frappe.db.set_value("TT Room Master", room.name, {"room_type": "CLASSROOM", "lab_layouts": "WET"})
		for _run in range(2):  # safe to run again
			clear_hidden_room_layouts.execute()
			get = lambda n: frappe.db.get_value("TT Room Master", n, ["layouts", "lab_layouts"])  # noqa: E731
			self.assertEqual(get(lab.name), ("", "BENCH"))
			self.assertEqual(get(room.name), ("", ""))

	def test_faculty_added_from_a_course_takes_master_meeting_ids(self):
		from timetable_app.api import data_io

		frappe.get_doc({"doctype": "TT Faculty Master", "campus": self.campus, "faculty_id": "a@apu.edu.in", "meeting_ids": "madev"}).insert()
		plan = data_io.create_plan(f"_TT Test {frappe.generate_hash(length=6)}", campus=self.campus)
		frappe.get_doc({"doctype": "TT Section", "plan": plan, "course_code": "C1", "theory_durations": "1",
						"faculty_ids": "a@apu.edu.in, b@apu.edu.in", "program_ids": "UG"}).insert()  # fmt: skip
		got = dict(frappe.get_all("TT Faculty", filters={"plan": plan}, fields=["faculty_id", "program_ids"], as_list=True))
		self.assertEqual(got, {"a@apu.edu.in": "MADEV", "b@apu.edu.in": "UG"})  # master's Meeting ID, else the course's

	def test_upload_one_list_at_a_time(self):
		from timetable_app.api import master_upload

		url = self._file(self._good_sheets())
		pv = master_upload.preview(self.campus, url, lists="faculty")
		self.assertEqual(list(pv["lists"]), ["faculty"])
		res = master_upload.import_file(self.campus, url, lists="faculty")
		self.assertEqual(res["created"], {"faculty": 1})
		self.assertFalse(frappe.db.exists("TT School", {"campus": self.campus}))  # other sheets left alone
		with self.assertRaises(frappe.ValidationError):
			master_upload.preview(self.campus, url, lists="nonsense")
		master_upload.download_template(lists="faculty")
		import io

		import openpyxl

		wb = openpyxl.load_workbook(io.BytesIO(frappe.local.response.filecontent), read_only=True)
		self.assertEqual(wb.sheetnames, ["Faculty"])
		self.assertEqual([c.value for c in next(wb["Faculty"].iter_rows(max_row=1))], ["faculty_id", "faculty_name", "meeting_id", "disabled"])
		self.assertEqual(frappe.local.response.filename, "faculty_template.xlsx")

	def test_program_id_patch_copies_old_values_once(self):
		from timetable_app.patches.v1_0.program_id_to_meeting_id import execute

		s = frappe.get_doc({"doctype": "TT School", "campus": self.campus, "school_code": "SOD"}).insert()
		old = frappe.get_doc({"doctype": "TT Programme Master", "campus": self.campus, "meeting_id": "OLDP", "school": s.name}).insert()
		kept = frappe.get_doc({"doctype": "TT Programme Master", "campus": self.campus, "meeting_id": "NEWP", "school": s.name}).insert()
		# a row from before the rename: value only in the old column; one already renamed keeps its new value
		frappe.db.sql("update `tabTT Programme Master` set program_id='OLDP', meeting_id=NULL where name=%s", old.name)
		frappe.db.sql("update `tabTT Programme Master` set program_id='STALE' where name=%s", kept.name)
		execute()
		execute()  # safe to run twice
		self.assertEqual(frappe.db.get_value("TT Programme Master", old.name, "meeting_id"), "OLDP")
		self.assertEqual(frappe.db.get_value("TT Programme Master", kept.name, "meeting_id"), "NEWP")

	def test_template_uses_meeting_id_and_examples_fit_their_columns(self):
		import io

		import openpyxl

		from timetable_app.api import master_upload

		master_upload.download_template()
		wb = openpyxl.load_workbook(io.BytesIO(frappe.local.response.filecontent), read_only=True)
		for ws in wb.worksheets:
			header, *rows = list(ws.iter_rows(values_only=True))
			for r in rows:
				self.assertEqual(len(r), len(header), ws.title)
		head = lambda name: list(next(wb[name].iter_rows(values_only=True)))  # noqa: E731
		self.assertEqual(head("Programmes")[0], "meeting_id")
		self.assertEqual(head("Cohorts"), ["cohort_id", "meeting_id", "disabled"])
		# an old file with program_id still uploads
		url = self._file({"Programmes": (["program_id", "program_name"], [["OLDP", "Old"]]), "Cohorts": (["cohort_id", "program_id"], [["OLDC", "OLDP"]])})
		res = master_upload.import_file(self.campus, url)
		self.assertEqual(res["total_errors"], 0, res["errors"])

	def test_upload_needs_permission(self):
		from timetable_app.api import master_upload

		url = self._file(self._good_sheets())
		frappe.set_user("Guest")
		with self.assertRaises(frappe.PermissionError):
			master_upload.preview(self.campus, url)


class PlanSlotsFromMaster(unittest.TestCase):
	"""New cycles take the campus's Time Slots; copies keep their source's slots; Term setup can switch."""

	@classmethod
	def setUpClass(cls):
		cls._own_connection = _connect()
		frappe.set_user("Administrator")

	@classmethod
	def tearDownClass(cls):
		if cls._own_connection:
			frappe.destroy()

	def setUp(self):
		self.campus = f"_TT Campus {frappe.generate_hash(length=6)}"
		self.bare = f"_TT Campus {frappe.generate_hash(length=6)}"
		for c in (self.campus, self.bare):
			frappe.get_doc({"doctype": "TT Campus", "campus_name": c}).insert()
		for i, (label, start, end, regular) in enumerate([("Morning", "09:00", "11:00", 1), ("Midday", "11:15", "13:15", 1), ("Late", "17:00", "19:00", 0)]):
			frappe.get_doc({"doctype": "TT Time Slot", "campus": self.campus, "slot_index": i, "label": label,
							"start_time": start, "end_time": end, "regular": regular}).insert()  # fmt: skip

	def tearDown(self):
		frappe.db.rollback()

	def _plan(self, campus, **kw):
		from timetable_app.api import data_io

		return data_io.create_plan(f"_TT Plan {frappe.generate_hash(length=6)}", campus=campus, **kw)

	def _slots(self, plan):
		return [(s.label, str(s.start_time), s.regular) for s in sorted(frappe.get_doc("TT Plan", plan).slots, key=lambda r: r.slot_index)]

	def test_new_plan_takes_master_slots(self):
		plan = self._plan(self.campus)
		self.assertEqual(self._slots(plan), [("Morning", "9:00:00", 1), ("Midday", "11:15:00", 1), ("Late", "17:00:00", 0)])

	def test_new_plan_takes_the_latest_plans_slots(self):
		# slots are kept in the semester plan, not Master Data: the next plan starts from the campus's latest plan
		first = self._plan(self.campus)
		doc = frappe.get_doc("TT Plan", first)
		doc.append("slots", {"slot_index": len(doc.slots), "label": "Evening", "start_time": "18:00:00", "end_time": "19:00:00", "regular": 0})
		doc.save()
		second = self._plan(self.campus)
		self.assertEqual([s[0] for s in self._slots(second)], ["Morning", "Midday", "Late", "Evening"])

	def test_fallbacks(self):
		self.assertEqual(len(self._slots(self._plan(self.bare))), 6)  # built-in day when the campus has no Time Slots
		self.assertEqual(len(self._slots(self._plan(None))), 6)
		source = self._plan(self.bare)
		copy = self._plan(self.campus, copy_from=source)
		self.assertEqual(len(self._slots(copy)), 6)  # a copy keeps its source's slots (copied data refers to them)

	def test_switching_to_master_slots_keeps_slot_choices(self):
		from timetable_app.timetable_generator.doctype.tt_plan.tt_plan import master_slots

		plan = self._plan(self.bare)  # 6 slots a day
		frappe.db.set_value("TT Plan", plan, "campus", self.campus)
		sec = frappe.get_doc({"doctype": "TT Section", "plan": plan, "course_code": "C1", "theory_durations": "1", "allowed_slots": "1,7"}).insert()
		doc = frappe.get_doc("TT Plan", plan)
		old = sorted(doc.slots, key=lambda r: r.slot_index)
		# what Term setup sends after "Use Master Data slots": current row ids by position, master values
		doc.set("slots", [{"name": old[i].name, "slot_index": i, "idx": i + 1, **s} for i, s in enumerate(master_slots(self.campus))])
		doc.save()
		self.assertEqual(len(doc.slots), 3)
		self.assertEqual(frappe.db.get_value("TT Section", sec.name, "allowed_slots"), "1,4")  # Tue slot 1 was 7, now 3 + 1
