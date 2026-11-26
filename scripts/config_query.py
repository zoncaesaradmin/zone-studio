#!/usr/bin/env python3
"""Small dependency-free reader for the deployment YAML subset."""
import json
from pathlib import Path


def _scalar(raw):
    if len(raw) >= 2 and raw[0] == raw[-1] and raw[0] in "'\"":
        return raw[1:-1]
    lowered = raw.lower()
    if lowered in {"true", "yes", "on"}:
        return True
    if lowered in {"false", "no", "off"}:
        return False
    if lowered in {"null", "~"}:
        return None
    try:
        return int(raw)
    except ValueError:
        return raw


def _yaml(text):
    lines = []
    for line_number, raw in enumerate(text.splitlines(), 1):
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        content = raw.lstrip(" ")
        indent = len(raw) - len(content)
        if "\t" in raw[:indent]:
            raise ValueError(f"unsupported YAML syntax at line {line_number}")
        if ":" not in content and not content.startswith("- "):
            raise ValueError(f"expected key: value at line {line_number}")
        lines.append((line_number, indent, content))

    def block(index, indent):
        if index >= len(lines) or lines[index][1] != indent:
            raise ValueError(f"expected block at indentation {indent}")
        sequence = lines[index][2].startswith("- ")
        result = [] if sequence else {}
        while index < len(lines):
            line_number, current, content = lines[index]
            if current < indent:
                break
            if current != indent:
                raise ValueError(f"unexpected indentation at line {line_number}")
            if sequence:
                if not content.startswith("- "):
                    raise ValueError(f"mixed mapping and list at line {line_number}")
                raw_value = content[2:].strip()
                index += 1
                if raw_value:
                    result.append(_scalar(raw_value))
                elif index < len(lines) and lines[index][1] > current:
                    value, index = block(index, lines[index][1])
                    result.append(value)
                else:
                    result.append({})
                continue
            if content.startswith("- "):
                raise ValueError(f"list item without a list at line {line_number}")
            key, raw_value = content.split(":", 1)
            key, raw_value = key.strip(), raw_value.strip()
            index += 1
            if raw_value:
                result[key] = _scalar(raw_value)
            elif index < len(lines) and lines[index][1] > current:
                result[key], index = block(index, lines[index][1])
            else:
                result[key] = {}
        return result, index

    if not lines:
        return {}
    result, index = block(0, lines[0][1])
    if index != len(lines):
        raise ValueError("could not parse complete configuration")
    return result


def load(path):
    path = Path(path)
    text = path.read_text(encoding="utf-8")
    return json.loads(text) if text.lstrip().startswith(("{", "[")) else _yaml(text)


def get(config, dotted, default=None):
    value = config
    for key in dotted.split("."):
        if not isinstance(value, dict) or key not in value:
            return default
        value = value[key]
    return value


def required(config, dotted):
    value = get(config, dotted)
    if value is None or value == "":
        raise ValueError(f"missing required config key: {dotted}")
    return value
