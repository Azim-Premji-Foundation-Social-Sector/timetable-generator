# Copyright (c) 2026, Azim Premji Foundation - TFSS and contributors
# For license information, please see license.txt

from frappe.model.document import Document

from timetable_app.timetable_generator.utils import (
	clean,
	ensure_unique_in_campus,
	keep_matching_layout,
	reject_either_room,
	require_capacity,
	require_lab_type,
)


class TTRoomMaster(Document):
	def validate(self):
		clean(self, "room_id", "room_name", "building", "lab_type", "layouts", "lab_layouts")
		reject_either_room(self)
		require_capacity(self)
		require_lab_type(self)
		keep_matching_layout(self)
		self.room_name = self.room_name or self.room_id
		self.capacity = max(0, self.capacity or 0)
		ensure_unique_in_campus(self, "room_id", "Room")
