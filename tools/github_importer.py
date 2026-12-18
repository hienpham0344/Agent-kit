"""Import authentic open-source Agent Skills from GitHub repositories into Agents-kit's 0-token catalog."""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

KIT_DIR = Path(__file__).resolve().parent.parent
if str(KIT_DIR) not in sys.path:
    sys.path.insert(0, str(KIT_DIR))

from core.frontmatter import parse_frontmatter
from core.paths import MIN_VERIFIED_SKILL_LINES, iter_active_skill_mds, resolve_skills_json, skill_line_count
from core.registry import SkillRegistry
from core.security import validate_safe_destination, validate_skill_name
from tools.quarantine_stubs import quarantine_stubs
from tools.skill_linter import lint_skills

MIRROR_SKIP_PARTS = {
    ".git", "node_modules", ".venv", "__pycache__", "tests", "workspace", "examples",
    ".cursor", ".claude", ".gemini", ".github", ".devin", ".kiro", ".trae", ".trae-cn",
    ".windsurf", ".opencode", ".omp", ".pi", ".dsh", ".hermes", ".veto", ".vibe",
    ".qoder", ".rovodev", "cursor-plugin",
}

MAX_DESC_CHARS = 320


def _source_rank(rel_parts: Tuple[str, ...]) -> int:
    if rel_parts and rel_parts[0] == "skills":
        return 0
    if len(rel_parts) >= 2 and rel_parts[:2] == ("plugin", "skills"):
        return 1
    if len(rel_parts) >= 2 and rel_parts[:2] == (".agents", "skills"):
        return 2
    if len(rel_parts) >= 2 and rel_parts[:2] == (".agent", "skills"):
        return 3
    return 4


def _shorten_description(desc: str, limit: int = MAX_DESC_CHARS) -> str:
    clean = " ".join(desc.split())
    if len(clean) <= limit:
        return clean
    sentences = re.split(r"(?<=[.!?])\s+", clean)
    acc = ""
    for sent in sentences:
        candidate = f"{acc} {sent}".strip() if acc else sent
        if len(candidate) <= limit:
            acc = candidate
        else:
            break
    if acc and len(acc) >= 60:
        return acc
    clipped = clean[: limit - 3].rsplit(" ", 1)[0]
    return f"{clipped}..."


def _rewrite_frontmatter(content: str, canonical_name: str, trim_desc: bool = True) -> str:
    if not content.startswith("---"):
        return content
    parts = content.split("---", 2)
    if len(parts) < 3:
        return content
    meta = parse_frontmatter(parts[1])
    if not isinstance(meta, dict):
        return content

    desc = str(meta.get("description") or "").strip()
    new_desc = _shorten_description(desc) if (trim_desc and len(desc) > 340) else " ".join(desc.split())

    fm_lines = [f"name: {canonical_name}"]
    safe_desc = new_desc.replace('"', '\\"')
    fm_lines.append(f'description: "{safe_desc}"')
    if meta.get("license"):
        lic = str(meta["license"]).replace('"', '\\"')
        fm_lines.append(f'license: "{lic}"')
    return "---\n" + "\n".join(fm_lines) + "\n---" + parts[2]


def _find_repo_license(src_root: Path) -> Optional[Path]:
    for candidate in ("LICENSE", "LICENSE.md", "LICENSE.txt", "COPYING"):
        path = src_root / candidate
        if path.is_file():
            return path
    return None


def discover_repo_skills(src_root: Path) -> List[Tuple[str, str, Path]]:
    """Discover deduplicated top-level SKILL.md directories inside a cloned repository."""
    best: Dict[str, Tuple[int, str, Path]] = {}
    for md in sorted(src_root.rglob("SKILL.md")):
        rel = md.relative_to(src_root)
        if md.parent == src_root:
            continue
        if any(part in MIRROR_SKIP_PARTS for part in rel.parts[:-1]):
            continue
        content = md.read_text(encoding="utf-8", errors="ignore")
        if not content.startswith("---"):
            continue
        parts = content.split("---", 2)
        if len(parts) < 3:
            continue
        meta = parse_frontmatter(parts[1])
        raw_name = str((meta or {}).get("name") or md.parent.name).strip().lower()
        raw_name = re.sub(r"[^a-z0-9_-]+", "-", raw_name).strip("-")
        if not raw_name:
            continue
        rank = _source_rank(rel.parts)
        prev = best.get(raw_name)
        if prev is None or rank < prev[0]:
            best[raw_name] = (rank, md.parent.name, md)
    return [(name, folder, md) for name, (_, folder, md) in sorted(best.items())]


