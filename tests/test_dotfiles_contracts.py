"""Check the configuration installed by Dotbot, systemd and i3."""

import os
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]
USER_UNITS = ROOT / "config/host/systemd/user"


def manifest_links():
    steps = yaml.safe_load((ROOT / "install.conf.yaml").read_text())
    links = {}
    for step in steps:
        for dest, options in step.get("link", {}).items():
            source = options["path"] if isinstance(options, dict) else options
            links[dest] = ROOT / source
    return links


def unit_targets(unit, section, key):
    """Read list assignments in the unit then lexically ordered drop-ins."""
    values = set()
    for source in [unit, *sorted(unit.with_name(unit.name + ".d").glob("*.conf"))]:
        active = None
        content = source.read_text().replace("\\\n", " ")
        for line in map(str.strip, content.splitlines()):
            if line.startswith("["):
                active = line
            field, sep, value = line.partition("=")
            if active == f"[{section}]" and sep and field.strip() == key:
                if value.strip():
                    values.update(value.split())
                else:
                    values.clear()
    return values


# Skip quoted i3 criteria so workspace-looking window titles and character
# classes in regular expressions do not become command arguments.
WINDOW_RULE = re.compile(r'^\s*(assign|for_window)\s+\[(?:[^\]"\\]|\\.|"(?:[^"\\]|\\.)*")*\]\s*(.*)$')
WORKSPACE_ARG = r'(?:"[^"]*"|[^\s,;]+)'
MOVE_WORKSPACE = re.compile(
    rf'(?:^|[,;])\s*move\s+(?:(?:container|window)\s+)?(?:to\s+)?'
    rf'workspace\s+(?:(?:number|--no-auto-back-and-forth)\s+)*({WORKSPACE_ARG})'
)
ASSIGN_WORKSPACE = re.compile(rf'^(?:→\s*)?(?:workspace\s+)?(?:number\s+)?({WORKSPACE_ARG})')


def reserved_placements(config):
    variables = {}
    for raw in config.replace("\\\n", " ").splitlines():
        line = raw.strip()
        if line.startswith("set "):
            parts = line.split(None, 2)
            if len(parts) == 3:
                variables[parts[1]] = parts[2].strip('"')
            continue
        rule = WINDOW_RULE.match(line)
        if not rule:
            continue
        command, args = rule.groups()
        pattern = ASSIGN_WORKSPACE if command == "assign" else MOVE_WORKSPACE
        for match in pattern.finditer(args):
            name = match[1].strip('"')
            name = variables.get(name, name)
            if re.match(r"^[67](?:$|:)", name):
                yield raw
                break


