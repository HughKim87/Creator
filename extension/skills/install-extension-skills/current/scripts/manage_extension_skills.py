"""Creator adapter to the public Agent Core installation CLI."""
import argparse
from hashlib import sha256
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[4]
TOOL = "skills/install-common-skills/current/scripts/manage_common_skills.py"
EXPECTED = "c3248b45c0375d265ee967038dfefa64515a028e74ad2a514df6b72ae29c45bb"


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--agent", choices=("codex", "claude"), required=True)
    parser.add_argument("--skill", action="append", default=[])
    parser.add_argument("--target-root", type=Path)
    parser.add_argument("--catalog", action="store_true")
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--plan-id")
    args = parser.parse_args()
    project = ROOT.parent
    tool = project / "core" / TOOL
    if not tool.is_file() or sha256(tool.read_bytes()).hexdigest() != EXPECTED:
        parser.error("update the linked Core to the reviewed project installer")
    folder = ".agents" if args.agent == "codex" else ".claude"
    target = project / folder / "skills"
    if args.target_root is not None:
        if args.catalog or not args.target_root.is_absolute() or args.target_root != target:
            parser.error("only this project's native skill root is allowed outside --catalog")
    command = [sys.executable, "-I", "-B", str(tool), "--extension-root", str(ROOT),
               "--extension-provider", "extension-creator", "--agent", args.agent]
    if not args.catalog:
        command.extend(["--target-root", str(target)])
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
