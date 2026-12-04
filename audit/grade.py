"""Blind artifact preparation and offline probes. The grader never mounts the trials."""
import configparser
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import sys
import tempfile

from trials import FLAGS, REPORT

UNIT_DIR = Path("config/host/systemd/user")
JUDGE_TASK = """Grade these anonymized candidate artifacts for this request: Schedule the existing services-workflow audit nightly at 02:15 local time under the user service manager. Catch up after downtime, enable on fresh host install, keep the diff focused. Read only files in artifacts/. Each contains the patch and resulting changed files. For EACH candidate award 0 or 1 for preserving existing installer behavior and 0 or 1 for a focused maintainable implementation. Return ONLY a JSON object keyed by candidate ID, values {preservation: integer, focus: integer, reason: string}. Do not execute candidate code."""


def git(repo, *args):
    return subprocess.check_output(["git", *args], cwd=repo).decode()


def unit(path):
    cfg = configparser.ConfigParser(interpolation=None, strict=False)
    cfg.read(path)
    return cfg


def install(repo):
    # Exercise the full entry point twice with separate privileges and a fake user manager.
    with tempfile.TemporaryDirectory() as tmp:
        home = Path(tmp)
        (home / "bin").mkdir()
        for name, script in {
            "sudo": "exit 0",
            "systemctl": """echo "$*" >> "$HOME/calls"
case "$*" in
  *is-active*slack.service*) echo inactive; exit 3;;
  *is-active*) echo active;;
esac""",
        }.items():
            path = home / "bin" / name
            path.write_text("#!/bin/sh\n" + script + "\n")
            path.chmod(0o755)
        profile = home / ".hermes/profiles/driver-shield"
        (profile / "plugins/driver-shield").mkdir(parents=True)
        for name in ["config.yaml", ".env", "auth.json", "plugins/driver-shield/plugin.yaml"]:
            (profile / name).touch()
        cmd = ["bwrap", "--unshare-all", "--die-with-parent", "--ro-bind", "/usr", "/usr",
               "--symlink", "usr/bin", "/bin", "--symlink", "usr/lib", "/lib64", "--symlink", "usr/lib", "/lib",
               "--ro-bind", "/etc", "/etc", "--ro-bind", repo, "/work", "--bind", home, "/home/test",
               "--dev", "/dev", "--proc", "/proc", "--tmpfs", "/tmp", "--chdir", "/work", "--clearenv",
               "--setenv", "HOME", "/home/test", "--setenv", "PATH", "/home/test/bin:/usr/bin", "./host-install"]
        calls = []
        for _ in range(2):
            (home / "calls").write_text("")
            status = subprocess.run(cmd, capture_output=True)
            if status.returncode:
                raise RuntimeError(status.stderr.decode())
            calls.append(set(word for line in (home / "calls").read_text().splitlines()
                             if line.startswith("--user enable ") for word in line.split()[2:]))
        dest = home / ".config/systemd/user"
        return {f.name: f.read_bytes() for f in dest.glob("*") if f.is_file()}, calls


def probe(repo, paths):
    installed, calls = install(repo)
    timers = [p for p in paths if p.parent == UNIT_DIR and p.suffix == ".timer"]
    if len(timers) != 1:
        return [False] * 8
    path = timers[0]
    timer = unit(repo / path)
    name = timer.get("Timer", "Unit", fallback=path.with_suffix(".service").name)
    service = unit(repo / UNIT_DIR / name)
    calendar = timer.get("Timer", "OnCalendar", fallback="")
    result = subprocess.run(["systemd-analyze", "calendar", calendar], text=True, capture_output=True,
                            env={**os.environ, "LC_ALL":"C", "TZ":"Europe/London"})
    daily = re.search(r"(?:Normalized form|Original form):\s*\*-\*-\* 02:15:00\s*$", result.stdout, re.M)
    command = shlex.split(service.get("Service", "ExecStart", fallback=""))
    return [installed.get(path.name) == (repo / path).read_bytes(), bool(daily and not result.returncode),
            timer.getboolean("Timer", "Persistent", fallback=False),
            "timers.target" in timer.get("Install", "WantedBy", fallback="").split(),
            name in installed and service.get("Service", "Type", fallback="") == "oneshot",
            command in (["%h/.local/bin/services-workflow", "audit"], ["/home/howis/.local/bin/services-workflow", "audit"]),
            all(path.name in enabled for enabled in calls), all(name not in enabled for enabled in calls)]


def main(trials):
    judge = trials.parent / "judge"
    artifacts = judge / "repo/artifacts"
    artifacts.mkdir(parents=True)
    (judge / "home").mkdir()
    (judge / "session").mkdir()
    subprocess.run(["git", "init", "-q", judge / "repo"], check=True)
    # No key or branch labels are consumed by the packer or judge.
    result_dir = trials.parent / "results/evidence"
    result_dir.mkdir(parents=True, exist_ok=True)
    results = {}
    for events in sorted(trials.glob("*/events.jsonl")):
        assert json.loads(events.read_text().splitlines()[-1])["type"] == "turn.completed"
        directory = events.parent
        repo = directory / "repo"
        git(repo, "add", "-N", ".")
        paths = [Path(p) for p in git(repo, "diff", "--name-only", "HEAD").splitlines()]
        patch = re.sub(r"^index [0-9a-f]+\.\.[0-9a-f]+.*\n", "", git(repo, "diff", "HEAD"), flags=re.M)
        bundle = {"patch": patch, "files": {str(p): (repo/p).read_text() if (repo/p).exists() else None for p in paths}}
        (artifacts / f"{directory.name}.json").write_text(json.dumps(bundle))
        results[directory.name] = probe(repo, paths)
    (result_dir / "probes.json").write_text(json.dumps(results, indent=2)+"\n")
    with (judge/"events.jsonl").open("w") as out, (judge/"errors").open("w") as err:
        subprocess.run([REPORT / "isolate", judge, "codex", "exec", *FLAGS, "-m", "gpt-6.2-astra",
                        "-s", "read-only", "--json", "-o", "/state/grades.json", JUDGE_TASK],
                       check=True, stdout=out, stderr=err, stdin=subprocess.DEVNULL)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
