"""Fail only on ruff findings that a change adds, not on findings its files already had.

Compares each changed Python file with its version at the base commit -- the file it was moved or copied from,
when it was (findings counted by rule and message, so moved lines do not count as new).

Usage, from the app root: python .github/helper/ruff_new.py <base-commit>
"""

import json
import os
import shutil
import subprocess
import sys
from collections import Counter

RUFF = [shutil.which("ruff")] if shutil.which("ruff") else ["uvx", "ruff"]


def findings(path: str, source: str | None) -> list[dict]:
	"""ruff findings for a file's text (None: the file did not exist)."""
	if source is None:
		return []
	cmd = [*RUFF, "check", "--output-format", "json", "--no-fix", "--stdin-filename", path, "-"]
	out = subprocess.run(cmd, input=source, capture_output=True, text=True, check=False)
	if out.returncode not in (0, 1):
		sys.exit(f"ruff failed on {path}: {out.stderr}")
	return json.loads(out.stdout or "[]")


def safe_repo_path(path: str) -> str | None:
	"""The path if it stays inside the repository (relative, no '..'), else None."""
	if os.path.isabs(path) or ".." in path.replace("\\", "/").split("/"):
		return None
	root = os.path.realpath(os.getcwd())
	full = os.path.realpath(os.path.join(root, path))
	return path if os.path.commonpath([root, full]) == root else None


def git(*args: str) -> subprocess.CompletedProcess:
	return subprocess.run(["git", *args], capture_output=True, text=True, check=False)


def changed_files(base: str) -> list[tuple[str, str | None]]:
	"""Each changed Python file as (path now, path at the base commit or None if it is new).

	Rename and copy detection is on, with -B so that a file whose content was replaced wholesale
	still pairs with the file it came from. Without it a move into a path that already existed --
	a module replacing a re-export shim, say -- would look like a brand new file, and every lint
	finding the moved code already had would be reported as one this change added.
	"""
	out = git(
		"diff", "-B", "-M", "--find-copies-harder", "--name-status", "--diff-filter=ACMR", base, "--", "*.py"
	).stdout
	pairs = []
	for line in out.splitlines():
		fields = line.split("\t")
		if len(fields) < 2:
			continue
		status = fields[0][0]
		if status in ("R", "C") and len(fields) >= 3:
			pairs.append((fields[2], fields[1]))
		else:
			pairs.append((fields[1], None if status == "A" else fields[1]))
	return pairs


def main(base: str) -> int:
	changed = changed_files(base)
	new_total = 0
	for raw, was in changed:
		path = safe_repo_path(raw)
		if path is None:
			print(f"skipping path outside the repository: {raw!r}")
			continue
		before = git("show", f"{base}:{was}") if was else None
		source = before.stdout if before is not None and before.returncode == 0 else None
		old = Counter((f["code"], f["message"]) for f in findings(path, source))
		with open(path) as fh:
			current = findings(path, fh.read())
		for f in current:
			key = (f["code"], f["message"])
			if old[key]:
				old[key] -= 1  # already there before this change
				continue
			new_total += 1
			row = f["location"]["row"]
			print(f"::error file={path},line={row}::{f['code']} {f['message']}")
			print(f"{path}:{row}: {f['code']} {f['message']}")
	print(f"ruff: {len(changed)} changed file(s), {new_total} new finding(s)")
	return 1 if new_total else 0


if __name__ == "__main__":
	sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "HEAD~1"))
