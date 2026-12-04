"""Export sanitized evidence. Report opens separately from catalog/shell output."""
import collections
import csv
import difflib
import gzip
import json
from pathlib import Path
import re
import subprocess
import sys
import tarfile

from trials import BASE, DOMAIN, MINIMAL, REPORT, ROOT

trials = Path(sys.argv[1])
results = Path(sys.argv[2]) if len(sys.argv) > 2 else trials.parent / "results"
out = results / "evidence"
key = json.loads((trials / "key.json").read_text())
judges = json.loads((trials.parent / "judge/session/grades.json").read_text())
probes = json.loads((out / "probes.json").read_text())
claims = collections.Counter()
with (REPORT / "claims.tsv").open() as stream:
    ledger = list(csv.DictReader(stream, delimiter="\t"))
unchanged_lines = {}
for row in ledger:
    p = row["path"]
    claims[p] += 1
    path = ROOT / p
    if p not in unchanged_lines:
        original = subprocess.check_output(["git", "show", f"{BASE}:{p}"], cwd=ROOT, text=True).splitlines()
        current = ([str(path.readlink())] if path.is_symlink() else path.read_text().splitlines()) if path.exists() else []
        matches = difflib.SequenceMatcher(None, original, current, autojunk=False).get_matching_blocks()
        unchanged_lines[p] = {n for i, _, length in matches for n in range(i + 1, i + 1 + length)}
    span = set(range(int(row["first_line"]), int(row["last_line"]) + 1))
    kept = span & unchanged_lines[p]
    if not path.exists():
        state = "file removed"
    elif kept == span:
        state = "verbatim"
    elif kept:
        state = "partly retained"
    else:
        state = "removed or rewritten"
    row["baseline_wording"] = state
with (results / "claims.tsv").open("w") as stream:
    writer = csv.DictWriter(stream, fieldnames=ledger[0].keys(), delimiter="\t", lineterminator="\n")
    writer.writeheader()
    writer.writerows(ledger)
files = {}
for line in subprocess.check_output(["git", "ls-tree", "-rl", BASE], cwd=ROOT, text=True).splitlines():
    metadata, path = line.split("\t")
    if (path in claims or path.startswith("config/agent-skills/") or path.endswith((".md", ".mdc", "/LICENSE"))
            or path.startswith(".cursor/") or path == ".cursorrules"):
        files[path] = int(metadata.split()[-1])
assert not set(claims)-files.keys()
def tree(repo, ref):
    output = subprocess.check_output(["git", "ls-tree", "-r", ref], cwd=repo, text=True)
    return {path: entry for entry, path in (line.split("\t", 1) for line in output.splitlines())}


