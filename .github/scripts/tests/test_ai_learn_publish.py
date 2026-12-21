# .github/scripts/tests/test_ai_learn_publish.py
#
# SPDX-License-Identifier: BSD-3-Clause
"""
.github/workflows/ai-learn-publish.yml: run its own shell steps end to end.

Each ``run:`` step of the ``plan`` and ``open-pull-request`` jobs is executed as
written, in order, against a local bare repository standing in for GitHub. The
repository holds this checkout's real ``docs/source/learn-ai`` content and its
vendored extension, so the real planner, materializer and drift list run on
real data. ``gh`` is a recording stand-in, ``uses:`` steps are emulated
(checkout = clone, artifact = file copy) and the dependency install is skipped
(Jinja2 must already be installed). A ``${{ }}`` expression the test does not
know fails the test, so the workflow cannot grow an input the test ignores.

Run::

    python -m pytest .github/scripts/tests

Linux only, like the workflow (bash, GNU tools, git).
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import stat
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

REPO = Path(__file__).resolve().parents[3]
WORKFLOW = REPO / ".github" / "workflows" / "ai-learn-publish.yml"
SKIPPED_STEPS = {"Install the materializer's dependency"}  # already installed here
EXPRESSION = re.compile(r"\$\{\{\s*([^}]+?)\s*\}\}")
COPIED = (".github", "docs/source/learn-ai", "docs/source/scikitplot")

pytestmark = pytest.mark.skipif(
    not sys.platform.startswith("linux") or not shutil.which("bash") or not shutil.which("git"),
    reason="the workflow's shell runs on ubuntu-latest (bash, GNU tools, git)",
)

FAKE_GH = """#!/usr/bin/env bash
# Recording stand-in for the GitHub CLI.
printf '%s\\n' "$*" >> "$FAKE_GH_LOG"
case "$1 $2" in
  "pr list") printf '%s\\n' "${FAKE_GH_PR_LIST:-}" ;;
  "pr create")
    for ((i = 1; i <= $#; i++)); do
      if [ "${!i}" = "--body-file" ]; then j=$((i + 1)); cp "${!j}" "$FAKE_GH_BODY"; fi
    done
    echo "https://github.com/scikit-plots/learn/pull/99" ;;
  "auth setup-git") ;;
  *) echo "unexpected gh call: $*" >&2; exit 2 ;;
