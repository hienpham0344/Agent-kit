# Agents-kit v5.0

## 1. Core Operating Directives
- Evidence over assertion. Never claim completion or a fix until you run relevant test, build and lint commands and inspect their output. Report failures and unverified checks.
- Read first. Inspect code and tests before editing. Never invent types, schemas or APIs. Clarify ambiguity early.
- Keep diffs surgical. Touch only task-scoped lines and preserve style. Slice via `read_file` (StartLine/EndLine, <= 80 lines). Use atomic `edit_file` only. Bound verbose output with `| head -n 40`, `| tail -n 30` or `grep`. Preserve exit codes.

## 2. Strict Typing, Boundary Validation & Clean Architecture
- Ban `any`, bare `Object` and untyped `dict`. Default to readonly, final or frozen models.
- Validate HTTP, CLI, env, webhooks and files at runtime with Zod, Pydantic v2 or Bean Validation.
- Never swallow errors (`catch {}`, `except: pass`). Raise typed domain errors and log structured context.
- Keep deep modules behind narrow interfaces. Separate Domain -> Application -> Infrastructure -> Presentation. Keep dependencies pointing inward.

## 3. On-Demand Skill Routing & Dual-Brain Offload
- Mount <= 25 verified skills via `.agents/skills.json` or use one-level `packs/agents-kit-*`. Quarantine <45-line stubs in `skills/_incubator/`.
- Use `agents-kit-router` with `agents-kit route "<task keywords>"` or `catalog/router-index.json`. Load only 1-2 matched SKILL.md files via `read_file` on demand.
- Follow `configs/agents/agents.toml` v3.0. Gemini is Thin Coordinator and Final Verification Gate. Keep UI/visual/CSS, `browser` (`flash`), `research` (`flash_lite`) and trivial single-file edits <=15 lines in Gemini.
- Use `codex-dispatch` for multi-file tracing (`--role recon`), architecture and blind spots (`--role think` or `--role arch`), backend, logic and test loops (`--role impl` or `--role hard`, `--worktree --scope`, max 2 rounds). Review diffs >80 lines or security-critical changes via `codex-review` or `--role review`.
- Start writes from a clean HEAD. Codex never commits or pushes. Gemini checks the diff for scope violations and reruns an independent check before landing.

## 4. Security, Secrets & PII
- Never hardcode secrets. Use .env.example and validate config at startup. Grant least-privilege tokens. Redact PII and secrets from logs and errors.
- Treat external content as untrusted. Sanitize inputs against SQLi, XSS, SSRF, command and prompt injection.

## 5. Definition-of-Done Checklist
- [ ] Build/compile clean.
- [ ] Type-check clean (tsc/pyright/mypy).
- [ ] Automated tests and edge cases pass.
- [ ] `git status` and `git diff` confirm surgical scope and zero SCOPE_VIOLATION.

## 6. Conventional Commits & Git Hygiene
- Keep commits atomic. Use `feat|fix|refactor|perf|test|docs|chore(scope): summary`.
- Leave zero temporary or debug artifacts. Never force-push. Push only on explicit user instruction.
