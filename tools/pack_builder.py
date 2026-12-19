"""Build Antigravity plugins with one directory level of verified skills."""

import argparse
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, Optional, Set

KIT_DIR = Path(__file__).resolve().parent.parent
if __package__ in (None, ""):
    sys.path.insert(0, str(KIT_DIR))

from core.paths import MIN_VERIFIED_SKILL_LINES, iter_active_skill_mds, skill_line_count

EXTERNAL_PLUGIN_DUPLICATES = {
    "brainstorming", "diagnosing-superpowers", "dispatching-parallel-agents",
    "executing-plans", "finishing-a-development-branch", "receiving-code-review",
    "requesting-code-review", "subagent-driven-development", "systematic-debugging",
    "test-driven-development", "using-git-worktrees", "using-superpowers",
    "verification-before-completion", "writing-plans", "writing-skills", "ui-ux-pro-max",
    "design-taste-frontend", "design-system", "ui-styling", "modern-web-guidance",
    "chrome-extensions",
}
CORE_SKILLS = (
    "agents-kit-router", "token-optimization", "api-and-interface-design", "codebase-design",
    "database-design", "security-and-hardening", "debugging-strategies", "error-handling-patterns",
    "git-conflict-resolution", "ci-cd-and-automation", "context-engineering-and-subagents",
    "authoring-technical-design",
)
FRONTEND_PRIORITY_SKILLS = (
    "impeccable", "frontend-design", "better-ui", "better-typography", "better-colors",
    "better-layout", "better-motion", "better-accessibility", "better-interface",
    "interface-review", "viewport-audit", "web-design-guidelines",
    "shadcn-tailwind-v4-design-tokens", "dashboard-tables-charts-architecture",
    "vercel-react-best-practices", "vercel-composition-patterns",
    "nextjs-app-router-deep-dive", "react-19-actions-hooks", "tanstack-query-v5-caching",
    "react-hook-form-zod", "zustand-state-management", "vitest-react-testing-library",
)
PACKS = {
    "agents-kit-core": (),
    "agents-kit-frontend": ("frontend-mastery", "web-advanced-graphics", "design-uiux"),
    "agents-kit-backend": ("stacks", "architecture-domain"),
    "agents-kit-ai-mcp": ("ai-llm",),
    "agents-kit-cloud-sre": ("cloud-infra", "cloud-aws-gcp-azure", "cloud-*", "ops-guardrails",
                             "sre-observability", "testing-performance"),
    "agents-kit-security": ("security-threat", "security-redteam", "security-*"),
    "agents-kit-docs-data": ("documents-media", "data-ml-analytics", "data-streaming", "data-*"),
}
PACK_DESCRIPTIONS: Dict[str, str] = {
    "agents-kit-core": (
        "Use on-demand anti-token skill routing and context engineering to guide API, codebase and "
        "database design, security hardening, systematic debugging, error handling, Git conflict "
        "resolution and CI/CD setup."
    ),
    "agents-kit-frontend": (
        "Build anti-slop UI/UX and data dashboards with WCAG 2.2 accessibility and Tailwind v4 design "
        "tokens. Wire Next.js App Router, React 19 Actions, TanStack Query v5, RHF + Zod forms and "
        "Zustand, then test with Vitest."
    ),
    "agents-kit-backend": (
        "Build production backend services and typed APIs with deep modules in Python (FastAPI, "
        "Pydantic v2, pytest, uv/Ruff), TypeScript (tRPC v11, Hono/Bun, NestJS, Drizzle), Go and "
        "Rust/Axum. Integrate Stripe billing and webhooks."
    ),
    "agents-kit-ai-mcp": (
        "Design production LLM agents and MCP servers with OAuth for Streamable HTTP. Use the OpenAI "
        "Responses SDK, Vercel AI SDK streaming and LangGraph workflows for tool calling, prompt "
        "caching and RAG evaluation."
    ),
    "agents-kit-cloud-sre": (
        "Deploy cloud infrastructure with modular Terraform IaC, Docker, Cloudflare Workers, Vercel "
        "CLI and Neon Postgres branching. Apply SRE guardrails with Prometheus/OTel observability, "
        "Git and PR workflows and issue triage."
    ),
    "agents-kit-security": (
        "Model application and infrastructure threats with STRIDE and attack trees. Derive security "
        "requirements, map mitigations, run Semgrep SAST pipelines, sanitize prompt injections and "
        "review EVM contract security."
    ),
    "agents-kit-docs-data": (
        "Automate PDF, Word, PowerPoint and Excel workflows, write READMEs and bundle standalone web "
        "artifacts. Build data and ML pipelines with Hugging Face Hub and retrieve scientific datasets "
        "from Earthdata."
    ),
}


