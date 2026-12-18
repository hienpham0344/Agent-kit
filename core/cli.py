"""
CLI Helper Utilities and Subprocess Execution Wrapper.
Ensures subprocess exit codes are reliably propagated and output formatting is consistent.
"""

import sys

def safe_run_subprocess(cmd: list[str], check: bool = False, capture_output: bool = False) -> int:
    """
    Execute subprocess command, ensuring exit codes are properly returned and handled.
    """
    import subprocess
    try:
        res = subprocess.run(cmd, check=check, capture_output=capture_output, text=True)
        return res.returncode
    except subprocess.CalledProcessError as e:
        return e.returncode
    except Exception as e:
        sys.stderr.write(f"Command execution error: {e}\n")
        return 1


def add_route_arguments(parser):
    parser.add_argument("query")
    parser.add_argument("--top", type=int, default=5)
    parser.add_argument("--json", action="store_true")


def cmd_route(args, kit_dir):
    import json
    from core.skill_index import route_skills

    try:
        results = route_skills(kit_dir, args.query, args.top)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise SystemExit(f"Cannot read router index: {exc}") from exc
    if args.json:
        print(json.dumps(results, ensure_ascii=False))
    else:
        for skill in results:
            print(f"{skill['path']}  {skill['summary']}")


def cmd_build_packs(args):
    import json
    from tools.pack_builder import build_packs

    try:
        report = build_packs(args.kit_dir, args.output_dir, args.max_per_pack, args.copy)
    except (OSError, ValueError) as exc:
        raise SystemExit(f"Cannot build packs: {exc}") from exc
    if args.json:
        print(json.dumps(report, ensure_ascii=False))
    else:
        for name, pack in report["packs"].items():
            print(f"{name}  {pack['count']} skills")
        print(f"{report['total_skills']} skills in {report['output_dir']}")


def cmd_quarantine_stubs(args):
    from tools.quarantine_stubs import quarantine_stubs

    try:
        report = quarantine_stubs(args.kit_dir, args.min_lines, args.dry_run, args.index_only, args.output)
    except (OSError, ValueError) as exc:
        raise SystemExit(f"Cannot quarantine stubs: {exc}") from exc
    print(f"{report['verified_count']} verified, {report['incubator_count']} incubator")
    if args.dry_run:
        for path in report["stubs"]:
            print(f"Would move {path}")
    elif not args.index_only:
        print(f"Moved {len(report['moved'])} stubs")
    if report["output"]:
        print(f"Index written to {report['output']}")


def cmd_import_github(args, kit_dir):
    import json
    from tools.github_importer import import_github_skills

    skills_set = {s.strip().lower() for s in args.skills.split(",") if s.strip()} or None
    exclude_set = {s.strip().lower() for s in args.exclude.split(",") if s.strip()} or None
    try:
        report = import_github_skills(
            args.source,
            args.category,
            kit_dir=kit_dir,
            skills_filter=skills_set,
            exclude_filter=exclude_set,
            upstream_label=args.upstream,
            force=args.force,
            include_stubs=args.include_stubs,
            sync_catalog=not args.no_sync,
        )
    except (OSError, ValueError, RuntimeError) as exc:
        raise SystemExit(f"Cannot import GitHub skills: {exc}") from exc

    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"Imported {report['imported_count']} skill(s) from {report['repository']} -> skills/{report['category']}/")
        for name in report["imported"]:
            print(f"  + {name}")
        for item in report["skipped"]:
            print(f"  - skipped {item['skill']}: {item['reason']}")