def import_github_skills(
    source: str,
    category: str = "frontend-mastery",
    *,
    kit_dir: Path = KIT_DIR,
    skills_filter: Optional[Set[str]] = None,
    exclude_filter: Optional[Set[str]] = None,
    upstream_label: str = "",
    force: bool = False,
    include_stubs: bool = False,
    sync_catalog: bool = True,
) -> Dict[str, Any]:
    kit_dir = kit_dir.resolve()
    validate_skill_name(category)
    skills_root = kit_dir / "skills"
    category_dir = skills_root / category
    validate_safe_destination(skills_root, category_dir)
    category_dir.mkdir(parents=True, exist_ok=True)

    existing_names: Dict[str, Path] = {
        md.parent.name: md.parent for md in iter_active_skill_mds(skills_root)
    }

    temp_dir: Optional[str] = None
    try:
        src_path = Path(source).expanduser()
        if src_path.exists():
            src_root = src_path.resolve()
            repo_label = upstream_label or src_root.name
        else:
            if source.startswith(("https://", "git@")):
                clone_url = source
                repo_label = upstream_label or source.rstrip("/").removesuffix(".git").split("github.com/")[-1]
            else:
                clone_url = f"https://github.com/{source.strip('/')}.git"
                repo_label = upstream_label or source.strip("/")
            temp_dir = tempfile.mkdtemp(prefix="agents_kit_gh_")
            res = subprocess.run(
                ["git", "clone", "--depth", "1", "-q", clone_url, temp_dir],
                capture_output=True,
                text=True,
            )
            if res.returncode != 0:
                raise RuntimeError(f"Failed to clone {clone_url}: {res.stderr.strip()}")
            src_root = Path(temp_dir)

        repo_license = _find_repo_license(src_root)
        candidates = discover_repo_skills(src_root)

        imported: List[str] = []
        skipped: List[Dict[str, str]] = []

        for canonical_name, folder_name, md in candidates:
            aliases = {canonical_name, folder_name.lower()}
            if skills_filter and not (aliases & skills_filter):
                continue
            if exclude_filter and (aliases & exclude_filter):
                skipped.append({"skill": canonical_name, "reason": "excluded"})
                continue

            lines = skill_line_count(md)
            if not include_stubs and lines < MIN_VERIFIED_SKILL_LINES:
                skipped.append({"skill": canonical_name, "reason": f"stub ({lines}L < {MIN_VERIFIED_SKILL_LINES}L)"})
                continue

            safe_name = validate_skill_name(canonical_name)
            if safe_name in existing_names and existing_names[safe_name].parent.name != category:
                if not force:
                    skipped.append({
                        "skill": safe_name,
                        "reason": f"already exists in category '{existing_names[safe_name].parent.name}'",
                    })
                    continue

            dest_dir = category_dir / safe_name
            validate_safe_destination(category_dir, dest_dir)
            if dest_dir.exists():
                if not force:
                    skipped.append({"skill": safe_name, "reason": "already exists (use --force)"})
                    continue
                shutil.rmtree(dest_dir)

            shutil.copytree(
                md.parent,
                dest_dir,
                ignore=shutil.ignore_patterns(".git", "node_modules", "__pycache__", ".DS_Store"),
            )

            dest_md = dest_dir / "SKILL.md"
            raw_content = dest_md.read_text(encoding="utf-8", errors="ignore")
            dest_md.write_text(_rewrite_frontmatter(raw_content, safe_name), encoding="utf-8")

            if repo_license and not any((dest_dir / n).exists() for n in ("LICENSE", "LICENSE.md", "LICENSE.txt")):
                shutil.copy2(repo_license, dest_dir / repo_license.name)

            (dest_dir / ".upstream.json").write_text(
                json.dumps(
                    {
                        "repository": repo_label,
                        "source_path": str(md.parent.relative_to(src_root)),
                    },
                    indent=2,
                )
                + "\n",
                encoding="utf-8",
            )

            lint_res = lint_skills([dest_dir], kit_dir=kit_dir)
            if lint_res["errors"]:
                shutil.rmtree(dest_dir, ignore_errors=True)
                skipped.append({"skill": safe_name, "reason": f"lint failed: {lint_res['errors'][0]}"})
                continue

            existing_names[safe_name] = dest_dir
            imported.append(safe_name)

        if sync_catalog and imported:
            quarantine_stubs(kit_dir, index_only=True)
            reg = SkillRegistry(kit_dir)
            reg.load_catalog()
            reg.export_skills_json(resolve_skills_json(kit_dir, for_write=True))

        return {
            "repository": repo_label,
            "category": category,
            "imported": imported,
            "imported_count": len(imported),
            "skipped": skipped,
        }
    finally:
        if temp_dir:
            shutil.rmtree(temp_dir, ignore_errors=True)


def add_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("source", help="GitHub owner/repo, Git URL, or local repo path")
    parser.add_argument("--category", default="frontend-mastery", help="Destination category under skills/")
    parser.add_argument("--skills", default="", help="Comma-separated list of skills to import")
    parser.add_argument("--exclude", default="", help="Comma-separated list of skills to skip")
    parser.add_argument("--upstream", default="", help="Upstream owner/repo attribution label when importing from local stage")
    parser.add_argument("--force", action="store_true", help="Overwrite existing skills")
    parser.add_argument("--include-stubs", action="store_true", help="Allow importing skills < 45 lines")
    parser.add_argument("--no-sync", action="store_true", help="Skip refreshing router-index.json and skills.json")
    parser.add_argument("--json", action="store_true", help="Emit JSON report")


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    add_arguments(parser)
    args = parser.parse_args(argv)
    skills_set = {s.strip().lower() for s in args.skills.split(",") if s.strip()} or None
    exclude_set = {s.strip().lower() for s in args.exclude.split(",") if s.strip()} or None
    report = import_github_skills(
        args.source,
        args.category,
        skills_filter=skills_set,
        exclude_filter=exclude_set,
        upstream_label=args.upstream,
        force=args.force,
        include_stubs=args.include_stubs,
        sync_catalog=not args.no_sync,
    )
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"Imported {report['imported_count']} skill(s) from {report['repository']} -> skills/{report['category']}/")
        for name in report["imported"]:
            print(f"  + {name}")
        for item in report["skipped"]:
            print(f"  - skipped {item['skill']}: {item['reason']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
