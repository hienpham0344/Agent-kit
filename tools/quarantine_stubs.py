"""Quarantine short skill packages and publish a verified router index."""

import argparse
import json
import shutil
import sys
import tempfile
from pathlib import Path
from typing import Optional

KIT_DIR = Path(__file__).resolve().parent.parent
if __package__ in (None, ""):
    sys.path.insert(0, str(KIT_DIR))

from core.paths import MIN_VERIFIED_SKILL_LINES, resolve_router_index_json, resolve_skills_json
from core.registry import SkillRegistry
from core.skill_index import scan_router_index


def _merge_move(src: Path, dst: Path):
    """Merge a previous quarantine, keeping unrelated files and replacing stale ones."""
    if dst.is_symlink():
        raise ValueError(f"Refusing to merge into symlink: {dst}")
    if not dst.exists():
        shutil.move(src, dst)
    elif src.is_dir() and not src.is_symlink() and dst.is_dir():
        for child in sorted(src.iterdir()):
            _merge_move(child, dst / child.name)
        src.rmdir()
    elif not dst.is_dir() and not src.is_dir():
        src.replace(dst)
    else:
        raise ValueError(f"File/directory collision at {dst}")


def quarantine_stubs(kit_dir: Path = KIT_DIR, min_lines: int = MIN_VERIFIED_SKILL_LINES,
                     dry_run: bool = False, index_only: bool = False,
                     output: Optional[Path] = None) -> dict:
    kit_dir = kit_dir.resolve()
    source = kit_dir / "skills"
    if not source.is_dir():
        raise ValueError(f"Missing skills directory: {source}")
    index, stubs = scan_router_index(kit_dir, min_lines)
    destination = output or resolve_router_index_json(kit_dir)
    moved = []
    if not dry_run and not index_only:
        for skill in stubs:
            dst = source / "_incubator" / skill.relative_to(source)
            if (skill.is_symlink() or skill.parent.is_symlink() or dst.parent.is_symlink()
                    or dst.parent.parent.is_symlink()):
                raise ValueError(f"Unsafe quarantine path: {skill} -> {dst}")
            dst.parent.mkdir(parents=True, exist_ok=True)
            if (dst / "SKILL.md").is_file():
                index["incubator_count"] -= 1
            _merge_move(skill, dst)
            moved.append(str(dst.relative_to(kit_dir)))

    written = not dry_run or output is not None
    if written:
        destination.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=destination.parent) as tmp:
            staged = Path(tmp) / "router-index.json"
            staged.write_text(json.dumps(index, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            staged.replace(destination)
    if not dry_run and not index_only and output is None:
        reg = SkillRegistry(kit_dir)
        reg.load_catalog(force=True)
        reg.export_skills_json(resolve_skills_json(kit_dir, for_write=True))
    return {
        "verified_count": index["verified_count"], "incubator_count": index["incubator_count"],
        "stubs": [str(s.relative_to(kit_dir)) for s in stubs], "moved": moved,
        "output": str(destination) if written else None,
    }


def add_arguments(parser):
    parser.add_argument("--kit-dir", type=Path, default=KIT_DIR)
    parser.add_argument("--min-lines", type=int, default=MIN_VERIFIED_SKILL_LINES)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--index-only", action="store_true")
    parser.add_argument("--output", type=Path)


def main(argv=None):
    from core.cli import cmd_quarantine_stubs
    parser = argparse.ArgumentParser(description=__doc__)
    add_arguments(parser)
    cmd_quarantine_stubs(parser.parse_args(argv))


if __name__ == "__main__":
    main()
