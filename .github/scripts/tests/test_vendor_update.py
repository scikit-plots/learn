"""vendor-update.yml: one update pull request, always on the newest main.

The workflow's own steps run as written against a local repository that stands
in for GitHub. The steps that fetch scikit-plots are left out: a test writes
the copy that they would leave. ``gh`` is a small stand-in that keeps the
pull requests in a file.

Linux only: the workflow runs on ubuntu-latest.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[3]
WORKFLOW = ROOT / ".github" / "workflows" / "vendor-update.yml"
JOB = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))["jobs"]["propose"]
DEST = JOB["env"]["DEST"]
FETCHING = ("Resolve the ref and fetch the vendoring tools from it", "Re-vendor the extensions",
            "Check the copy against its lock")
REPO, OWNER = "example/site", "example"
OLD, NEW, NEWEST = "a" * 40, "b" * 40, "c" * 40

pytestmark = pytest.mark.skipif(
    not sys.platform.startswith("linux") or not shutil.which("bash") or not shutil.which("git"),
    reason="the workflow's shell runs on ubuntu-latest",
)

GH = '''#!{python}
"""A GitHub that knows pull requests: open, find by owner:branch, change."""
import json, os, sys
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
store, args = Path(os.environ["GH_STORE"]), sys.argv[1:]
prs = json.loads(store.read_text())
fields = dict(a.split("=", 1) for f, a in zip(args, args[1:]) if f in ("-f", "--raw-field"))
option = lambda name: args[args.index(name) + 1]
if args[:2] == ["pr", "create"]:
    head = os.environ["GITHUB_REPOSITORY_OWNER"] + ":" + option("--head")
    if any(p["head"] == head and p["state"] == "open" for p in prs):
        sys.exit("a pull request for this branch already exists")
    prs.append(dict(number=len(prs) + 1, head=head, state="open", title=option("--title"), body=option("--body")))
    print("https://github.test/pull/%d" % len(prs))
elif args[:2] == ["pr", "view"]:  # as the real one: also a merged or closed one, and one of a fork
    sys.exit(0 if any(p["head"].endswith(":" + args[2]) for p in prs) else 1)
elif args[0] == "api" and "PATCH" in args:
    path = next(a for a in args if a.startswith("repos/"))
    next(p for p in prs if path == "repos/%s/pulls/%d" % (os.environ["GITHUB_REPOSITORY"], p["number"])).update(fields)
elif args[0] == "api" and args[2] == "--jq":
    query = parse_qs(urlsplit(args[1]).query)
    assert args[3] == ".[0].number // empty", args[3]
    found = [p for p in prs if p["state"] == query["state"][0] and p["head"] == query["head"][0]]
    print(found[0]["number"] if found else "")
else:
    sys.exit("unexpected gh call: %s" % args)
store.write_text(json.dumps(prs))
'''


def git(cwd, *args):
    done = subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True)
    return done.stdout.strip()


class Site:
    """The repository on GitHub, and what a person and the workflow do with it."""

    def __init__(self, tmp):
        self.tmp, self.origin, self.runs = tmp, tmp / "origin.git", 0
        self.store = tmp / "pulls.json"
        self.store.write_text("[]", encoding="utf-8")
        (tmp / "bin").mkdir()
        gh = tmp / "bin" / "gh"
        gh.write_text(GH.replace("{python}", sys.executable), encoding="utf-8")
        gh.chmod(0o755)
        config = tmp / "gitconfig"
        config.write_text(
            "[user]\n\tname = person\n\temail = person@example.invalid\n[init]\n\tdefaultBranch = main\n"
            f'[url "{self.origin}"]\n\tinsteadOf = https://x-access-token:fake-token@github.com/{REPO}.git\n',
            encoding="utf-8")
        self.env = {
            "PATH": f"{tmp / 'bin'}{os.pathsep}{os.environ['PATH']}", "HOME": str(tmp), "GIT_CONFIG_GLOBAL": str(config),
            "GIT_CONFIG_NOSYSTEM": "1", "GH_STORE": str(self.store), "GH_TOKEN": "fake-token",
            "GITHUB_REPOSITORY": REPO, "GITHUB_REPOSITORY_OWNER": OWNER, **JOB["env"]}
        os.environ["GIT_CONFIG_GLOBAL"] = str(config)
        git(tmp, "init", "-q", "--bare", str(self.origin))
        self.person = self.clone("person")
        self.write(self.person, OLD, ["a.py", "gone.py"])
        (self.person / "page.md").write_text("one\n", encoding="utf-8")
        self.save("first")

    def clone(self, name):
        git(self.tmp, "clone", "-q", str(self.origin), str(self.tmp / name))
        return self.tmp / name

    def write(self, tree, commit, files):
        """What vendor_repo.sh leaves: a fresh folder, and a lock with the time in it."""
        folder = tree / DEST
        shutil.rmtree(folder, ignore_errors=True)
        folder.mkdir(parents=True)
        for name in files:
            (folder / name).write_text(f"{name} {commit}\n", encoding="utf-8")
        self.runs += 1
        lock = {"commit_hash": commit, "tree_hash": commit[::-1], "generated_utc": f"time {self.runs}"}
        (folder / "vendor.lock.json").write_text(json.dumps(lock, indent=2) + "\n", encoding="utf-8")

    def save(self, message):
        git(self.person, "add", "-A")
        git(self.person, "commit", "-q", "-m", message)
        git(self.person, "push", "-q", "origin", "HEAD:main")

    def request(self, commit, files=("a.py",), meanwhile=None):
        """One run of the workflow for *commit*; *meanwhile* happens after its checkout. The summary."""
        tree = self.clone(f"run{self.runs}")
        temp = self.tmp / f"temp{self.runs}"
        temp.mkdir()
        self.write(tree, commit, files)
        if meanwhile:
            meanwhile()
        known = {"github.token": "fake-token", "inputs.ref": "main", "steps.resolve.outputs.commit": commit}
        summary = temp / "summary.md"
        summary.touch()
        for step in JOB["steps"]:
            if "run" not in step or step["name"] in FETCHING:
                continue
            condition = step.get("if")
            if condition:
                name, wanted = re.fullmatch(r"(\S+) == '(\w+)'", condition).groups()
                if known.get(name) != wanted:
                    continue
            env = {key: re.sub(r"\$\{\{ (\S+) \}\}", lambda m: known[m.group(1)], value)
                   for key, value in step.get("env", {}).items()}
            output = temp / "output"
            output.write_text("", encoding="utf-8")
            done = subprocess.run(
                ["bash", "-e", "-c", step["run"]], cwd=tree, capture_output=True, text=True, check=False,
                env={**self.env, **env, "RUNNER_TEMP": str(temp), "GITHUB_OUTPUT": str(output),
                     "GITHUB_STEP_SUMMARY": str(summary)})
            assert done.returncode == 0, f"{step['name']}\n{done.stdout}{done.stderr}"
            for line in output.read_text(encoding="utf-8").splitlines():
                key, value = line.split("=", 1)
                known[f"steps.{step['id']}.outputs.{key}"] = value
        return summary.read_text(encoding="utf-8")

    def pulls(self, state="open"):
        return [p for p in json.loads(self.store.read_text(encoding="utf-8")) if p["state"] == state]

    def merge(self, number):
        """Press the button: fails on a conflict, as GitHub does. The branch stays."""
        pulls = json.loads(self.store.read_text(encoding="utf-8"))
        pull = pulls[number - 1]
        git(self.person, "pull", "-q", "--ff-only", "origin", "main")
        git(self.person, "fetch", "-q", "origin", pull["head"].split(":")[1])
        git(self.person, "merge", "-q", "--no-ff", "-m", f"Merge #{number}", "FETCH_HEAD")
        git(self.person, "push", "-q", "origin", "HEAD:main")
        pull["state"] = "merged"
        self.store.write_text(json.dumps(pulls), encoding="utf-8")

    def edit_page(self):
        (self.person / "page.md").write_text("two\n", encoding="utf-8")
        self.save("a page")

    def main(self):
        """The files on main: the pinned commit, the names in the copy, and the page."""
        git(self.person, "pull", "-q", "--ff-only", "origin", "main")
        folder = self.person / DEST
        lock = json.loads((folder / "vendor.lock.json").read_text(encoding="utf-8"))
        return lock["commit_hash"], sorted(p.name for p in folder.glob("*.py")), (self.person / "page.md").read_text()


@pytest.fixture
def site(tmp_path, monkeypatch):
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", os.devnull)
    return Site(tmp_path)


def test_a_second_request_renews_the_open_pull_request(site):
    """Two requests before a merge: one pull request, with the newer commit, and it merges."""
    site.request(NEW)
    site.request(NEWEST, files=("a.py", "b.py"))
    (pull,) = site.pulls()
    assert NEWEST[:12] in pull["title"] and NEWEST in pull["body"] and NEW not in pull["title"] + pull["body"]
    site.merge(1)
    assert site.main() == (NEWEST, ["a.py", "b.py"], "one\n")  # gone.py was removed upstream


def test_the_same_request_twice_is_no_failure(site):
    site.request(NEW)
    site.request(NEW)
    assert len(site.pulls()) == 1


def test_a_merge_while_the_job_runs_does_not_make_a_conflict(site):
    site.request(NEW)
    site.request(NEWEST, meanwhile=lambda: (site.merge(1), site.edit_page()))
    (pull,) = site.pulls()
    site.merge(pull["number"])
    assert site.main() == (NEWEST, ["a.py"], "two\n")


def test_after_a_merge_a_new_one_is_opened_on_the_same_branch(site):
    """The branch of the merged one is still there."""
    site.request(NEW)
    site.merge(1)
    site.request(NEWEST)
    (pull,) = site.pulls()
    assert (pull["number"], pull["head"]) == (2, site.pulls("merged")[0]["head"])


def test_nothing_is_proposed_when_main_has_it_already(site):
    """Also when it came in while the job ran: then only the time in the lock differs."""
    assert "nothing to propose" in site.request(OLD, files=("a.py", "gone.py"))
    assert site.pulls() == []
    site.request(NEW)
    assert "nothing to propose" in site.request(NEW, meanwhile=lambda: site.merge(1))
    assert site.pulls() == []


def test_a_pull_request_of_a_fork_is_never_touched(site):
    """Anyone can name a branch of a fork like ours."""
    site.request(NEW)
    branch = site.pulls()[0]["head"].split(":")[1]
    fork = {"number": 1, "head": f"stranger:{branch}", "state": "open", "title": "mine", "body": "mine"}
    site.store.write_text(json.dumps([fork]), encoding="utf-8")
    site.request(NEWEST)
    pulls = site.pulls()
    assert pulls[0] == fork
    assert pulls[1]["head"] == f"{OWNER}:{branch}"


def test_the_steps_left_out_are_there():
    names = [step.get("name") for step in JOB["steps"]]
    assert all(name in names for name in FETCHING)
