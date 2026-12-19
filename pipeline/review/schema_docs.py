"""python -m pipeline.review.schema_docs 로 필드 목록을 갱신한다."""

from .validate import DATA, SCHEMA


def describe(field):
    if "$ref" in field:
        return field["$ref"].split("/")[-1]
    if "anyOf" in field:
        return " / ".join(map(describe, field["anyOf"]))
    if "enum" in field:
        return " / ".join(field["enum"])
    if field["type"] == "array":
        return f"{describe(field['items'])} 목록 (최소 {field['minItems']}개)"
    if isinstance(field["type"], list):
        return " / ".join(field["type"])
    return field.get("pattern", field.get("format", field["type"]))


def render():
    lines = [
        "# S2 스키마 필드 목록", "",
        "[schema.json](schema.json)에서 자동 생성한다. `python -m pipeline.review.schema_docs`로 갱신한다.",
        "모든 객체는 명시된 키만 허용한다. 필수 키의 값도 형식에 null이 있으면 비울 수 있다.", "",
        "| 객체 | 필드 | 필수 | 형식 또는 허용값 |", "|---|---|---|---|",
    ]
    for name, obj in {"sample": SCHEMA, **SCHEMA["$defs"]}.items():
        if "properties" not in obj:
            lines.append(f"| 공통 형식 | `{name}` | — | `{describe(obj)}` |")
            continue
        for key, field in obj["properties"].items():
            required = "예" if key in obj["required"] else "아니요"
            lines.append(f"| {name} | `{key}` | {required} | `{describe(field)}` |")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    (DATA / "schema.md").write_text(render(), encoding="utf-8")
