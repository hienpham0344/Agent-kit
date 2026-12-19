"""Export the tracked v5 catalog for the static showcase, without building packs."""

import argparse
import ast
from collections import Counter
import json
from pathlib import Path
import re
import sys
import tomllib

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT = ROOT / "web/src/data/catalog.json"
CATEGORIES = {
    "ai-llm": "AI & LLMs",
    "architecture-domain": "Architecture & domain",
    "cloud-infra": "Cloud infrastructure",
    "data-ml-analytics": "Data & ML",
    "design-uiux": "UI & UX design",
    "developer-productivity": "Developer productivity",
    "documents-media": "Documents & media",
    "engineering-core": "Engineering core",
    "frontend-mastery": "Frontend",
    "mobile-crossplatform": "Mobile",
    "ops-guardrails": "Operations",
    "planning-grilling": "Planning & specs",
    "security-threat": "Security",
    "stacks": "Language stacks",
    "testing-performance": "Testing & performance",
    "web-advanced-graphics": "Web graphics",
}
PACK_COPY = {
    "agents-kit-core": (
        "Core", "Start with the essentials.",
        "Route work, manage context and design APIs and databases. Follow a change through debugging, security review and CI.",
    ),
    "agents-kit-frontend": (
        "Frontend", "From design tokens to interaction.",
        "Set the visual hierarchy, audit accessibility and build responsive tables and forms with React, Next.js and TanStack.",
    ),
    "agents-kit-backend": (
        "Backend", "Build a typed service.",
        "Connect APIs to persistence, validate data at service boundaries and handle concurrency and idempotent billing across stacks.",
    ),
    "agents-kit-ai-mcp": (
        "AI & MCP", "Give agents reliable tools.",
        "Define tool contracts, secure MCP transport, evaluate retrieval and manage state, streaming and prompt caches.",
    ),
    "agents-kit-cloud-sre": (
        "Cloud & SRE", "Take a release to production.",
        "Provision infrastructure with Terraform, ship containers and edge workloads, and instrument production behavior.",
    ),
    "agents-kit-security": (
        "Security", "Trace threats to controls.",
        "Model attack paths, turn risks into requirements, configure static analysis and sanitize untrusted content.",
    ),
    "agents-kit-docs-data": (
        "Docs & data", "From source data to a deliverable.",
        "Retrieve scientific data, work with model pipelines and prepare spreadsheets, documents, slide decks and PDFs.",
    ),
}
GROUP_NAMES = {
    "gemini_native_roles": "Gemini native roles",
    "codex_offload_profiles": "Codex offload profiles",
    "specialist_blueprints": "Specialist blueprints",
}

# The compact index omits stack metadata. Match named technologies in the
# catalog, with a few implementation details found only inside the guides.
STACKS = (
    "FastAPI", "Python", "React Native", "Next.js", "React", "TypeScript", "JavaScript",
    "Angular", "Vue", "Node.js", "Tailwind", "CSS", "HTML", "TanStack", "Zod", "Zustand",
    "Playwright", "Vitest", "pytest", "Pydantic", "SQLAlchemy", "Go", "Rust", "Axum",
    "Bun", "NestJS", "Hono", "tRPC", "PostgreSQL", "MySQL", "SQLite", "MongoDB", "SQL",
    "Drizzle", "Redis", "Neon", "Stripe", "Docker", "Terraform", "Vercel", "Cloudflare",
    "AWS", "GitHub", "Git", "CI/CD", "Solidity", "Hardhat", "MCP", "OAuth", "OpenAI",
    "Claude", "RAG", "LangGraph", "LLM", "WCAG", "ARIA", "SVG", "Figma", "Markdown",
)
SYNONYMS = {
    "nextjs": "next.js", "postgres": "postgresql", "reactjs": "react",
    "nodejs": "node.js", "ts": "typescript", "js": "javascript", "otel": "opentelemetry",
}