def _priority(pack: str, skill: Path) -> Optional[int]:
    if pack == "agents-kit-core":
        return CORE_SKILLS.index(skill.name) if skill.name in CORE_SKILLS else None
    if skill.name == "mcp-builder":
        return -1 if pack == "agents-kit-ai-mcp" else None
    if pack == "agents-kit-frontend" and skill.name in FRONTEND_PRIORITY_SKILLS:
        return FRONTEND_PRIORITY_SKILLS.index(skill.name) - len(FRONTEND_PRIORITY_SKILLS)
    for rank, pattern in enumerate(PACKS[pack]):
        if skill.parent.match(pattern):
            return rank
    return None


def _write_pack(output: Path, name: str, skills: list[Path], copy: bool):
    """Stage replacements so a failed build leaves the previous pack usable."""
    dest = output / name
    if dest.is_symlink():
        raise ValueError(f"Refusing to replace symlink: {dest}")
    if dest.exists() and any(dest.iterdir()):
        plugin = dest / "plugin.json"
        if not plugin.is_file() or json.loads(plugin.read_text(encoding="utf-8")).get("name") != name:
            raise ValueError(f"Refusing to replace unrelated directory: {dest}")

    with tempfile.TemporaryDirectory(dir=output) as tmp:
        stage = Path(tmp) / name
        (stage / "skills").mkdir(parents=True)
        metadata = {
            "name": name,
            "version": "5.0.0",
            "description": PACK_DESCRIPTIONS.get(name, f"Verified skills for {name}"),
        }
        (stage / "plugin.json").write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
        for skill in skills:
            dst = stage / "skills" / skill.name
            if copy:
                shutil.copytree(skill, dst)
            else:
                dst.symlink_to(os.path.relpath(skill, dest / "skills"), target_is_directory=True)
        old = Path(tmp) / "previous"
        if dest.exists():
            dest.rename(old)
        try:
            stage.rename(dest)
        except OSError:
            if old.exists():
                old.rename(dest)
            raise


def build_packs(kit_dir: Path, output_dir: Optional[Path] = None, max_per_pack: int = 22,
                copy: bool = False) -> Dict[str, Any]:
    if max_per_pack < 1:
        raise ValueError("max_per_pack must be positive")
    limit = min(max_per_pack, 22)
    kit_dir = kit_dir.resolve()
    output = (output_dir or kit_dir / "packs").resolve()
    if output.is_relative_to((kit_dir / "skills").resolve()):
        raise ValueError("Output must be outside the source skills directory")
    output.mkdir(parents=True, exist_ok=True)
    candidates = []
    for md in iter_active_skill_mds(kit_dir / "skills"):
        if md.parent.name in EXTERNAL_PLUGIN_DUPLICATES:
            continue
        count = skill_line_count(md)
        if count >= MIN_VERIFIED_SKILL_LINES and "_incubator" not in md.resolve().parts:
            candidates.append((md.parent, count))

    assigned_skills: Set[str] = set()
    packs = {}
    for name in PACKS:
        ranked = []
        for skill, count in candidates:
            priority = _priority(name, skill)
            if priority is not None:
                ranked.append((priority, -count, skill.name, skill))
        selected = []
        for _, _, key, skill in sorted(ranked):
            if key not in assigned_skills:
                assigned_skills.add(key)
                selected.append(skill)
                if len(selected) == limit:
                    break
        _write_pack(output, name, selected, copy)
        packs[name] = {"count": len(selected), "skills": [s.name for s in selected]}
    return {"output_dir": str(output), "packs": packs, "total_skills": len(assigned_skills)}


def add_arguments(parser):
    parser.add_argument("--kit-dir", type=Path, default=KIT_DIR)
    parser.add_argument("--output-dir", type=Path)
    parser.add_argument("--max-per-pack", type=int, default=22)
    parser.add_argument("--copy", action="store_true")
    parser.add_argument("--json", action="store_true")


def main(argv=None):
    from core.cli import cmd_build_packs
    parser = argparse.ArgumentParser(description=__doc__)
    add_arguments(parser)
    cmd_build_packs(parser.parse_args(argv))


if __name__ == "__main__":
    main()