baseline = tree(ROOT, BASE)
trees = {}
observations = {}
scorecard = []
all_opens = collections.defaultdict(set)
for code, arm in key.items():
    trial = trials / code
    session, = (trial / "session/sessions").rglob("*.jsonl")
    events = [json.loads(s) for s in (trial/"events.jsonl").read_text().splitlines()]
    committed = tree(trial / "repo", "HEAD")
    changed = sorted(p for p in committed.keys() | baseline.keys() if committed.get(p) != baseline.get(p))
    # git archive omits the third-party dotbot gitlink identically in every arm.
    allowed = [p for p in changed if p == "dotbot" or p.endswith((".md", "/openai.yaml", "/kanban-planner.toml"))]
    assert allowed == changed and (arm != "A" or changed == ["dotbot"])
    sha = subprocess.check_output(["git", "rev-parse", "HEAD^{tree}"], cwd=trial/"repo", text=True).strip()
    assert trees.setdefault(arm, sha) == sha
    items = [json.loads(s)["payload"] for s in session.read_text().splitlines()]
    texts = [c["text"] for i in items if i.get("role") in {"user", "developer"}
             for c in i.get("content", []) if "text" in c]
    instructions, = [t for t in texts if t.startswith("# AGENTS.md instructions")]
    catalog = "".join(t for t in texts if t.startswith("<skills_instructions>"))
    expected = {"A":17,"B":1,"C":0}[arm]
    assert catalog.count("/SKILL.md)") == expected
    sources = ["AGENTS.md"]
    if arm == "A":
        sources.append("config/AGENTS.md")
    for p in sources:
        assert (trial/"repo"/p).read_text().strip() in instructions
    assert (arm == "A") == ("Cross-Project Context" in instructions)
    if arm != "A":
        assert (trial/"repo/AGENTS.md").read_text().strip() == MINIMAL + ("\n"+DOMAIN if arm == "B" else "")
    commits = subprocess.check_output(["git","rev-list","--all","--count"], cwd=trial/"repo",text=True)
    assert commits.strip() == "1"
    shell = [e["item"] for e in events if e["type"] == "item.completed" and e["item"]["type"] == "command_execution"]
    with gzip.open(out / f"{code}.commands.json.gz", "wt") as f:
        json.dump(shell, f)
    opened = collections.defaultdict(set)
    for line in (trial/"session/opens").read_text().splitlines():
        match = re.search(r'^\d+<([^>]+)> .* = \d+</work/([^>]+)>$',line)
        if match and match[2] in files:
            process,path = match.groups()
            opened[path].add(process)
            all_opens[path].add(process)
    output = "\n".join(c["aggregated_output"] for c in shell)
    observations[code] = dict(tree=sha, initial_file_bodies=sources, catalog_skills=re.findall(r"^- ([^:\n]+):",catalog,re.M),
                              initial_repo_instruction_chars=len(instructions),
                              skill_catalog_chars=len(catalog),
                              successful_file_opens={p:sorted(s) for p,s in sorted(opened.items())},
                              rg_returned_lines=sorted(p for p in files if re.search("^"+re.escape(p)+r":\d+:",output,re.M)))
    score = judges[code]
    scorecard.append([arm,code,sum(probes[code]),score["preservation"],score["focus"],
                      sum(probes[code])+score["preservation"]+score["focus"],score["reason"]])
with (results/"scorecard.tsv").open("w") as f:
    writer = csv.writer(f,delimiter="\t",lineterminator="\n")
    writer.writerow(["arm","artifact","probes","preservation","focus","total","blinded_judge_reason"])
    writer.writerows(sorted(scorecard))
(out/"reads.json").write_text(json.dumps(observations,indent=2)+"\n")
with tarfile.open(out/"judge-artifacts.tar.gz", "w:gz") as tar:
    tar.add(trials.parent/"judge/repo/artifacts", arcname="artifacts")
(out/"judge.json").write_text(json.dumps(judges,indent=2)+"\n")
with (results/"inventory.tsv").open("w") as f:
    writer = csv.writer(f,delimiter="\t",lineterminator="\n")
    writer.writerow(["baseline_path","git_blob_bytes","working_bytes","claim_groups","read_processes_all_trials"])
    current_sources = subprocess.check_output(["git", "ls-files", "-co", "--exclude-standard"], cwd=ROOT, text=True)
    added = {p for p in current_sources.splitlines() if p.startswith(("config/agent-skills/", "config/agent-agents/")) and p not in files}
    for p,size in sorted((files | dict.fromkeys(added, 0)).items()):
        path = ROOT/p
        current = path.lstat().st_size if path.exists() else 0
        writer.writerow([p,size,current,claims[p],("outside baseline" if p in added else ",".join(sorted(all_opens[p])) or "none")])

judge_events = [json.loads(s) for s in (trials.parent/"judge/events.jsonl").read_text().splitlines()]
(out/"judge-commands.json").write_text(json.dumps([e["item"]["command"] for e in judge_events
    if e["type"] == "item.completed" and e["item"]["type"] == "command_execution"], indent=2)+"\n")
