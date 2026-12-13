"""Creator adapter to the public Agent Core installation CLI."""
import argparse
from hashlib import sha256
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[4]
TOOL = "skills/install-common-skills/current/scripts/manage_common_skills.py"
EXPECTED = "45f5853b7146810ce370fb5e3fb6d03ba9fd65fe319473bff5c6b2259da70fe2"


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--core-root", type=Path)
    parser.add_argument("--agent", choices=("codex", "claude"), required=True)
    parser.add_argument("--skill", action="append", default=[])
    parser.add_argument("--target-root", type=Path)
    parser.add_argument("--catalog", action="store_true")
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--plan-id")
    args = parser.parse_args()
    project = ROOT.parent
    roots = [args.core_root] if args.core_root else [
        project / "core", project.parent / "Agent-Core-Maintainer/core"]
    for location in roots:
        tool = location / TOOL
        if tool.is_file() and sha256(tool.read_bytes()).hexdigest() == EXPECTED:
            break
    else:
        parser.error("specify --core-root with reviewed installation CLI (Core e0d0bfe)")
    command = [sys.executable, "-I", "-B", str(tool), "--extension-root", str(ROOT),
               "--extension-provider", "extension-creator", "--agent", args.agent]
    if args.target_root:
        target = args.target_root.resolve()
        if target.is_relative_to(project) or project.is_relative_to(target):
            parser.error("personal installation must be separate from Creator")
        command.extend(["--target-root", str(args.target_root)])
    for name in args.skill:
        command.append("--skill=" + name)
    if args.catalog:
        command.append("--catalog")
    if args.apply:
        command.append("--apply")
    if args.plan_id is not None:
        command.append("--plan-id=" + args.plan_id)
    return subprocess.run(command).returncode


if __name__ == "__main__":
    raise SystemExit(main())