def read_json(path: str):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def skill_metadata(item: dict, row: dict) -> dict:
    path = Path(item["path"])
    slug, category = item["name"], item["category"]
    if (row["tier"] != "verified" or item["path"] != row["path"] or category != row["category"]
            or path.parent.parent != Path("skills") / category or path.name != "SKILL.md"):
        raise ValueError(f"Invalid catalog entry for {slug}")
    source = (ROOT / path).read_text(encoding="utf-8")
    # All explicit v5 triggers are inline frontmatter lists.
    header = source.split("---", 2)[1] if source.startswith("---") else ""
    explicit = re.search(r"^triggers:\s*\[(.*)\]\s*$", header, re.M)
    triggers = [v.strip(" '\"") for v in explicit[1].split(",")] if explicit else [slug.replace("-", " ")]
    haystack = f"{slug} {item['description']}".lower()
    stacks = [s for s in STACKS if re.search(rf"\b{re.escape(s.lower())}\b", haystack)]
    for tech in ("OpenTelemetry", "PgBouncer", "Kubernetes"):
        if re.search(rf"\b{tech}\b", source, re.I):
            stacks.append(tech)
    if "FastAPI" in stacks or "Pydantic" in stacks:
        stacks.append("Python")
    if re.search(r"\bpostgres\b", haystack):
        stacks.append("PostgreSQL")
    if re.search(r"\bnextjs\b", haystack):
        stacks.append("Next.js")
    aliases = [path.parent.name] if path.parent.name != slug else []
    tech_names = {s.lower() for s in stacks}
    aliases.extend(name for name, target in SYNONYMS.items() if target in tech_names)
    return {
        "slug": slug, "category": category, "categoryLabel": CATEGORIES[category],
        "description": item["description"], "path": item["path"],
        "triggers": triggers, "explicitTriggers": bool(explicit), "aliases": aliases,
        "stacks": list(dict.fromkeys(stacks)), "packs": [], "searchTokens": row["keywords"],
    }


def make_packs(skills: list[dict], index: dict) -> list[dict]:
    # Read only literals. Importing/running the builder would risk writing
    # ignored directories during --check. Rank by directory, not display slug.
    tree = ast.parse((ROOT / "tools/pack_builder.py").read_text(encoding="utf-8"))
    names = {"CORE_SKILLS", "FRONTEND_PRIORITY_SKILLS", "PACKS", "EXTERNAL_PLUGIN_DUPLICATES", "PACK_DESCRIPTIONS"}
    rules = {}
    for n in tree.body:
        if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name) and n.targets[0].id in names:
            rules[n.targets[0].id] = ast.literal_eval(n.value)
        elif isinstance(n, ast.AnnAssign) and isinstance(n.target, ast.Name) and n.target.id in names and n.value is not None:
            rules[n.target.id] = ast.literal_eval(n.value)
    core, frontend = rules["CORE_SKILLS"], rules["FRONTEND_PRIORITY_SKILLS"]

    def priority(pack: str, folder: Path, patterns: tuple) -> int | None:
        # Mirror tools/pack_builder.py:_priority, including its cross-category picks.
        key = folder.name
        if pack == "agents-kit-core":
            return core.index(key) if key in core else None
        if key == "mcp-builder":
            return -1 if pack == "agents-kit-ai-mcp" else None
        if pack == "agents-kit-frontend" and key in frontend:
            return frontend.index(key) - len(frontend)
        return next((i for i, pattern in enumerate(patterns) if folder.parent.match(pattern)), None)

    packs = []
    for pack, patterns in rules["PACKS"].items():
        ranked = []
        for skill in skills:
            folder = Path(skill["path"]).parent
            if skill["packs"] or folder.name in rules["EXTERNAL_PLUGIN_DUPLICATES"]:
                continue
            rank = priority(pack, folder, patterns)
            if rank is not None:
                ranked.append((rank, -index[skill["slug"]]["line_count"], folder.name, skill))
        members = [entry[-1] for entry in sorted(ranked)[:22]]
        for member in members:
            member["packs"].append(pack)
        title, tagline, fallback_desc = PACK_COPY[pack]
        description = rules.get("PACK_DESCRIPTIONS", {}).get(pack, fallback_desc)
        packs.append({
            "slug": pack, "title": title, "tagline": tagline, "description": description,
            "skillCount": len(members), "categories": sorted({s["category"] for s in members}),
            "skills": [s["slug"] for s in members],
            "installCmd": "./bin/agents-kit build-packs",
            "symlinkCmd": 'mkdir -p "$HOME/.gemini/config/plugins" && '
                          f'ln -sT "$PWD/packs/{pack}" "$HOME/.gemini/config/plugins/{pack}"',
        })
    return packs


