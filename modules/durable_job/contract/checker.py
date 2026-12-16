"""Stdlib checker for the uaef.job.v1 schema (UAEF W5, 06-CONTEXT D4).

It implements only the JSON-Schema subset the checked-in schema uses: type (a name or a list of names),
required, properties, items, enum, const, allOf and $ref into the same file's #/$defs. Keywords outside
that subset are ignored, never raised, so the schema can carry documentation keys.

A Python bool is never accepted as an integer or a number: JSON true is not 1 to a consumer.
"""
from __future__ import annotations

_TYPES = {
    "object": lambda v: isinstance(v, dict),
    "array": lambda v: isinstance(v, list),
    "string": lambda v: isinstance(v, str),
    "boolean": lambda v: isinstance(v, bool),
    "integer": lambda v: isinstance(v, int) and not isinstance(v, bool),
    "number": lambda v: isinstance(v, (int, float)) and not isinstance(v, bool),
    "null": lambda v: v is None,
}


def _resolve(schema: dict, ref: str) -> dict:
    prefix = "#/$defs/"
    if not ref.startswith(prefix):
        raise ValueError(f"only local #/$defs refs are supported, got {ref!r}")
    return schema["$defs"][ref[len(prefix):]]


def _walk(node: dict, value, path: str, root: dict, out: list[str]) -> None:
    if "$ref" in node:
        _walk(_resolve(root, node["$ref"]), value, path, root, out)
    for sub in node.get("allOf", ()):
        _walk(sub, value, path, root, out)
    if "type" in node:
        names = node["type"] if isinstance(node["type"], list) else [node["type"]]
        if not any(_TYPES[n](value) for n in names):
            out.append(f"{path}: expected {'|'.join(names)}, got {type(value).__name__}")
            return
    if value is None:
        return
    if "const" in node and value != node["const"]:
        out.append(f"{path}: expected const {node['const']!r}, got {value!r}")
    if "enum" in node and value not in node["enum"]:
        out.append(f"{path}: {value!r} not in enum")
    if isinstance(value, dict):
        for key in node.get("required", ()):
            if key not in value:
                out.append(f"{path}.{key}: missing required key")
        for key, sub in node.get("properties", {}).items():
            if key in value:
                _walk(sub, value[key], f"{path}.{key}", root, out)
    if isinstance(value, list) and "items" in node:
        for i, item in enumerate(value):
            _walk(node["items"], item, f"{path}[{i}]", root, out)


def validate(obj, def_name: str, schema: dict | None = None) -> list[str]:
    """Problems with obj against #/$defs/<def_name>; [] means it conforms. Each problem names the JSON path."""
    if schema is None:
        from modules.durable_job import contract
        schema = contract.load_schema()
    if def_name not in schema.get("$defs", {}):
        raise KeyError(f"no $defs/{def_name} in schema")
    out: list[str] = []
    _walk(schema["$defs"][def_name], obj, "$", schema, out)
    return out


__all__ = ["validate"]
