"""Pages the server links to (readiness issues on the Overview / Generate pages) must exist in the SPA router.

    cd <bench>/sites
    ../env/bin/python -m unittest timetable_app.tests.test_routes
"""

import re
import unittest
from pathlib import Path

ROUTER = Path(__file__).resolve().parents[2] / "frontend" / "src" / "router.js"


class Routes(unittest.TestCase):
	def test_issue_routes_exist(self):
		from timetable_app.api.session import ISSUE_ROUTES

		names = set(re.findall(r"name: '([A-Za-z]+)'", ROUTER.read_text()))
		self.assertFalse(set(ISSUE_ROUTES.values()) - names, "ISSUE_ROUTES names a page the router does not have")
		# Terms and Programmes have their own pages (moved out of Semester plan setup)
		self.assertEqual((ISSUE_ROUTES["Terms"], ISSUE_ROUTES["Programs"]), ("Terms", "Programmes"))


if __name__ == "__main__":
	unittest.main()