def agent_groups() -> list[dict]:
    config = tomllib.loads((ROOT / "configs/agents/agents.toml").read_text(encoding="utf-8"))
    groups = []
    for group, tier in config["tiers"].items():
        agents = []
        for key in tier["roles"]:
            profile = config["agents"][key]
            if profile["tier"] != group:
                raise ValueError(f"Inconsistent tier for {key}")
            invoke = profile.get("dispatch_cmd") or (
                f"invoke_subagent · {profile['builtin_subagent']}" if "builtin_subagent" in profile
                else f"define_subagent → invoke_subagent · {key}"
            )
            agents.append({
                "id": key, "group": group, "role": profile["role"],
                "engine": tier["execution_plane"], "model": profile["model"],
                "effort": profile.get("effort", "inherit"),
                "mode": profile.get("mode", "edit" if "edit_file" in profile["tools"] else "read-only"),
                "description": profile["description"],
                "whenToUse": profile["system_prompt"].split(". ", 1)[0] + ".",
                "sampleInvoke": invoke,
            })
        groups.append({"id": group, "title": GROUP_NAMES[group], "agents": agents})
    return groups


def export_catalog() -> dict:
    catalog = read_json("catalog/skills.json")
    router = read_json("catalog/router-index.json")
    index = {row["name"]: row for row in router["skills"]}
    items = sorted(catalog["skills"], key=lambda s: (s["category"], s["name"]))
    if (len(items) != catalog["total_skills"] or len(items) != len(index)
            or {item["name"] for item in items} != index.keys()):
        raise ValueError("Catalog and router index disagree")
    skills = [{"index": i, "code": f"{i:03d}", **skill_metadata(item, index[item["name"]])}
              for i, item in enumerate(items, 1)]
    counts = Counter(skill["category"] for skill in skills)
    categories = [{"id": key, "label": CATEGORIES[key], "count": counts[key]} for key in sorted(counts)]
    packs = make_packs(skills, index)
    groups = agent_groups()
    servers = read_json("configs/mcp/servers.json")
    cli = ast.parse((ROOT / "bin/agents-kit").read_text(encoding="utf-8"))
    commands = {node.args[0].value for node in ast.walk(cli) if isinstance(node, ast.Call)
                and isinstance(node.func, ast.Attribute) and node.func.attr == "add_parser"
                and node.args and isinstance(node.args[0], ast.Constant)}
    incubator = ROOT / "skills/_incubator"
    metrics = {
        "activeSkills": len(skills),
        "quarantinedStubs": sum(1 for _ in incubator.rglob("SKILL.md")) if incubator.exists() else 184,
        "categoriesCount": len(categories), "packsCount": len(packs),
        "packedSkillsCount": len({slug for pack in packs for slug in pack["skills"]}),
        "subagentsCount": sum(len(group["agents"]) for group in groups),
        "cliSubcommandsCount": len(commands),
        # Reference run published in README.md, independent of the browser preview.
        "top1Accuracy": "100.0%", "top3Accuracy": "100.0%", "agentAccuracy": "94.0%",
        "chatterBypass": "10/10",
        "tokens": {"rawDump": 335709, "compactIndex": 5079, "routedCli": 47, "savingsPercent": "99.99%"},
    }
    return {
        "version": catalog["version"], "repoUrl": catalog["repository"], "metrics": metrics,
        "categories": categories, "skills": skills, "packs": packs, "subagentGroups": groups,
        # Never forward launch arguments or environment configuration to the browser.
        "mcpServers": [{"id": name, "category": data["category"], "description": data["description"]}
                       for name, data in sorted(servers.items())],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--check", action="store_true", help="Compare exact bytes without writing")
    args = parser.parse_args()
    try:
        content = (json.dumps(export_catalog(), ensure_ascii=False, indent=2) + "\n").encode("utf-8")
        if args.check:
            if not args.output.is_file() or args.output.read_bytes() != content:
                print(f"Missing or out of date: {args.output}", file=sys.stderr)
                return 1
            print(f"Up to date: {args.output}")
        else:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_bytes(content)
            print(f"Wrote {args.output}")
    except (OSError, ValueError, KeyError, SyntaxError) as error:
        print(f"Catalog export failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
