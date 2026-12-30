"""Migration tests: the scheduling engine and the Frappe app are one package.

Run without Frappe:
    cd <bench>/apps/timetable_app && ../../env/bin/python -m unittest timetable_app.tests.test_migration

These guard that
* the engine lives inside the installed package, not beside it (no sys.path loading),
* nothing leaks into the bench environment as a top-level ``src`` or ``main`` module,
* the command-line generator in ``scripts/`` still imports against the package engine,
* every solver method / argument the app relies on still exists in ``engine/solver.py``
  (so a rename fails here, not in production),
* packaging and the frontend build are independent of the repository folder name.
"""

import importlib.util
import inspect
import sys
import tomllib
import unittest
from pathlib import Path

import timetable_app
from timetable_app.engine import domain, runner, solver
from timetable_app.engine.scenario_builder import ScenarioBuilder

PACKAGE = Path(timetable_app.__file__).resolve().parent
REPO = PACKAGE.parent


class TestEngineIsInThePackage(unittest.TestCase):
	"""The engine used to be loaded from a ``src/`` folder beside the package, over ``sys.path``."""

	def test_engine_modules_live_in_the_package(self):
		for mod in (solver, domain, runner):
			self.assertEqual(Path(mod.__file__).resolve().parent, PACKAGE / "engine", mod.__name__)

	def test_solver_and_domain_are_real_modules_not_shims(self):
		self.assertIn("class TimetableSolver", (PACKAGE / "engine" / "solver.py").read_text())
		self.assertIn("class TimetableScenario", (PACKAGE / "engine" / "domain.py").read_text())

	def test_repository_root_holds_no_importable_module(self):
		"""The editable install puts the repository root on sys.path, so anything importable there is
		visible to every app in the bench. ``src/`` and ``main.py`` used to sit here and shadow, or be
		shadowed by, any other package of the same name."""
		self.assertEqual([p.name for p in REPO.glob("*.py")], [])
		packages = [d.name for d in REPO.iterdir() if d.is_dir() and (d / "__init__.py").exists()]
		self.assertEqual(packages, ["timetable_app"], f"importable from the repository root: {packages}")

	def test_faculty_programmes_reach_the_solver(self):
		from timetable_app.tests.test_engine import rows

		r = rows()
		r["Faculty"][0]["program_id"] = "MA"
		r["Meeting Slots"] = [{"program_id": "MA", "term_id": "MA_T1", "meeting_slots": "14", "attendee_type": "FACULTY_ONLY"}]
		sc = ScenarioBuilder(r).build().scenario
		fac = next(f for f in sc.faculty if f.id == "a@x.edu")
		self.assertEqual(getattr(fac, "program_ids", None), ["MA"])  # what engine/solver.py reads


class TestCommandLineStillWorks(unittest.TestCase):
	"""``scripts/timetable_cli.py`` is the original generator; it now imports the packaged engine."""

	SCRIPTS = REPO / "scripts"

	def test_scripts_exist(self):
		for f in ("timetable_cli.py", "data_loader.py"):
			self.assertTrue((self.SCRIPTS / f).is_file(), f"scripts/{f} is missing")

	@unittest.skipUnless(importlib.util.find_spec("pandas"), "pandas is not installed")
	def test_cli_imports_without_running(self):
		spec = importlib.util.spec_from_file_location("tt_cli_check", self.SCRIPTS / "timetable_cli.py")
		module = importlib.util.module_from_spec(spec)
		sys.path.insert(0, str(self.SCRIPTS))  # as `python scripts/timetable_cli.py` does, for `import data_loader`
		try:
			spec.loader.exec_module(module)  # __name__ != "__main__", so main() is not executed
		finally:
			sys.path.remove(str(self.SCRIPTS))
		self.assertTrue(callable(module.main))


class TestSolverContract(unittest.TestCase):
	"""Every method and keyword argument the app calls on engine/solver.py must exist."""

	CALLS = {
		"create_variables": [],
		"add_faculty_constraints": [],
		"add_daily_distribution_constraints": ["consecutive_day_penalty"],
		"add_unified_cohort_constraints": [],
		"add_room_availability_constraints": [],
		"add_meeting_slot_penalties": ["default_violation_penalty", "global_violation_penalty"],
		"add_faculty_rest_soft_constraint": ["penalty_weight"],
		"add_faculty_free_day_soft_constraint": ["penalty_weight"],
		"add_preferred_building_constraints": ["penalty"],
		"add_cohort_spreading_soft_constraints": ["empty_day_penalty", "overcrowding_penalty"],
		"add_preferred_room_layout_constraints": ["penalty"],
		"get_allowed_start_indices": ["section", "duration"],
		"_get_feasible_locations": ["course", "s_type"],
		"report_meeting_violations": ["solver"],
		"report_hardwall_violations": ["solver"],
		"report_faculty_free_day_violations": ["solver"],
	}

	def test_methods_and_arguments(self):
		for name, args in self.CALLS.items():
			fn = getattr(solver.TimetableSolver, name, None)
			self.assertIsNotNone(fn, f"engine/solver.py no longer has TimetableSolver.{name}")
			params = inspect.signature(fn).parameters
			for a in args:
				self.assertIn(a, params, f"TimetableSolver.{name} no longer accepts '{a}'")

	def test_attributes_used_after_create_variables(self):
		from timetable_app.tests.test_engine import rows

		s = solver.TimetableSolver(ScenarioBuilder(rows()).build().scenario)
		s.create_variables()
		for attr in ("session_vars", "room_intervals", "faculty_intervals", "penalties", "conflicts", "model", "slots_per_day"):
			self.assertTrue(hasattr(s, attr), attr)
		data = next(iter(s.session_vars.values()))
		for key in ("section", "start", "presences", "presence_map", "duration", "type", "allowed_starts_list", "term_id"):
			self.assertIn(key, data)

	def test_weighted_model_builds(self):
		from timetable_app.tests.test_engine import rows

		r = ScenarioBuilder(rows()).build()
		model, _ = runner.quiet(runner.build_model, r.scenario, {k: 50 for k in runner.RULES}, True, r.section_reqs)
		self.assertTrue(model.penalties is not None)


class TestPackaging(unittest.TestCase):
	def test_only_app_package_is_installed(self):
		cfg = tomllib.loads((REPO / "pyproject.toml").read_text())
		self.assertEqual(cfg["project"]["name"], "timetable_app")
		self.assertEqual(cfg["tool"]["flit"]["module"]["name"], "timetable_app")

	def test_hooks_app_name(self):
		self.assertIn('app_name = "timetable_app"', (REPO / "timetable_app" / "hooks.py").read_text())

	def test_frontend_build_paths_are_explicit(self):
		cfg = (REPO / "frontend" / "vite.config.js").read_text()
		self.assertIn("../timetable_app/public/frontend", cfg)
		self.assertIn("../timetable_app/www/timetable.html", cfg)
		self.assertIn("/assets/timetable_app/frontend/", cfg)

	def test_gitignore_keeps_build_output_out(self):
		ignore = (REPO / ".gitignore").read_text()
		for pattern in ("node_modules/", "timetable_app/public/frontend/", "timetable_app/www/timetable.html", ".venv*/"):
			self.assertIn(pattern, ignore)


if __name__ == "__main__":
	unittest.main()
