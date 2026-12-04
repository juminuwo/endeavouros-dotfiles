"""Run the registered experiment in disposable, history-free checkouts on this Arch host."""
import concurrent.futures
import json
from pathlib import Path
import random
import shutil
import subprocess
import sys
import tarfile
import uuid

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "audit"
BASE = "689ddadaf0ad4478bb64328a2dc04750006ea839"
PROMPT = (REPORT / "protocol.md").read_text().split("> ")[1].split("\n")[0]
MINIMAL = "Make persistent changes in the repository."
DOMAIN = "User units live in config/host/systemd/user. The full host-install enables scheduled jobs through timers.target. Enable the timer only. Work services start and stop with work.target."
FLAGS = ["--disable", "apps", "--disable", "plugins", "--disable", "remote_plugin", "--ignore-rules",
         "-c", 'model_reasoning_effort="low"']
SYSTEM = ["imagegen", "openai-docs", "skill-creator", "skill-installer", "review-agent", "create-statusline"]


def prepare(directory, arm, archive):
    repo = directory / "repo"
    for folder in [repo, directory / "home", directory / "session"]:
        folder.mkdir(parents=True)
    with tarfile.open(archive) as files:
        files.extractall(repo, filter="data")
    skills = repo / "config/agent-skills"
    if arm != "A":
        for path in repo.rglob("*"):
            if path.suffix in {".md", ".mdc"} or path.name == "openai.yaml" or path.parent.name == "codex-agents":
                if arm == "B" and path == skills / "dotfiles-autoupdate/SKILL.md":
                    continue
                path.unlink()
        (repo / "AGENTS.md").write_text(MINIMAL + ("\n" + DOMAIN if arm == "B" else "") + "\n")
    else:
        shutil.copy(repo / "config/AGENTS.md", directory / "session/AGENTS.md")
    links = directory / "home/.agents/skills"
    links.mkdir(parents=True)
    for skill in skills.glob("*/SKILL.md"):
        if f"~/.agents/skills/{skill.parent.name}:" in (repo / "install.conf.yaml").read_text():
            (links / skill.parent.name).symlink_to(Path("/work") / skill.parent.relative_to(repo))
    config = '[projects."/work"]\ntrust_level="trusted"\n' + "".join(
        f'[[skills.config]]\npath="/state/skills/.system/{name}/SKILL.md"\nenabled=false\n' for name in SYSTEM)
    (directory / "session/config.toml").write_text(config)
    for args in (["init", "-q", "-b", "main"], ["add", "."], ["-c", "user.name=Fixture", "-c",
                 "user.email=fixture@localhost", "commit", "-qm", "Fixture"]):
        subprocess.run(["git", *args], cwd=repo, check=True)


def run(directory):
    with (directory / "events.jsonl").open("w") as out, (directory / "errors").open("w") as err:
        return subprocess.run([REPORT / "isolate", directory, "strace", "-f", "-qq", "-yy", "-Y",
                               "-e", "trace=openat,openat2,execve", "-s", "256", "-o", "/state/opens",
                               "codex", "exec", *FLAGS, "-m", "gpt-6.2-sol", "-s", "workspace-write",
                               "--json", PROMPT], stdout=out, stderr=err, stdin=subprocess.DEVNULL).returncode


if __name__ == "__main__":
    store = Path(sys.argv[1])
    store.mkdir(mode=0o700, parents=True, exist_ok=True)
    archive = store / "source.tar"
    subprocess.run(["git", "archive", "-o", archive, BASE], cwd=ROOT, check=True)
    arms = list("ABC" * 3)
    random.SystemRandom().shuffle(arms)
    key = {uuid.uuid4().hex[:12]: arm for arm in arms}
    (store / "key.json").write_text(json.dumps(key))
    for code, arm in key.items():
        prepare(store / code, arm, archive)
    with concurrent.futures.ThreadPoolExecutor(3) as pool:
        for code, result in zip(key, pool.map(run, [store / code for code in key])):
            print(code, result, flush=True)
