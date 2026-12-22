"""Export the API endpoint catalogue from the FastAPI OpenAPI schema.

Usage (from backend/):  PYTHONPATH=. python scripts/export_openapi.py
"""

from collections import defaultdict
from pathlib import Path

from app.main import app

schema = app.openapi()
groups: dict[str, list[tuple[str, str, str, str]]] = defaultdict(list)
for path, methods in schema.get("paths", {}).items():
    for method, operation in methods.items():
        if method.lower() not in {"get", "post", "patch", "put", "delete"}:
            continue
        tag = (operation.get("tags") or ["untagged"])[0]
        groups[tag].append(
            (
                method.upper(),
                path,
                operation.get("summary", ""),
                "auth" if operation.get("security") else "public",
            )
        )

lines = [
    "# API Endpoint Catalogue",
    "",
    "Generated from the FastAPI OpenAPI schema. Run the backend and open `/api/docs`",
    "for interactive documentation.",
    "",
]
total = 0
for tag in sorted(groups):
    lines += [f"## {tag.title()}", "", "| Method | Path | Summary | Access |", "|---|---|---|---|"]
    for method, path, summary, access in sorted(groups[tag], key=lambda row: row[1]):
        lines.append(f"| `{method}` | `{path}` | {summary} | {access} |")
        total += 1
    lines.append("")

output = Path(__file__).resolve().parents[2] / "docs" / "api" / "endpoint-catalog.md"
output.write_text("\n".join(lines))
print(f"wrote {total} endpoints to {output}")
