"""Shared frontmatter parser. The lightweight router needs only the stdlib subset."""


def _strip_yaml_quotes(value: str) -> str:
    value = value.strip()
    if len(value) >= 2 and ((value[0] == '"' and value[-1] == '"') or (value[0] == "'" and value[-1] == "'")):
        return value[1:-1]
    return value


def parse_frontmatter(fm_text: str, *, use_yaml: bool = True) -> dict:
    """Parse YAML frontmatter using PyYAML when installed, or a pure-stdlib fallback."""
    if use_yaml:
        try:
            import yaml
        except ImportError:
            pass
        else:
            loaded = yaml.safe_load(fm_text)
            return loaded if isinstance(loaded, dict) else {}

    result: dict = {}
    lines = fm_text.splitlines()
    i = 0
    while i < len(lines):
        raw = lines[i]
        stripped = raw.strip()
        if not stripped or stripped.startswith("#"):
            i += 1
            continue
        if ":" not in raw or raw.startswith(" ") or raw.startswith("\t"):
            i += 1
            continue

        key, rest = raw.split(":", 1)
        key = key.strip()
        rest = rest.strip()

        if rest in ("|", ">", "|-", ">-"):
            block_lines: list[str] = []
            i += 1
            while i < len(lines) and (lines[i].startswith(" ") or lines[i].startswith("\t") or not lines[i].strip()):
                block_lines.append(lines[i].strip())
                i += 1
            joiner = "\n" if rest.startswith("|") else " "
            result[key] = joiner.join(part for part in block_lines if part).strip()
            continue

        if rest == "":
            # Possibly a bullet list, plain multiline scalar, or nested mapping on indented lines
            items: list[str] = []
            scalar_parts: list[str] = []
            has_nested_map = False
            j = i + 1
            while j < len(lines):
                nxt = lines[j]
                if not nxt.strip():
                    j += 1
                    continue
                lstripped = nxt.lstrip()
                if lstripped.startswith("- "):
                    items.append(_strip_yaml_quotes(lstripped[2:]))
                    j += 1
                elif nxt.startswith(" ") or nxt.startswith("\t"):
                    if ":" in lstripped and not lstripped.startswith(('"', "'")):
                        sub_k = lstripped.split(":", 1)[0].strip()
                        if sub_k and " " not in sub_k:
                            has_nested_map = True
                    if not has_nested_map:
                        scalar_parts.append(lstripped.strip())
                    j += 1
                else:
                    break
            if items:
                result[key] = items
            elif scalar_parts and not has_nested_map:
                result[key] = _strip_yaml_quotes(" ".join(scalar_parts))
            else:
                result[key] = ""
            i = j
            continue

        if rest.startswith("[") and rest.endswith("]"):
            inner = rest[1:-1].strip()
            result[key] = [_strip_yaml_quotes(item) for item in inner.split(",") if item.strip()] if inner else []
        else:
            result[key] = _strip_yaml_quotes(rest)
        i += 1
    return result
