# Timetable Generator – Frappe app

This repository holds two things that share one scheduling engine:

| Part | Where | What it does |
|---|---|---|
| **Command-line generator** (original) | `scripts/` | Reads a planning workbook and writes a timetable workbook |
| **Frappe app** (web UI) | `timetable_app/`, `frontend/` | Data management, readiness checks, background generation, review, manual moves, approval and Excel reports at `/timetable` |

There is one engine, in `timetable_app/engine/`. The command-line generator imports it from the
installed package, so a change to the engine reaches both the command line and the web app.

## Repository layout

```
timetable-generator/
├── scripts/, requirements.txt           original command-line generator
├── pyproject.toml                       Frappe app package (installs only timetable_app)
├── package.json                         lets `bench build` build the frontend
├── frontend/                            Vue 3 + frappe-ui single-page app
└── timetable_app/
    ├── hooks.py, setup.py, www/         Frappe app wiring, roles, SPA entry
    ├── timetable_generator/doctype/     DocTypes (TT Plan, TT Section, TT Faculty, TT Room, ...)
    ├── api/                             whitelisted methods used by the UI
    ├── engine/                          the scheduling engine
    │   ├── solver.py, domain.py         CP-SAT solver and the pydantic domain models
    │   ├── scenario_builder.py          plan data / workbook rows -> domain objects
    │   ├── plan_solver.py               per-section room requirements
    │   ├── runner.py                    rule weights, cross-term fix, progress, stop
    │   ├── preflight.py, checks.py      readiness checks and timetable verification
    │   └── workbook.py                  .xlsx read/write
    └── tests/                           engine, migration and integration tests
```

## Requirements

Frappe v16, Python 3.14 (bench env), Node 24+ with Yarn 1.22, MariaDB 10.6+ (11.8 recommended), Redis.
Python packages `ortools` and `pydantic` are declared in `pyproject.toml`; the command-line generator in
`scripts/` additionally uses the packages in `requirements.txt`.

## Install on a bench

`bench get-app` reads the package name (`timetable_app`) from `pyproject.toml` and renames the cloned
folder to `apps/timetable_app` itself:

```bash
cd ~/frappe-bench
bench get-app https://github.com/Tech4socialsector/timetable-generator --branch <branch>
bench --site <site> install-app timetable_app
bench build --app timetable_app
```

Already have the repository cloned somewhere else (e.g. GitHub Desktop)? Link it in:

```bash
ln -s /path/to/timetable-generator ~/frappe-bench/apps/timetable_app
cd ~/frappe-bench && uv pip install -e apps/timetable_app --python env/bin/python   # or: bench setup requirements
echo timetable_app >> sites/apps.txt   # only if not already listed
bench --site <site> install-app timetable_app   # or migrate if already installed
bench build --app timetable_app
```

Roles: **Timetable Super Admin** / **Timetable Admin** (programme office: every campus / their campuses),
**Timetable Approver**, **Timetable Viewer**, and the school roles. See [spec/access/roles.md](spec/access/roles.md).
Generation runs on the `long` queue, so a worker must be running (`bench start` runs one).

## Development

```bash
cd apps/timetable_app/frontend && yarn install
yarn dev      # Vite dev server, proxies to the bench
yarn build    # -> timetable_app/public/frontend and timetable_app/www/timetable.html (both git-ignored)
```

## Tests

```bash
cd ~/frappe-bench/apps/timetable_app
../../env/bin/python -m unittest timetable_app.tests.test_engine       # engine (no Frappe)
../../env/bin/python -m unittest timetable_app.tests.test_week         # configurable week (no Frappe)
../../env/bin/python -m unittest timetable_app.tests.test_migration    # repo / engine contract (no Frappe)

cd ~/frappe-bench/sites
TT_TEST_SITE=<site> ../env/bin/python -m unittest timetable_app.tests.test_integration   # app on a site
```

`test_migration` fails if the engine moves back outside the package, if a top-level module leaks into the
bench environment, or if a method / argument the app calls on `engine/solver.py` is renamed. The integration tests create
throw-away plans named `_TT Test …` and delete them afterwards.

## Week structure (per plan)

Each plan defines its own week on **Term setup**: teaching days (any of Mon–Sun), 1–12 time slots per
day with labels and times, and which days / slots are *regular* (used when a section or category lists no
allowed slots). New plans start with the original 6 × 6 week (regular Mon–Fri, slots 1–4), and plans on that
week run the original `engine/solver.py` logic unchanged. For other weeks `engine/plan_solver.py` applies the
same rules with the plan's week (the solver hard-codes six slots per day).

Slot numbers stored in the data (allowed slots, meeting slots) are `day × slots_per_day + slot`. When the week
changes, the app rewrites them, and room / faculty availability, so they keep pointing at the same day and slot;
values on removed days or slots are dropped (the user is told how many). A plan that already has timetable
versions cannot change its week — copy the plan instead.

## Faculty from the course list

Saving a section (or importing the Sections sheet) with a faculty ID that is not in the plan's Faculty list
creates that faculty member automatically, free in every slot of every teaching day, with the name taken from
the email (`juhi.tyagi@…` → "Juhi Tyagi"). Admins then adjust their availability on *Faculty availability*.

## Engine changes layered on the original solver

`engine/solver.py` and `engine/domain.py` are the original engine. The app layers these on top rather than
rewriting them:

1. **No double booking across overlapping terms** (`runner.py`, on by default per plan). `solver.py`
   only prevents a room / faculty member being double booked within the *same* term ID.
2. **Per-section room requirements** (`plan_solver.py`). `scripts/data_loader.py` builds one course per course
   code from the first row, so every section inherited section 1's room capacity and lab type.
3. **Rule weights, progress and stop** (`runner.py`): penalties scale with the plan's weights (100 =
   original values); the search runs in a helper thread so the job can report progress and stop.

Known issue in the original command line (left unchanged): `scripts/data_loader.py` does not read the current
workbook format (`required_cohorts`, `meeting_slots` on Programs, two `str[...]` typos). The app uses its own
`scenario_builder.py` and is not affected.
