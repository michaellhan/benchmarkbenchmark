"""Parse openai.com (Next.js RSC) pages into a document-order dump of headings, text, tables and charts.

Used by vendor_openai.py. Charts on openai.com are Vega-Lite specs embedded in the RSC payload with the exact
plotted values, and tables are RSC element trees, so no image reading is needed for those pages.
"""
import json
import re

INLINE = {"span", "b", "i", "strong", "em", "a", "sup", "sub", "code", "u", "s"}


def rsc_payload(html: str) -> str:
    out = []
    for c in re.findall(r"self\.__next_f\.push\((\[.*?\])\)</script>", html, re.S):
        try:
            a = json.loads(c)
        except Exception:
            continue
        if len(a) > 1 and isinstance(a[1], str):
            out.append(a[1])
    return "".join(out)


def rsc_rows(payload: str):
    """Split payload into {id: parsed_json} for lines of the form `hex:JSON`."""
    rows = {}
    order = []
    # rows are separated by newlines; a row starts with hexid:
    for m in re.finditer(r"(?m)^([0-9a-f]+):(.*)$", payload):
        rid, body = m.group(1), m.group(2)
        if not body or body[0] not in "[{\"":
            continue
        try:
            rows[rid] = json.loads(body)
            order.append(rid)
        except Exception:
            continue
    return rows, order


def text_of(node, rows, depth=0):
    if depth > 200:
        return ""
    if node is None or node is False or node is True:
        return ""
    if isinstance(node, str):
        if node.startswith("$$"):
            return node[1:]
        if re.fullmatch(r"\$L?[0-9a-f]+", node):
            ref = node.lstrip("$L").lstrip("$")
            if ref in rows:
                return text_of(rows[ref], rows, depth + 1)
            return ""
        if node.startswith("$"):
            return ""
        return node
    if isinstance(node, (int, float)):
        return str(node)
    if isinstance(node, list):
        if len(node) >= 4 and node[0] == "$" and isinstance(node[3], dict):
            tag = node[1]
            props = node[3]
            if tag == "br":
                return " "
            if tag == "sup":
                t = text_of(props.get("children"), rows, depth + 1)
                return f"[^{t}]" if t else ""
            t = text_of(props.get("children"), rows, depth + 1)
            if tag in ("p", "div", "li", "h1", "h2", "h3", "h4", "tr"):
                return t + " "
            return t
        return "".join(text_of(x, rows, depth + 1) for x in node)
    if isinstance(node, dict):
        return text_of(node.get("children"), rows, depth + 1)
    return ""


def walk(node, rows, out, depth=0, seen=None):
    """Emit ('h', level, text) / ('p', text) / ('table', [[cells]]) / ('chart', title, values, spec) in order."""
    if seen is None:
        seen = set()
    if depth > 300 or node is None:
        return
    if isinstance(node, str):
        if re.fullmatch(r"\$L?[0-9a-f]+", node):
            ref = node.lstrip("$L").lstrip("$")
            if ref in rows and ref not in seen:
                seen.add(ref)
                walk(rows[ref], rows, out, depth + 1, seen)
        return
    if isinstance(node, list):
        if len(node) >= 4 and node[0] == "$" and isinstance(node[3], dict):
            tag, props = node[1], node[3]
            if isinstance(props.get("data"), dict) and "vegaLiteSpec" in props["data"]:
                spec = props["data"]["vegaLiteSpec"]
                out.append(("chart", spec.get("title"), (spec.get("data") or {}).get("values"), spec))
                return
            if tag == "table":
                table = []
                collect_rows(props.get("children"), rows, table)
                out.append(("table", table))
                return
            if tag in ("h1", "h2", "h3", "h4", "h5"):
                out.append(("h", tag, text_of(props.get("children"), rows).strip()))
                return
            if tag in ("p", "li", "figcaption"):
                t = text_of(props.get("children"), rows).strip()
                if t:
                    out.append(("p", t))
                return
            for k in ("children", "content", "items", "slides", "tabs", "panels", "data"):
                if k in props:
                    walk(props[k], rows, out, depth + 1, seen)
            return
        for x in node:
            walk(x, rows, out, depth + 1, seen)
        return
    if isinstance(node, dict):
        for v in node.values():
            walk(v, rows, out, depth + 1, seen)


def collect_rows(node, rows, table, depth=0):
    if depth > 200 or node is None:
        return
    if isinstance(node, str):
        if re.fullmatch(r"\$L?[0-9a-f]+", node):
            ref = node.lstrip("$L").lstrip("$")
            if ref in rows:
                collect_rows(rows[ref], rows, table, depth + 1)
        return
    if isinstance(node, list):
        if len(node) >= 4 and node[0] == "$" and isinstance(node[3], dict):
            if node[1] == "tr":
                cells = []
                for c in flatten_cells(node[3].get("children"), rows):
                    cells.append(re.sub(r"\s+", " ", text_of(c[3].get("children"), rows)).strip())
                table.append(cells)
                return
            collect_rows(node[3].get("children"), rows, table, depth + 1)
            return
        for x in node:
            collect_rows(x, rows, table, depth + 1)


def flatten_cells(node, rows, depth=0):
    if depth > 50 or node is None:
        return
    if isinstance(node, str):
        if re.fullmatch(r"\$L?[0-9a-f]+", node):
            ref = node.lstrip("$L").lstrip("$")
            if ref in rows:
                yield from flatten_cells(rows[ref], rows, depth + 1)
        return
    if isinstance(node, list):
        if len(node) >= 4 and node[0] == "$" and isinstance(node[3], dict):
            if node[1] in ("td", "th"):
                yield node
            return
        for x in node:
            yield from flatten_cells(x, rows, depth + 1)


def parse_page(html: str):
    payload = rsc_payload(html)
    rows, order = rsc_rows(payload)
    out = []
    seen = set()
    # Start from rows in order; skip rows already reached via references.
    for rid in order:
        if rid in seen:
            continue
        seen.add(rid)
        walk(rows[rid], rows, out, 0, seen)
    return out


def dump(items) -> str:
    lines = []
    for it in items:
        if it[0] == "h":
            lines.append(f"\n## {it[2]}")
        elif it[0] == "p":
            lines.append(it[1])
        elif it[0] == "table":
            lines.append("[TABLE]")
            for r in it[1]:
                lines.append(" | ".join(r))
            lines.append("[/TABLE]")
        elif it[0] == "chart":
            title = it[1]
            if isinstance(title, dict):
                title = " / ".join(str(x) for x in [title.get("text"), title.get("subtitle")] if x)
            lines.append(f"[CHART] {title}")
            for v in it[2] or []:
                lines.append("   " + json.dumps(v, ensure_ascii=False))
    return "\n".join(lines)


if __name__ == "__main__":
    import sys
    print(dump(parse_page(open(sys.argv[1], encoding="utf-8").read())))
