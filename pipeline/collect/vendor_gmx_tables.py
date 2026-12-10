"""Table extraction for vendor_google / vendor_meta / vendor_xai pages (stdlib only).

extract(text) returns a list of tables in document order. Each table is a dict:
  grid    - list of rows (lists of cell strings), colspan/rowspan expanded
  header_rows - how many leading rows came from <thead>/<th> (best effort)
  heading - nearest preceding h1-h4 / markdown heading text
  caption - <caption>/<figcaption> text if any
  kind    - html | md | grid (xAI div grids)
"""
import html as htmllib
import re
from html.parser import HTMLParser

BLOCK_TAGS = {"p", "div", "br", "li", "tr", "h1", "h2", "h3", "h4", "h5", "h6", "section", "figure"}
SKIP_TAGS = {"script", "style", "noscript", "svg", "head", "math"}


def norm(s: str) -> str:
    s = htmllib.unescape(s)
    s = s.replace("‑", "-").replace("‐", "-").replace("−", "-").replace(" ", " ")
    s = s.replace(" ", " ").replace(" ", " ").replace("​", "")
    s = re.sub(r"\s+", " ", s).strip()
    s = re.sub(r"\s*\u2016[\s\u2016]*", "\u2016", s).strip("\u2016 ")
    return s


class _P(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tables = []      # finished tables
        self.stack = []       # open tables (nested)
        self.skip = 0
        self.heading = ""
        self.in_heading = None
        self.hbuf = []
        self.cap_mode = 0
        self.capbuf = []
        self.last_caption = ""
        self.math_alt = []
        self.fig_stack = []
        # xAI grids
        self.grid_depth = None
        self.depth = 0
        self.grid_rows = None
        self.grid_row = None
        self.grid_cell = None
        self.grid_cell_depth = None
        self.grid_row_depth = None
        self.grid_container_depth = None

    # ---- helpers
    def _cell_text_append(self, data):
        if self.stack:
            t = self.stack[-1]
            if t["cell"] is not None:
                t["cell"].append(data)
        if self.grid_cell is not None:
            self.grid_cell.append(data)

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in ("img", "br", "hr", "meta", "link", "input", "source", "col", "wbr"):
            if tag == "br":
                self._cell_text_append(" ")
            if tag == "img" and a.get("alt") and self.stack and self.stack[-1]["cell"] is not None:
                pass
            return
        self.depth += 1
        if tag in SKIP_TAGS:
            if tag == "math" and a.get("alttext"):
                # arXiv HTML: keep LaTeX alt text for numbers rendered as math
                self._cell_text_append(" " + a["alttext"] + " ")
            self.skip += 1
            return
        if self.skip:
            return
        if tag in ("span", "div", "p", "small", "li", "ul", "figcaption"):
            self._cell_text_append(" \u2016 ")
        elif tag == "sup":
            self._cell_text_append("\u2045")
        if tag in ("h1", "h2", "h3", "h4"):
            self.in_heading = tag
            self.hbuf = []
        if tag in ("caption", "figcaption"):
            self.cap_mode += 1
            self.capbuf = []
        if tag == "figure":
            self.fig_stack.append({"tables": [], "caption": ""})
        if tag == "table":
            self.stack.append({"rows": [], "row": None, "cell": None, "span": None, "th_rows": 0,
                               "row_all_th": True, "heading": self.heading, "caption": ""})
            return
        if self.stack:
            t = self.stack[-1]
            if tag == "tr":
                t["row"] = []
                t["row_all_th"] = True
            elif tag in ("td", "th"):
                if t["row"] is None:
                    t["row"] = []
                t["cell"] = []
                try:
                    cs = int(a.get("colspan", 1) or 1)
                except ValueError:
                    cs = 1
                try:
                    rs = int(a.get("rowspan", 1) or 1)
                except ValueError:
                    rs = 1
                t["span"] = (min(cs, 50), min(rs, 200))
                if tag == "td":
                    t["row_all_th"] = False
        # xAI div grids: a container whose children rows carry style --evals-cols
        style = a.get("style", "") or ""
        if tag == "div" and "--evals-cols" in style:
            if self.grid_rows is None:
                self.grid_rows = []
                self.grid_container_depth = self.depth
                self.grid_heading = self.heading
                # container itself may also be the first row; rows are nested divs with same style
            elif self.grid_row is None:
                self.grid_row = []
                self.grid_row_depth = self.depth
            return
        if tag == "div" and self.grid_row is not None and self.grid_cell is None and \
                self.depth == self.grid_row_depth + 1:
            self.grid_cell = []
            self.grid_cell_depth = self.depth

    def handle_endtag(self, tag):
        if tag in ("img", "br", "hr", "meta", "link", "input", "source", "col", "wbr"):
            return
        if tag in SKIP_TAGS:
            self.skip = max(0, self.skip - 1)
            self.depth -= 1
            return
        if self.skip:
            self.depth -= 1
            return
        if tag == "figure" and self.fig_stack:
            fr = self.fig_stack.pop()
            for tb in fr["tables"]:
                if not tb["caption"]:
                    tb["caption"] = fr["caption"]
            if self.fig_stack:
                self.fig_stack[-1]["tables"].extend(fr["tables"])
        if tag in ("span", "div", "p", "small", "li"):
            self._cell_text_append(" \u2016 ")
        elif tag == "sup":
            self._cell_text_append("\u2046")
        if tag in ("h1", "h2", "h3", "h4") and self.in_heading == tag:
            self.heading = norm("".join(self.hbuf))
            self.in_heading = None
        if tag in ("caption", "figcaption") and self.cap_mode:
            self.cap_mode -= 1
            cap = norm("".join(self.capbuf))
            if tag == "caption" and self.stack:
                self.stack[-1]["caption"] = cap
            elif self.fig_stack:
                if not self.fig_stack[-1]["caption"]:
                    self.fig_stack[-1]["caption"] = cap
        if self.stack:
            t = self.stack[-1]
            if tag in ("td", "th") and t["cell"] is not None:
                t["row"].append((norm("".join(t["cell"])), t["span"]))
                t["cell"] = None
            elif tag == "tr" and t["row"] is not None:
                t["rows"].append((t["row"], t["row_all_th"]))
                t["row"] = None
            elif tag == "table":
                t = self.stack.pop()
                if t["row"]:
                    t["rows"].append((t["row"], t["row_all_th"]))
                grid, nth = _expand(t["rows"])
                if grid:
                    tb = {"grid": grid, "header_rows": nth, "heading": t["heading"],
                          "caption": t["caption"] if t["caption"] != t.get("_inherited") else "", "kind": "html"}
                    self.tables.append(tb)
                    if self.fig_stack:
                        self.fig_stack[-1]["tables"].append(tb)
        # grids
        if self.grid_cell is not None and tag == "div" and self.depth == self.grid_cell_depth:
            self.grid_row.append(norm("".join(self.grid_cell)))
            self.grid_cell = None
        elif self.grid_row is not None and tag == "div" and self.depth == self.grid_row_depth:
            self.grid_rows.append(self.grid_row)
            self.grid_row = None
        elif self.grid_rows is not None and tag == "div" and self.depth == self.grid_container_depth:
            if self.grid_rows:
                self.tables.append({"grid": self.grid_rows, "header_rows": 1, "heading": self.grid_heading,
                                    "caption": "", "kind": "grid"})
            self.grid_rows = None
        self.depth -= 1

    def handle_data(self, data):
        if self.skip:
            return
        if self.in_heading:
            self.hbuf.append(data)
        if self.cap_mode:
            self.capbuf.append(data)
        self._cell_text_append(data)


def _expand(rows):
    grid = []
    pending = {}  # (r, c) -> text from rowspan
    nth = 0
    counting_header = True
    for r, (cells, all_th) in enumerate(rows):
        out = []
        c = 0
        it = iter(cells)
        cur = next(it, None)
        while cur is not None or (r, c) in pending:
            if (r, c) in pending:
                out.append(pending.pop((r, c)))
                c += 1
                continue
            text, (cs, rs) = cur
            for k in range(cs):
                out.append(text)
                for dr in range(1, rs):
                    pending[(r + dr, c)] = text
                c += 1
            cur = next(it, None)
        # flush trailing pending
        while (r, c) in pending:
            out.append(pending.pop((r, c)))
            c += 1
        if counting_header and all_th and cells:
            nth += 1
        else:
            counting_header = False
        grid.append(out)
    width = max((len(x) for x in grid), default=0)
    grid = [x + [""] * (width - len(x)) for x in grid]
    return grid, nth


MD_ROW = re.compile(r"^\s*\|(.*)\|\s*$")
MD_SEP = re.compile(r"^\s*\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)*\|?\s*$")


def md_tables(text: str):
    out = []
    lines = text.splitlines()
    heading = ""
    i = 0
    while i < len(lines):
        ln = lines[i]
        m = re.match(r"^\s{0,3}#{1,6}\s+(.*)$", ln)
        if m and m.group(1).strip():
            heading = norm(re.sub(r"[*_`]", "", m.group(1)))
        if MD_ROW.match(ln) and i + 1 < len(lines) and MD_SEP.match(lines[i + 1]):
            hdr = [norm(re.sub(r"\*\*|`", "", c)) for c in MD_ROW.match(ln).group(1).split("|")]
            rows = [hdr]
            j = i + 2
            while j < len(lines) and MD_ROW.match(lines[j]):
                rows.append([norm(re.sub(r"\*\*|`", "", c)) for c in MD_ROW.match(lines[j]).group(1).split("|")])
                j += 1
            width = max(len(r) for r in rows)
            rows = [r + [""] * (width - len(r)) for r in rows]
            out.append({"grid": rows, "header_rows": 1, "heading": heading, "caption": "", "kind": "md",
                        "line": i + 1})
            i = j
            continue
        i += 1
    return out


def extract(text: str, is_markdown: bool = False):
    tables = []
    if is_markdown:
        # markdown files may embed raw HTML tables; parse those with headings from the markdown
        tables.extend(md_tables(text))
        # convert markdown headings to <h3> so the HTML parser sees them
        conv = re.sub(r"(?m)^\s{0,3}#{1,6}\s+(.+)$", lambda m: "<h3>" + m.group(1) + "</h3>", text)
        p = _P()
        p.feed(conv)
        p.close()
        html_t = p.tables
        # order: approximate by position of headings is not needed; keep md first then html
        tables.extend(html_t)
        return tables
    p = _P()
    p.feed(text)
    p.close()
    return p.tables