esac
"""


def _git(cwd: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@t", *args],
        cwd=cwd,
        check=True,
        capture_output=True,
        text=True,
    ).stdout


class Runner:
    """Run one job's steps with GitHub's files and expressions emulated."""

    def __init__(self, tmp: Path, origin: Path, inputs: dict[str, str]):
        self.tmp, self.origin, self.inputs = tmp, origin, inputs
        (tmp / "home").mkdir(parents=True, exist_ok=True)
        self.bin = tmp / "bin"
        self.bin.mkdir()
        gh = self.bin / "gh"
        gh.write_text(FAKE_GH, encoding="utf-8")
        gh.chmod(gh.stat().st_mode | stat.S_IEXEC)
        (self.bin / "python").symlink_to(sys.executable)
        self.gh_log, self.body = tmp / "gh.log", tmp / "pr-body.md"
        self.gh_log.touch()
        self.gh_pr_list = ""
        self.needs: dict[str, str] = {}
        #: Step name -> callable(workdir) run just before that step (fault injection).
        self.before: dict = {}
        self.workflow = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))

    def gh_calls(self) -> list[str]:
        return self.gh_log.read_text(encoding="utf-8").splitlines()

    def _expand(self, text: str, outputs: dict, temp: Path) -> str:
        def value(match: re.Match) -> str:
            expr = match.group(1)
            known = {
                "github.token": "fake-token",
                "github.repository": "scikit-plots/learn",
                "github.event.repository.default_branch": "main",
                "runner.temp": str(temp),
                "inputs.request_id": self.inputs["request_id"],
                "inputs.request_json": self.inputs["request_json"],
            }
            if expr in known:
                return known[expr]
            step = re.fullmatch(r"steps\.([\w-]+)\.outputs\.([\w-]+)", expr)
            if step:
                return outputs.get(step.group(1), {}).get(step.group(2), "")
            need = re.fullmatch(r"needs\.plan\.outputs\.([\w-]+)", expr)
            if need:
                return self.needs.get(need.group(1), "")
            raise AssertionError(f"the test does not know the expression {expr!r}")

        return EXPRESSION.sub(value, text)

    def run(self, job_name: str) -> dict:
        job = self.workflow["jobs"][job_name]
        workdir, temp = self.tmp / job_name, self.tmp / f"{job_name}-temp"
        temp.mkdir()
        files = {name: temp / f"github_{name}" for name in ("output", "env", "step_summary")}
        for path in files.values():
            path.touch()
        outputs: dict[str, dict[str, str]] = {}
        extra_env: dict[str, str] = {}
        base_env = {
            k: str(v)
            for k, v in {**(self.workflow.get("env") or {}), **(job.get("env") or {})}.items()
        }
        for step in job["steps"]:
            condition = step.get("if")
            if condition:
                assert condition == "steps.terminal.outputs.done != 'true'", condition
                if outputs.get("terminal", {}).get("done") == "true":
                    continue
            if "uses" in step:
                self._emulate(step["uses"], workdir, temp, step.get("with") or {}, outputs)
                continue
            if step.get("name") in SKIPPED_STEPS:
                continue
            if step.get("name") in self.before:
                self.before[step["name"]](workdir)
            files["output"].write_text("", encoding="utf-8")
            env = {
                **os.environ,
                "PATH": f"{self.bin}{os.pathsep}{os.environ['PATH']}",
                "RUNNER_TEMP": str(temp),
                "GITHUB_OUTPUT": str(files["output"]),
                "GITHUB_ENV": str(files["env"]),
                "GITHUB_STEP_SUMMARY": str(files["step_summary"]),
                "FAKE_GH_LOG": str(self.gh_log),
                "FAKE_GH_PR_LIST": self.gh_pr_list,
                "FAKE_GH_BODY": str(self.body),
                "HOME": str(self.tmp / "home"),
                "GIT_CONFIG_NOSYSTEM": "1",
                **extra_env,
            }
            for key, raw in {**base_env, **(step.get("env") or {})}.items():
                env[key] = self._expand(str(raw), outputs, temp)
            script = self._expand(step["run"], outputs, temp)
            proc = subprocess.run(
                ["bash", "-e", "-c", script],
                check=False,
                cwd=workdir,
                env=env,
                capture_output=True,
                text=True,
            )
            if proc.returncode != 0:
                return {"ok": False, "error": f"{step.get('name')}: {proc.stdout}{proc.stderr}",
                        "outputs": outputs, "summary": ""}
            if step.get("id"):
                outputs[step["id"]] = dict(
                    line.split("=", 1)
                    for line in files["output"].read_text(encoding="utf-8").splitlines()
                    if "=" in line
                )
            for line in files["env"].read_text(encoding="utf-8").splitlines():
                key, _, value = line.partition("=")
                extra_env[key] = value
        return {"ok": True, "error": "", "outputs": outputs,
                "summary": files["step_summary"].read_text(encoding="utf-8")}

    def _emulate(self, uses: str, workdir: Path, temp: Path, with_: dict, outputs: dict) -> None:
        if uses.startswith("actions/checkout@"):
            subprocess.run(
                ["git", "clone", "-q", "--branch", "main", str(self.origin), str(workdir)],
                check=True,
            )
        elif uses.startswith("actions/upload-artifact@"):
            # Upload exactly what `path:` names: a folder, or a single file.
            source = Path(self._expand(with_["path"], outputs, temp))
            if source.is_dir():
                shutil.copytree(source, self.tmp / "artifact")
            else:
                (self.tmp / "artifact").mkdir()
                shutil.copyfile(source, self.tmp / "artifact" / source.name)
        elif uses.startswith("actions/download-artifact@"):
            shutil.copytree(self.tmp / "artifact", Path(self._expand(with_["path"], outputs, temp)))
        elif not uses.startswith("actions/setup-python@"):
            raise AssertionError(f"the test does not emulate {uses}")

    def publish(self) -> tuple[dict, dict | None]:
        plan = self.run("plan")
        if not plan["ok"] or plan["outputs"]["terminal"]["done"] == "true":
            return plan, None
        self.needs = {
            "done": plan["outputs"]["terminal"]["done"],
            "branch": plan["outputs"]["terminal"]["branch"],
            "short_id": plan["outputs"]["terminal"]["short_id"],
            "title": plan["outputs"]["meta"]["title"],
        }
        return plan, self.run("open-pull-request")


def _revision(work: Path) -> str:
    code = (
        "import sys; sys.path.insert(0, 'docs/source');"
        "from scikitplot._externals._sphinx_ext._sphinx_ai_learn._materialize import load_content_tree;"
        "print(load_content_tree('docs/source/learn-ai').catalog['revision'])"
    )
    return subprocess.run(
        [sys.executable, "-c", code], cwd=work, check=True, capture_output=True, text=True
    ).stdout.strip()


def _request(revision: str) -> dict:
    return {
        "contract": "learn.publication-request.v1",
        "action": "publish",
        "base_revision": revision,
        "created_at": "2026-12-22T00:00:00Z",
        "artifact_id": "auto",
        "author": "community",
        "default_enabled": False,
        "draft": {
            "contract": "learn.record-creation-draft.v1",
            "kind": "topic",
            "title": "Workflow test topic about isotonic calibration curves",
            "summary": "A topic created only by the publication workflow's test.",
            "domains": ["machine-learning"],
            "sections": [{"id": "key-ideas", "title": "Key ideas", "body": "Monotone fits."}],
            "evidence_gaps": [],
            "related_questions": [],
            "provenance": {
                "authorship": "ai-generated",
                "model": "stub/test",
                "generated_at": "2026-12-22T00:00:00.000Z",
                "base_revision": revision,
                "context_ids": [],
            },
        },
    }


@pytest.fixture
def site(tmp_path: Path):
    """A committed copy of the publication inputs, a bare origin, its revision."""
    work = tmp_path / "seed"
    for rel in COPIED:
        shutil.copytree(REPO / rel, work / rel, ignore=shutil.ignore_patterns("__pycache__"))
    _git(work, "init", "-q", "-b", "main")
    _git(work, "add", "-A")
    _git(work, "commit", "-q", "-m", "seed")
    origin = tmp_path / "origin.git"
    _git(tmp_path, "clone", "-q", "--bare", str(work), str(origin))
    return work, origin, _revision(work)


def _runner(tmp: Path, origin: Path, request: dict, *, request_id: str | None = None):
    raw = json.dumps(request, sort_keys=True, separators=(",", ":"))
    digest = hashlib.sha256(raw.encode("utf-8")).hexdigest()
    return Runner(tmp, origin, {"request_id": request_id or digest, "request_json": raw}), digest


def test_a_request_becomes_one_pull_request_of_canonical_json(tmp_path, site):
    _, origin, revision = site
    runner, digest = _runner(tmp_path / "run", origin, _request(revision))
    plan, pr = runner.publish()
    assert plan["ok"], plan["error"]
    assert pr["ok"], pr["error"]
    branch = f"ai-learn/{digest[:20]}"
    changed = _git(origin, "diff", "--name-only", "main", branch).split()
    assert changed and all(re.fullmatch(r"docs/source/learn-ai/.+\.json", n) for n in changed)
    (create,) = [c for c in runner.gh_calls() if c.startswith("pr create")]
    assert "--draft" not in create and "--base main" in create and f"--head {branch}" in create
    body = runner.body.read_text(encoding="utf-8")
    assert "None: the catalog is still at" in body  # drafted against the current catalog


def test_the_pull_request_lists_what_changed_since_the_draft(tmp_path, site):
    work, origin, revision = site
    page = work / "docs/source/learn-ai/index.json"
    data = json.loads(page.read_text(encoding="utf-8"))
    data["title"] = data.get("title", "AI Learn") + " (edited after the draft)"
    page.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    _git(work, "commit", "-qam", "edit after the draft")
    _git(work, "push", "-q", str(origin), "main")
    runner, _ = _runner(tmp_path / "run", origin, _request(revision))
    plan, pr = runner.publish()
    assert plan["ok"] and pr["ok"], plan["error"] + (pr or {}).get("error", "")
    body = runner.body.read_text(encoding="utf-8")
    assert f"Generated against `{revision}`" in body
    assert "index.json (changed)" in body


def test_a_request_with_a_review_already_does_nothing(tmp_path, site):
    _, origin, revision = site
    runner, _ = _runner(tmp_path / "run", origin, _request(revision))
    runner.gh_pr_list = "https://github.com/scikit-plots/learn/pull/3"
    plan, pr = runner.publish()
    assert plan["ok"] and plan["outputs"]["terminal"]["done"] == "true" and pr is None
    assert not [c for c in runner.gh_calls() if c.startswith("pr create")]


@pytest.mark.parametrize("bad_id", ["0" * 64, "not-hex"])
def test_a_request_id_that_does_not_name_the_bytes_stops_the_plan(tmp_path, site, bad_id):
    _, origin, revision = site
    runner, _ = _runner(tmp_path / "run", origin, _request(revision), request_id=bad_id)
    plan, pr = runner.publish()
    assert not plan["ok"] and pr is None


@pytest.mark.parametrize("bad_id", ["not-hex", "a" * 20 + "/../../main" + "a" * 33])
def test_a_malformed_request_id_stops_before_it_reaches_a_branch_name(tmp_path, site, bad_id):
    _, origin, revision = site
    runner, _ = _runner(tmp_path / "run", origin, _request(revision), request_id=bad_id)
    plan, _ = runner.publish()
    assert not plan["ok"] and "64 lowercase hex" in plan["error"]
    assert runner.gh_calls() == []  # never used in a gh query


def test_the_plan_stops_on_any_change_outside_canonical_json(tmp_path, site):
    _, origin, revision = site
    runner, _ = _runner(tmp_path / "run", origin, _request(revision))
    # A defect that writes beside the content must stop the run, not be dropped.
    runner.before["Refuse any change outside canonical JSON"] = lambda work: (
        work / "docs/source/conf.py"
    ).write_text("x = 1\n", encoding="utf-8")
    plan, pr = runner.publish()
    assert not plan["ok"] and "outside docs/source/learn-ai/*.json" in plan["error"]
    assert pr is None


def test_a_rerun_reuses_its_own_branch_and_refuses_a_different_one(tmp_path, site):
    _, origin, revision = site
    first, digest = _runner(tmp_path / "first", origin, _request(revision))
    plan, pr = first.publish()
    assert plan["ok"] and pr["ok"], plan["error"] + pr["error"]
    again, _ = _runner(tmp_path / "again", origin, _request(revision))
    _, pr = again.publish()
    assert pr["ok"] and "Reusing the identical branch" in pr["summary"]
    clone = tmp_path / "intruder"
    _git(tmp_path, "clone", "-q", "--branch", f"ai-learn/{digest[:20]}", str(origin), str(clone))
    (clone / "docs/source/learn-ai/index.json").write_text("{}\n", encoding="utf-8")
    _git(clone, "commit", "-qam", "other")
    _git(clone, "push", "-q", "origin", "HEAD")
    third, _ = _runner(tmp_path / "third", origin, _request(revision))
    _, refused = third.publish()
    assert not refused["ok"] and "different content" in refused["error"]


def test_the_write_job_refuses_a_patch_outside_canonical_json(tmp_path, site):
    _, origin, revision = site
    runner, _ = _runner(tmp_path / "run", origin, _request(revision))
    plan = runner.run("plan")
    assert plan["ok"], plan["error"]
    (tmp_path / "run" / "artifact" / "publication.patch").write_text(
        "diff --git a/conf.py b/conf.py\nnew file mode 100644\n"
        "--- /dev/null\n+++ b/conf.py\n@@ -0,0 +1 @@\n+print('x')\n",
        encoding="utf-8",
    )
    runner.needs = {
        "done": "false",
        "branch": plan["outputs"]["terminal"]["branch"],
        "short_id": plan["outputs"]["terminal"]["short_id"],
        "title": plan["outputs"]["meta"]["title"],
    }
    pr = runner.run("open-pull-request")
    assert not pr["ok"] and "only docs/source/learn-ai/*.json" in pr["error"]
    assert "ai-learn/" not in _git(origin, "branch", "--list")


def test_jobs_keep_code_and_write_access_apart():
    jobs = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))["jobs"]
    assert jobs["plan"]["permissions"] == {"contents": "read", "pull-requests": "read"}
    assert jobs["open-pull-request"]["permissions"] == {
        "contents": "write",
        "pull-requests": "write",
    }
    writer = "\n".join(s.get("run", "") for s in jobs["open-pull-request"]["steps"])
    assert not re.search(r"\b(python3?|pip)\b|\.github/|docs/source/scikitplot", writer)
    actions = [s["uses"].split("@")[0] for s in jobs["open-pull-request"]["steps"] if "uses" in s]
    assert actions == ["actions/checkout", "actions/download-artifact"]
