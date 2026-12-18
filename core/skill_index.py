"""Small, dependency-free search index for on-demand skill discovery."""

import json
import os

MIN_VERIFIED_LINES_DEFAULT = 45


def _words(text: str) -> list[str]:
    return "".join(ch if (ch.isalnum() and ch != "_") else " " for ch in text).split()


STOP_WORDS = frozenset("""
    the a an with about and or for to of on in by at how is you your from as this that
    use using when skill skills guide best practices help tasks should will can into
    create build implement provides support through
""".split())


def _keywords(name, category, meta, description):
    words = _words(name.lower()) + [category.lower()]
    for field in ("tags", "keywords"):
        values = meta.get(field, [])
        if not isinstance(values, list):
            values = [values]
        for value in values:
            words.extend(_words(str(value).lower()))
    terms = _words(description.lower())
    words.extend(word for word in terms if len(word) > 2 and word not in STOP_WORDS)
    return list(dict.fromkeys(words))[:16]


def scan_router_index(kit_dir, min_lines=MIN_VERIFIED_LINES_DEFAULT):
    """Read each top-level document once, without running the full tag classifier."""
    from pathlib import Path
    from core.frontmatter import parse_frontmatter
    from core.paths import iter_active_skill_mds

    kit_dir = Path(kit_dir)

    if min_lines < 1:
        raise ValueError("min_lines must be positive")
    skills_dir = kit_dir / "skills"
    stubs = []
    verified = []
    for md in iter_active_skill_mds(skills_dir):
        text = md.read_bytes().decode("utf-8", errors="replace")
        count = len(text.splitlines())
        if count < min_lines:
            stubs.append(md.parent)
            continue
        category = md.parent.parent.name
        meta = {}
        if text.startswith("---"):
            meta = parse_frontmatter(text.split("---", 2)[1], use_yaml=False)
        name = str(meta.get("name") or md.parent.name)
        description = " ".join(str(meta.get("description") or name).split())
        verified.append({
            "name": name, "category": category, "path": md.relative_to(kit_dir).as_posix(),
            "summary": description[:160].rstrip(), "keywords": _keywords(name, category, meta, description),
            "line_count": count, "tier": "verified",
        })

    incubator = skills_dir / "_incubator"
    archived_count = len(iter_active_skill_mds(incubator))
    return {
        "version": "5.0.0", "min_verified_lines": min_lines, "verified_count": len(verified),
        "incubator_count": archived_count + len(stubs), "skills": verified,
    }, stubs


def route_skills(kit_dir, query, top=5):
    index_file = os.path.join(os.fspath(kit_dir), "catalog", "router-index.json")
    if os.path.isfile(index_file):
        with open(index_file, "r", encoding="utf-8") as fh:
            index = json.load(fh)
    else:
        index, _ = scan_router_index(kit_dir)
    tokens = list(dict.fromkeys(_words(query.lower())))
    terms = [token for token in tokens if token not in STOP_WORDS] or tokens
    if not terms or top <= 0:
        return []

    ranked = []
    for item in index["skills"]:
        depth = item["line_count"]
        if (item["tier"] != "verified" or depth < MIN_VERIFIED_LINES_DEFAULT
                or item["path"].startswith("skills/_incubator/")):
            continue
        name = item["name"].lower()
        parts = _words(name)
        keywords = set(item["keywords"])
        category = item["category"].lower()
        summary = item["summary"].lower()
        score = 50 if name == "-".join(tokens) else 0
        for term in terms:
            if term == name:
                score += 30
            elif term in parts:
                score += 18
            elif name.startswith(term):
                score += 14
            elif term in name:
                score += 10
            elif term in keywords or term in category:
                score += 6
            elif term in summary:
                score += 2
        if score:
            score += (category == "engineering-core") + min(depth, 500) / 1000
            ranked.append((-score, name, item["path"], item))
    ranked.sort(key=lambda row: row[:3])
    return [row[3] for row in ranked[:top]]
