# On-demand skill routing

The v5.0 `agents-kit-router` uses `catalog/router-index.json` for compact lookups and `catalog/skills.json` for the full inventory. A workspace mount controls startup discovery. A query can find additional guides without adding permanent mounts.

## Query and select

```bash
bin/agents-kit route "Spring Boot JWT 401 after refresh"
bin/agents-kit route "Sửa lỗi đăng nhập 401"
```

1. Use a symptom, stack and intended result. The local lookup targets <50 ms. Measure on the target machine and record index size and cache state when reporting timing.
2. Rank metadata and return up to five verified `SKILL.md` paths with one-line summaries. Inspect the indexed path before opening a guide. Keep stale entries and incubator paths out of results.
3. Use `read_file` with `StartLine` and `EndLine` for at most 80 lines of one or two matching guides. Open linked examples only when needed. If a symptom maps to several stacks, narrow the query using the caller or failing test.
4. Route independent investigations via [AgentRouter](agent-routing.md). Choosing a skill alone does not start a worker.

Where only the JSON index is available, inspect `catalog/router-index.json` records directly and keep full skill bodies out of catalog summaries.

## Discovery and promotion

| Stage | Eligibility |
| --- | --- |
| GitHub import | `tools/github_importer.py` (`agents-kit import-github <owner/repo> --category <cat>`) deduplicates multi-host mirrors, trims >340-char descriptions, preserves `LICENSE` + `.upstream.json`, validates via `skill_linter.py` and syncs the catalog. |
| Incubator | `tools/quarantine_stubs.py` isolates <45-line guides in `skills/_incubator/<category>/<skill>/`. Exclude them from discovery, packs and routing. |
| Active | Use validated `skills/<category>/<skill>/SKILL.md` guides. A 45-line floor alone does not establish quality. |
| Registry dependency | Every project role references verified guides of at least 60 lines. Check the slug against both the filesystem and the loaded catalog. |
| New or upgraded | Require at least 110 lines, actionable steps, anti-patterns, working references and a reproducible check. |

Run `python3 tools/skill_linter.py` and [skill_catalog_qa.py](../../configs/workflows/pipelines/skill_catalog_qa.py). The pipeline scans active files, applies the higher threshold to selected or Git-modified skills and batches qualitative review. With `check_git_diff=False` it applies the requested depth to the entire selection. Its CLI `--validate` tests the scanner and reports local counts without invoking agents.

After promotion, regenerate the catalog and packs. Query a distinctive phrase to verify the new path and confirm the old incubator path is absent. Inspect `.agents/skills.json` for duplicate mounts and the 25-skill ceiling.