class DotfilesContracts(unittest.TestCase):
    def test_desktop_session_dependency_is_in_portable_package_manifest(self):
        packages = (ROOT / "config/packages-aur.txt").read_text().splitlines()
        self.assertIn("i3-resurrect", packages, "Full desktop saves require i3-resurrect")

    def test_grok_build_local_setup(self):
        packages = (ROOT / "config/packages-aur.txt").read_text().splitlines()
        self.assertIn("spacex-grok-build", packages)
        self.assertNotIn("cursor-bin", packages)
        links = manifest_links()
        self.assertEqual(links["~/.claude/agents/kanban-planner.md"],
                         ROOT / "config/agent-agents/kanban-planner.md")
        self.assertFalse(any(dest.startswith("~/.cursor/skills-cursor/") for dest in links))

    def test_executable_links(self):
        links = manifest_links()
        for dest, source in links.items():
            if dest.startswith(("~/bin/", "~/.local/bin/")):
                with self.subTest(destination=dest):
                    self.assertTrue(source.is_file(), source)
                    self.assertTrue(source.stat().st_mode & 0o100, source)

    def test_instruction_aliases(self):
        self.assertEqual((ROOT / "CLAUDE.md").readlink(), Path("AGENTS.md"))
        links = manifest_links()
        for dest in ["~/.codex/AGENTS.md", "~/git/AGENTS.md", "~/git/CLAUDE.md"]:
            self.assertEqual(links[dest], ROOT / "config/AGENTS.md")
            self.assertTrue(links[dest].is_file())

    def test_skill_links(self):
        links = manifest_links()
        skill_dirs = {path.parent for path in (ROOT / "config/agent-skills").glob("*/SKILL.md")}
        # This scheduled Hermes workflow is discovered via skills.external_dirs.
        shared = {path for path in skill_dirs if path.name != "imoto-wiki-autoupdate"}
        for root in ["~/.agents/skills/", "~/.claude/skills/"]:
            with self.subTest(agent=root):
                actual = {dest: path for dest, path in links.items() if dest.startswith(root)}
                expected = {root + path.name: path for path in shared}
                self.assertEqual(actual, expected)

    def test_skill_metadata(self):
        for entry in (ROOT / "config/agent-skills").glob("*/SKILL.md"):
            with self.subTest(skill=entry.parent.name):
                prefix, header, _ = entry.read_text().split("---", 2)
                self.assertFalse(prefix.strip())
                metadata = yaml.safe_load(header)
                self.assertEqual(metadata["name"], entry.parent.name)
                self.assertIsInstance(metadata["description"], str)
                self.assertTrue(metadata["description"].strip())
                interface_path = entry.parent / "agents/openai.yaml"
                if interface_path.is_file():
                    interface = yaml.safe_load(interface_path.read_text())["interface"]
                    for field in ("display_name", "short_description", "default_prompt"):
                        self.assertTrue(interface[field].strip())
                    self.assertIn("$" + entry.parent.name, interface["default_prompt"])
                    if "brand_color" in interface:
                        self.assertRegex(interface["brand_color"], r"^#[0-9a-fA-F]{6}$")

    def test_timer_lifecycle(self):
        for timer in USER_UNITS.glob("*.timer"):
            with self.subTest(unit=timer.name):
                self.assertEqual(unit_targets(timer, "Install", "WantedBy"), {"timers.target"})
                service = unit_targets(timer, "Timer", "Unit") or {timer.with_suffix(".service").name}
                self.assertEqual(len(service), 1)
                self.assertTrue((USER_UNITS / service.pop()).is_file())

    def test_user_timers_load_without_a_running_manager(self):
        timers = sorted(USER_UNITS.glob("*.timer"))
        with tempfile.TemporaryDirectory() as runtime:
            env = {"PATH": os.defpath, "HOME": runtime, "XDG_RUNTIME_DIR": runtime,
                   "SYSTEMD_UNIT_PATH": f"{USER_UNITS}:/usr/lib/systemd/user"}
            subprocess.run(["systemd-analyze", "--user", "--generators=no", "--man=no",
                            "verify", *timers], check=True, env=env)

    def test_work_service_lifecycle(self):
        known_work_services = {"driver-shield-main-demo.service", "hermes-gateway-driver-shield.service"}
        for service in USER_UNITS.glob("*.service"):
            wanted = unit_targets(service, "Install", "WantedBy")
            part_of = unit_targets(service, "Unit", "PartOf")
            if service.name in known_work_services or "work.target" in wanted | part_of:
                with self.subTest(unit=service.name):
                    self.assertEqual(wanted, {"work.target"})
                    self.assertIn("work.target", part_of)
        self.assertTrue(all((USER_UNITS / name).is_file() for name in known_work_services))

    def test_project_workspaces_have_no_automatic_window_placements(self):
        self.assertEqual(list(reserved_placements((ROOT / "config/i3/config").read_text())), [])

    def test_workspace_rule_detection(self):
        config = '''
set $project "7:project"
assign [class="A[bc]"] → workspace $project
for_window [title="x"] floating enable, move container to workspace number 6
assign [class="browser"] → output 6
assign [class="chat"] "67"
bindsym $mod+7 workspace 7
# assign [class="x"] $project
'''
        self.assertEqual(len(list(reserved_placements(config))), 2)
