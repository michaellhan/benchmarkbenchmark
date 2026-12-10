"""Table extraction (markdown pipe tables + HTML <table>) and interpretation into score rows.

Used by vendor_open_parse.py. Conservative on purpose: a row/column that cannot be read unambiguously is
dropped and logged, never guessed.
"""
import html
import re
from html.parser import HTMLParser

# ---------------------------------------------------------------- model -> org
ORG_PATTERNS = [
    ("HFL", r"\bchinese[- ]?(alpaca|llama)"),
    ("DeepSeek", r"deepseek|\bds-?v\d|\bds-r1|\bds-?coder|\bds-?math"),
    ("NVIDIA", r"nemotron|minitron|\bnvidia\b|^n-nano\b|^nano[- ]v\d|llama-?3\.\d-nemo"),
    ("AI2", r"\bolmo|\btulu|\btülu|\bmolmo|olmoe"),
    ("Alibaba", r"qwen|\bqwq\b|\bqvq\b"),
    ("Moonshot AI", r"\bkimi|moonlight"),
    ("Zhipu AI", r"\bglm|chatglm|codegeex|cogvlm"),
    ("MiniMax", r"minimax|\babab"),
    ("Mistral AI", r"mistral|mixtral|magistral|devstral|ministral|codestral|pixtral|voxtral|[a-z]stral\b"),
    ("Microsoft", r"\bphi[- ]?\d|\bphi-?mini|\bphi\b|\bphimoe|wizardlm|wizardmath|wizardcoder|\borca"),
    ("Cohere", r"\bcommand[- ]?(r|a)\b|command[- ]r|c4ai|\baya\b|\baya[- ]"),
    ("01.AI", r"\byi[- ](\d|lightning|large|vl|coder)|\byi-?\d|\byi\b"),
    ("Amazon", r"\bnova\b"),
    ("TII", r"falcon"),
    ("Baichuan", r"baichuan"),
    ("Shanghai AI Lab", r"internlm|intern-?s1|internvl"),
    ("StepFun", r"\bstep[- ]?\d|stepfun|\bstep-?audio|\bstep-?video"),
    ("ByteDance", r"\bseed[- ]|seed-?oss|seed-?coder|seed-?thinking|seed-?prover|doubao|ui-tars|\bseed\d|bfs-?prover|"
                  r"stable-?diffcoder"),
    ("MetaMath (academic)", r"\bmetamath"),
    ("EleutherAI", r"\bpythia|gpt-?j\b|gpt-?neox?\b|gpt-?neo-|\bllemma"),
    ("Google", r"gemini|gemma|\bpalm|\bbard\b|flan-|codegemma|minerva"),
    ("OpenAI", r"oai-oss|\bgpt|\bo1\b|\bo1-|\bo3\b|\bo3-|\bo4[- ]mini|\bo3[- ]mini|\bo1[- ](mini|preview|pro)|chatgpt|codex|"
               r"text-davinci|openai"),
    ("Anthropic", r"claude|\bopus\b|\bsonnet\b|\bhaiku\b|\bfable\b|\bmythos\b"),
    ("xAI", r"\bgrok"),
    ("Meta", r"llama|\bopt-\d|galactica"),
    ("IBM", r"granite"),
    ("Hugging Face", r"smollm|zephyr|starcoder|olympiccoder|open-?r1"),
    ("Bespoke Labs", r"bespoke-?stratos|bespoke-?minicheck"),
    ("Open Thoughts", r"openthinker"),
    ("Tencent", r"hunyuan"),
    ("Baidu", r"\bernie"),
    ("Xiaomi", r"\bmimo"),
    ("Ant Group", r"\bling[- ]|\bring[- ]|\bling-?\d"),
    ("LG AI", r"exaone"),
    ("Snowflake", r"arctic"),
    ("Databricks", r"\bdbrx"),
    ("AI21", r"jamba|jurassic"),
    ("Reka", r"\breka"),
    ("Inflection", r"inflection"),
    ("Upstage", r"\bsolar\b"),
    ("Salesforce", r"xlam|\bxgen"),
    ("BigScience", r"\bbloom"),
    ("Stability AI", r"stablelm|stablebeluga|stablecode"),
    ("MosaicML", r"\bmpt[- ]\d|\bmpt\b"),
    ("GAIR", r"gairmath|\babel\b"),
    ("LLM360", r"\bk2-think|\bamber\b|crystalcoder"),
    ("Kuaishou", r"kwaipilot|\bkat-|klear"),
    ("Meituan", r"longcat"),
    ("Liquid AI", r"\blfm"),
    ("OpenBMB", r"minicpm"),
    ("Nous Research", r"\bhermes"),
    ("Skywork", r"skywork"),
    ("LMSYS", r"\bvicuna"),
    ("Stanford", r"\balpaca-\d|\balpaca\b(?! ?eval)"),
    ("INF / M-A-P", r"opencoder"),
    ("LeanDojo", r"reprover"),
    ("BAAI", r"\baquila|\bemu\d|\bbge-"),
    ("Salesforce", r"blip"),
    ("LLaVA (academic)", r"\bllava"),
    ("Moonshot AI", r"\bk1\.5\b"),
]
ORG_RES = [(o, re.compile(p, re.I)) for o, p in ORG_PATTERNS]


PAGE_ALIAS = {"rx": None, "org": "", "self": None}   # per-vendor shorthand headers (e.g. 'V4-Pro High' on DeepSeek pages)


def set_page_alias(pattern, org):
    PAGE_ALIAS["rx"] = re.compile(pattern, re.I) if pattern else None
    PAGE_ALIAS["org"] = org


NOT_MODEL = re.compile(r"^(claude code|codex( cli)?|opencode|openhands|cline|cursor|roo ?code|kilo ?code|"
                       r"mini-?swe(-agent)?|swe-?agent|aider|pi|terminus(-\d)?|gemini cli|qwen code|kimi cli|"
                       r"human|humans|human expert|random|chance|sota|previous sota)$", re.I)


def model_org(label: str) -> str:
    if NOT_MODEL.match(label.strip()):
        return ""
    s = label.replace("ü", "u").replace("Ü", "U")
    for org, rx in ORG_RES:
        if rx.search(s):
            return org
    if PAGE_ALIAS["rx"] is not None and PAGE_ALIAS["rx"].search(s.strip()):
        return PAGE_ALIAS["org"]
    return ""


# ---------------------------------------------------------------- cell cleaning
SUP = re.compile(r"<(sup|sub)[^>]*>((?:(?!<(?:sup|sub)[ >]).)*?)</\1>", re.I | re.S)
TAGS = re.compile(r"<[^>]+>")
FOOT = re.compile(r"\[\^?[0-9a-z*]{1,3}\]|\^\{?[0-9*†‡]+\}?|[¹²³⁴⁵⁶⁷⁸⁹⁰†‡§¶♠♣♦♥*]+|\\\*")


FOOTLIKE = re.compile(r"^\s*(\[?[\d,*†‡§¶#a-zA-Z]{0,3}\]?|[+\-±↑↓▲▼]\s*\d+(\.\d+)?%?|\(?[+\-±]\s*\d+(\.\d+)?\)?)\s*$")


def _sup_repl(m):
    inner = TAGS.sub("", m.group(0))
    return "" if FOOTLIKE.match(html.unescape(inner)) else " " + inner + " "


def clean_text(s: str) -> str:
    for _ in range(3):
        s2 = SUP.sub(_sup_repl, s)
        if s2 == s:
            break
        s = s2
    s = re.sub(r"<br\s*/?>", " ", s, flags=re.I)
    s = TAGS.sub("", s)
    s = html.unescape(s)
    s = re.sub("[\u200b\u200c\u200d\u2060\ufeff]", "", s)
    s = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", s)           # images
    s = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", s)        # links -> text
    s = s.replace("**", "").replace("__", "")
    s = re.sub(r"(?<!\w)_(\S.*?\S|\S)_(?!\w)", r"\1", s)    # _italic_
    s = s.replace("`", "")
    s = FOOT.sub("", s)
    s = s.replace("‑", "-").replace("‐", "-").replace("–", "-").replace("—", "—")
    s = s.replace("\xa0", " ").replace(" ", " ").replace(" ", " ")
    s = re.sub(r"\s+", " ", s).strip()
    return s


MISSING = {"", "-", "—", "–", "--", "n/a", "na", "x", "?", "/", "×", "✗", "N/A", "NA", "unk", "unknown", "none",
           "nan", "*", "•", "-/-", "\\", "/ ", "TBD", "tbd", "--%"}
MISSING_L = {m.lower() for m in MISSING}
NUMRE = re.compile(r"^(-?\d+(?:\.\d+)?)\s*(%?)\s*(\(([^()]*)\)|(?:±|\+/-|\+-)\s*(\d+(?:\.\d+)?)%?)?$")


def parse_value(cell: str):
    """Return (value, had_pct, extra) or None. Accepts '88.5', '88.5%', '88.5 (90.1)'. Rejects anything else."""
    c = cell.strip().replace(",", "") if re.fullmatch(r"-?\d{1,3}(,\d{3})+(\.\d+)?%?", cell.strip()) else cell.strip()
    c = c.strip()
    if c.lower() in {m.lower() for m in MISSING}:
        return None
    m = NUMRE.match(c)
    if not m:
        return None
    if m.group(5):
        return float(m.group(1)), bool(m.group(2)), "±" + m.group(5)
    return float(m.group(1)), bool(m.group(2)), (m.group(4) or "").strip()


# ---------------------------------------------------------------- markdown tables
SEP = re.compile(r"^\s*\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)+\|?\s*$")


def split_row(line: str):
    s = line.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|") and not s.endswith("\\|"):
        s = s[:-1]
    # split on | not inside backticks / escaped
    parts, cur, esc = [], "", False
    for ch in s:
        if ch == "\\" and not esc:
            esc = True
            cur += ch
            continue
        if ch == "|" and not esc:
            parts.append(cur)
            cur = ""
        else:
            cur += ch
        esc = False
    parts.append(cur)
    return [p.strip() for p in parts]


HEAD_RE = re.compile(r"^\s{0,3}(#{1,6})\s+(.*)$")


def md_tables(text: str):
    """Yield dict(rows=[[raw cells]], header_rows=1, context=heading, kind='md', start_line)."""
    lines = text.split("\n")
    heading = ""
    recent = []
    i = 0
    while i < len(lines):
        ln = lines[i]
        hm = HEAD_RE.match(ln)
        if hm:
            heading = clean_text(hm.group(2))
            recent = []
        if "|" in ln and i + 1 < len(lines) and SEP.match(lines[i + 1]):
            rows = [split_row(ln)]
            j = i + 2
            while j < len(lines) and "|" in lines[j] and lines[j].strip():
                if not SEP.match(lines[j]):
                    rows.append(split_row(lines[j]))
                j += 1
            ctx = " / ".join([heading] + recent[-2:]) if heading else " / ".join(recent[-2:])
            yield dict(rows=rows, header_rows=1, context=ctx, kind="md", start_line=i + 1, spans=None)
            i = j
            recent = []
            continue
        t = clean_text(ln)
        if t and not t.startswith("|") and len(t) < 200:
            recent.append(t)
        i += 1


# ---------------------------------------------------------------- HTML tables
class _TP(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tables = []      # finished: dict(rows, header_flags, context)
        self.stack = []       # open tables
        self.cell = None
        self.sup = 0
        self.heading = ""
        self.in_head = None
        self.headbuf = ""
        self.textbuf = ""
        self.figs = []
        self.hstack = []
        self.supmarks = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in ("h1", "h2", "h3", "h4", "h5", "summary", "caption", "figcaption"):
            self.in_head = tag
            self.headbuf = ""
        if tag == "figure":
            self.figs.append(dict(caption="", tables=[]))
        if tag in ("annotation", "annotation-xml"):
            self.sup += 1
            return
        if tag in ("sub", "sup"):
            self.supmarks.append(len(self.cell["text"]) if self.cell is not None else None)
            return
        if tag == "table":
            self.stack.append(dict(rows=[], thead=False, cur=None, context=" > ".join(h for _, h in self.hstack), flags=[],
                                   line=self.getpos()[0]))
        elif not self.stack:
            return
        t = self.stack[-1] if self.stack else None
        if t is None:
            return
        if tag == "thead":
            t["thead"] = True
        elif tag == "tbody":
            t["thead"] = False
        elif tag == "tr":
            t["cur"] = []
            t["rows"].append(t["cur"])
            t["flags"].append(t["thead"])
        elif tag in ("td", "th"):
            if t["cur"] is None:
                t["cur"] = []
                t["rows"].append(t["cur"])
                t["flags"].append(t["thead"])
            try:
                rs = int(re.sub(r"\D", "", a.get("rowspan") or "1") or 1)
                cs = int(re.sub(r"\D", "", a.get("colspan") or "1") or 1)
            except ValueError:
                rs = cs = 1
            self.cell = dict(text="", rs=max(1, min(rs, 200)), cs=max(1, min(cs, 50)), th=(tag == "th"))
            t["cur"].append(self.cell)
        elif tag == "br" and self.cell is not None:
            self.cell["text"] += " "

    def handle_endtag(self, tag):
        if tag in ("annotation", "annotation-xml"):
            self.sup = max(0, self.sup - 1)
            return
        if tag in ("sub", "sup"):
            mark = self.supmarks.pop() if self.supmarks else None
            if mark is not None and self.cell is not None:
                inner = self.cell["text"][mark:]
                if FOOTLIKE.match(inner):
                    self.cell["text"] = self.cell["text"][:mark]
                else:
                    self.cell["text"] = self.cell["text"][:mark] + " " + inner + " "
            return
        if tag == "figcaption" and self.figs:
            self.figs[-1]["caption"] = clean_text(self.headbuf)
        if tag == "figure" and self.figs:
            f = self.figs.pop()
            for t in f["tables"]:
                t["caption"] = f["caption"]
        if tag in ("td", "th"):
            self.cell = None
        if self.in_head == tag:
            self.heading = clean_text(self.headbuf)
            if tag[0] == "h" and tag[1:].isdigit() and self.heading:
                lvl = int(tag[1:])
                while self.hstack and self.hstack[-1][0] >= lvl:
                    self.hstack.pop()
                self.hstack.append((lvl, self.heading))
            if self.stack and tag == "caption":
                self.stack[-1]["context"] = (self.stack[-1]["context"] + " / " + self.heading).strip(" /")
            self.in_head = None
        if tag == "table" and self.stack:
            t = self.stack.pop()
            t.setdefault("caption", "")
            self.tables.append(t)
            if self.figs:
                self.figs[-1]["tables"].append(t)

    def handle_data(self, data):
        if self.in_head and not self.sup:
            self.headbuf += data
        if self.cell is not None and not self.sup:
            self.cell["text"] += data


def expand_spans(rows):
    """rows of cell dicts with rs/cs -> rectangular grid of strings; spanned copies marked."""
    grid = {}
    nrows = len(rows)
    for r, row in enumerate(rows):
        c = 0
        for cell in row:
            while (r, c) in grid:
                c += 1
            for dr in range(cell["rs"]):
                for dc in range(cell["cs"]):
                    if r + dr < nrows:
                        grid[(r + dr, c + dc)] = (cell["text"], dr > 0 or dc > 0, cell["th"])
            c += cell["cs"]
    ncols = max([k[1] for k in grid] + [-1]) + 1
    out, spanned, th = [], [], []
    for r in range(nrows):
        out.append([clean_text(grid.get((r, c), ("", False, False))[0]) for c in range(ncols)])
        spanned.append([grid.get((r, c), ("", False, False))[1] for c in range(ncols)])
        th.append([grid.get((r, c), ("", False, False))[2] for c in range(ncols)])
    return out, spanned, th


def html_tables(text: str):
    p = _TP()
    try:
        p.feed(text)
        p.close()
    except Exception:  # noqa: BLE001 malformed html: keep what parsed
        pass
    for k, t in enumerate(p.tables):
        rows = [r for r in t["rows"]]
        if not rows:
            continue
        grid, spanned, th = expand_spans(rows)
        flags = t["flags"]
        nh = 0
        for r in range(len(grid)):
            if flags[r] or (all(th[r]) and r == nh):
                nh = r + 1
            else:
                break
        yield dict(rows=grid, header_rows=max(nh, 1), context=t["context"], kind="html", start_line=t["line"],
                   spans=spanned, caption=t.get("caption", ""))


def strip_html_tables(text: str) -> str:
    return re.sub(r"<table.*?</table>", lambda m: "\n" * m.group(0).count("\n"), text, flags=re.I | re.S)


HTML_H = re.compile(r"<(h[1-6]|summary)[^>]*>(.*?)</\1>", re.I | re.S)
BOLD_LINE = re.compile(r"^\s*(\*\*|__)([^*_]{2,80})(\*\*|__)\s*:?\s*$")


def heading_context(lines, upto):
    """Heading hierarchy (markdown #, <hN>, <summary>, bold-only lines) in force at line index `upto`."""
    stack = []   # (level, text)
    for ln in lines[:upto]:
        lvl, txt = None, None
        m = HEAD_RE.match(ln)
        if m:
            lvl, txt = len(m.group(1)), m.group(2)
        else:
            m2 = HTML_H.search(ln)
            if m2:
                tag = m2.group(1).lower()
                lvl, txt = (int(tag[1]) if tag.startswith("h") else 7), m2.group(2)
            else:
                m3 = BOLD_LINE.match(ln)
                if m3:
                    lvl, txt = 8, m3.group(2)
        if lvl is None:
            continue
        txt = clean_text(txt)
        if not txt:
            continue
        while stack and stack[-1][0] >= lvl:
            stack.pop()
        stack.append((lvl, txt))
    return " > ".join(t for _, t in stack)


def all_tables(text: str, rendered: bool = False):
    out = []
    lines = text.split("\n")
    if re.search(r"<table", text, re.I):
        arx = rendered or "ltx_" in text[:200000]
        for t in html_tables(text):
            t["context"] = t["context"] if arx else heading_context(lines, t["start_line"] - 1)
            if t.get("caption"):
                t["context"] = (t["context"] + " > " + t["caption"][:220]).strip(" >")
            out.append(t)
        if arx:
            return out
    md_src = strip_html_tables(text)
    for t in md_tables(md_src):
        t["rows"] = [[clean_text(c) for c in r] for r in t["rows"]]
        t["context"] = heading_context(lines, t["start_line"] - 1)
        out.append(t)
    return out


# ---------------------------------------------------------------- interpretation
SHOT_RE = re.compile(r"\b\d+\s*-?\s*shots?\b|\bzero-?shot|\bfew-?shot|\b\d+-?shot|pass@\d+|maj@\d+|\bcot\b|"
                     r"chain[- ]of[- ]thought|\bavg@\d+|\bmean@\d+|\bpass\^\d+|\bcons@\d+|\bbest@\d+", re.I)
METRIC_MAP = [
    (r"^(em|exact[ _-]?match)$", "exact_match"),
    (r"^(acc\.?|accuracy|acc)$", "accuracy"),
    (r"^pass@1$", "pass@1"), (r"^pass@(\d+)$", None),
    (r"^f1$", "f1"),
    (r"^(es|edit[ _-]?sim(ilarity)?)$", "edit_similarity"),
    (r"^(rating|elo)$", "elo"),
    (r"^percentile$", "percentile"),
    (r"^(resolved|% ?resolved)$", "resolved_rate"),
    (r"^(win[- ]?rate|wr|lc|lc win ?rate|gpt-4-turbo)$", "win_rate"),
    (r"^(score|scores)$", "score"),
    (r"^(correct|correctness)$", "accuracy"),
    (r"^(lc[- ]?win[- ]?rate|lc-winrate|length[- ]controlled win[- ]?rate)$", "win_rate"),
    (r"^(avg\.? ?score|average score)$", "score"),
    (r"^(strict[- ]prompt|prompt strict|strict prompt)$", "accuracy"),
]
METRIC_PAREN = re.compile(r"\((EM|Acc\.?|Accuracy|Pass@\d+|F1|Rating|Percentile|Resolved|Win[- ]?Rate|LC|Score|"
                          r"Avg@\d+|Mean@\d+|Pass\^\d+|maj@\d+|Pass@\d+ ?\(?\w*\)?|Correct|Strict Prompt|Prompt Strict|"
                          r"Elo|EM, ?\d+-shot|Accuracy, ?\d+-shot)\)", re.I)
SKIP_LABEL = re.compile(r"^(avg\.?|average|averages|mean|overall|overall average|avg score|average score|total|"
                        r"acc\.? ?avg\.?|avg\.? ?acc\.?|average acc(uracy)?|overall score|avg\.? \(\w+\)|"
                        r"#? ?(total|activated|active)? ?param(eter)?s?\b.*|architecture|# ?shots?|context( length| window)?.*|"
                        r"model( name| size)?|size|type|license|release( date)?|date|cost.*|price.*|latency.*|"
                        r"throughput.*|speed.*|tokens?.*|# ?tokens.*|training tokens.*|vocab.*|layers?|"
                        r"hidden.*|heads?|ffn.*|experts?.*|open[- ]?weights?|knowledge cutoff.*|"
                        r"categor(y|ies)|benchmark|metric|task|dataset|domain|capability|benchmarks|sequence length|batch size|"
                        r"learning rate|(training )?steps|warmup.*|weight decay|max(imum)? (generation|output) length.*|"
                        r"temperature|top-?p|parameters? \(b\)|params \(b\)|# ?params.*|activated.*)$", re.I)
NON_PCT_BENCH = re.compile(r"mt[- ]?bench|alignbench|align[- ]bench|mt-bench|perplexity|\bppl\b|bits per|\bbpb\b|"
                           r"\bbpc\b|elo\b|rating|wildbench|\bcer\b|\bwer\b|bleu|\bchrf|rouge|ndcg|mrr|"
                           r"\bfid\b|\bclip\b|tokens|latency|\btime\b|cost|\$|\bvbench|\bmos\b|\bpesq|\bsim\b|"
                           r"length|score \(1-10\)|\(1-10\)|/10\b|out of 10|creative writing v3|eq-bench|"
                           r"\bstars?\b|\bkcal|\bms\b", re.I)
SPEC_ROW = re.compile(r"^(architecture|arch\.?|#? ?(total|activated|active|activate)? ?param(eter)?s?( \(b\))?|"
                      r"#? ?(total|activated|active) ?params?|model size|size|context( length| window)?|"
                      r"open[- ]?(source|weights?)|release date|type|model type|license|reasoning|thinking|sequence length|"
                      r"batch size|learning rate|steps|training tokens|tokens|vocab(ulary)? size|layers|heads)$", re.I)
LOW_PCT_OK = re.compile(r"humanity|\bhle\b|frontiermath|arc-?agi|swe-?lancer|browsecomp|simpleqa|"
                        r"last exam|aime|hmmt|imo|usamo|putnam|codeforces|ioi|olymp|agents?' last|terminal|"
                        r"ruler|niah|needle|tau|τ|swe|bench pro|mle-?bench|paperbench", re.I)
LOWER_CTX = re.compile(r"\bwer\b|\bcer\b|error rate|lower is better|↓|librispeech|fleurs|common ?voice|gigaspeech|"
                       r"chime|switchboard|\bami\b|wenetspeech|aishell|tedlium|voxpopuli|earnings-?2\d|"
                       r"\basr\b|transcri", re.I)
ELO_BENCH = re.compile(r"\belo\b|arena elo|codeforces.*rating|rating", re.I)


def norm_metric(s: str):
    t = s.strip().lower().strip("()")
    for pat, name in METRIC_MAP:
        m = re.match(pat, t)
        if m:
            return name or t
    return None


def is_num(cell):
    return parse_value(cell) is not None


def row_numeric_frac(row, cols):
    vals = [row[c] for c in cols if c < len(row) and row[c].strip()]
    if not vals:
        return 0.0, 0
    n = sum(is_num(v) for v in vals)
    return n / len(vals), n


class Log:
    def __init__(self):
        self.lines = []
        self.unknown_models = {}

    def add(self, *a):
        self.lines.append(" ".join(str(x) for x in a))


def normalize_grid(rows):
    w = max(len(r) for r in rows)
    return [r + [""] * (w - len(r)) for r in rows]


def interpret(table, page_org, log: Log, page_id: str):
    """Return list of dicts(model, benchmark, subset, category, setting, metric_hint, value, had_pct, extra)."""
    rows = normalize_grid(table["rows"])
    if len(rows) < 2 or len(rows[0]) < 2:
        return []
    nh = table["header_rows"]
    ncol = len(rows[0])
    body = rows[nh:]
    # columns that are mostly numeric in the body
    numcols = []
    for c in range(ncol):
        vals = [r[c] for r in body if r[c].strip() and r[c].strip().lower() not in MISSING_L]
        if vals and sum(is_num(v) for v in vals) / len(vals) >= 0.5 and sum(is_num(v) for v in vals) >= 1:
            numcols.append(c)
    if not numcols:
        return []
    first_num = min(numcols)
    label_cols = [c for c in range(first_num)]
    # promote leading body rows with no numbers to header rows
    # drop spec rows ('Architecture | MoE', '# Total Params | 671B') anywhere in the body
    body = [r for r in body if not (label_cols and any(SPEC_ROW.match(r[c].strip(" *:#")) for c in label_cols)
                                    and row_numeric_frac(r, numcols)[1] == 0)]
    rows = rows[:nh] + body
    while body:
        fr, n = row_numeric_frac(body[0], numcols)
        nonempty = [x for x in body[0][first_num:] if x.strip() and x.strip() not in MISSING]
        labels_dup = bool(label_cols) and any(body[0][c].strip() for c in label_cols) and \
            all(body[0][c] == rows[nh - 1][c] for c in label_cols)
        labels_empty = all(not body[0][c].strip() or body[0][c] == rows[nh - 1][c] for c in label_cols)
        few_nums = n == 0 or (n <= 1 and n * 3 <= len(nonempty))
        hdr_labels_empty = bool(label_cols) and all(not rows[nh - 1][c].strip() for c in label_cols)
        hdr_like = labels_empty or (hdr_labels_empty and all(not is_num(body[0][c]) for c in label_cols))
        if hdr_like and few_nums and (labels_dup or n == 0) and len(nonempty) >= max(1, len(numcols) // 2):
            rows_h = rows[:nh] + [body[0]]
            nh += 1
            body = body[1:]
            rows = rows_h + body
        else:
            break
    # a header row that is one repeated label across all columns (colspan category) belongs to the body
    while nh > 1 and len({x for x in rows[nh - 1] if x.strip()}) == 1 and \
            sum(1 for x in rows[nh - 1] if x.strip()) >= max(2, len(rows[nh - 1]) - 1):
        nh -= 1
        body = rows[nh:]
    header = rows[:nh]

    def col_header(c):
        parts = []
        for h in header:
            v = h[c].strip() if c < len(h) else ""
            if v in MISSING:
                continue
            if v and (not parts or v != parts[-1]):
                parts.append(v)
        return parts

    col_heads = {c: col_header(c) for c in range(ncol)}
    if re.search(r"red[- ]?team|jailbreak|attack success|ablation", table.get("context") or "", re.I):
        log.add("SKIP red-team/ablation table", page_id, table["start_line"])
        return []
    if any(re.search(r"contam", " ".join(v), re.I) for v in col_heads.values()):
        log.add("SKIP contamination-analysis table", page_id, table["start_line"])
        return []
    # orientation
    col_model = {}
    for c in numcols:
        parts = col_heads[c]
        mp = [p for p in parts if model_org(p)] or \
            ([parts[-1]] if parts and PAGE_ALIAS.get("self") and SELF_HDR.match(parts[-1].strip()) else [])
        if mp:
            col_model[c] = parts
    row_first = [r[label_cols[0]] if label_cols else "" for r in body]
    row_model_n = sum(1 for x in row_first if x and model_org(x))
    rows_with_nums = sum(1 for r in body if row_numeric_frac(r, numcols)[1] > 0)
    out = []
    if col_model and len(col_model) >= row_model_n * 0.5 and not (row_model_n >= 2 and row_model_n >= 0.6 * rows_with_nums and len(col_model) <= 1):
        out = _models_as_columns(rows, nh, numcols, label_cols, col_heads, page_org, log, page_id, table)
    elif row_model_n >= 1 and label_cols:
        out = _models_as_rows(rows, nh, numcols, label_cols, col_heads, page_org, log, page_id, table)
    else:
        hs = [" ".join(col_heads[c]) for c in numcols]
        for h in hs:
            log.unknown_models[h] = log.unknown_models.get(h, 0) + 1
        log.add("SKIP no model axis", page_id, table["kind"], table["start_line"], "|".join(hs)[:200])
    return out


def _assign_label_roles(label_cols, col_heads, body):
    roles = {}
    for c in label_cols:
        h = " ".join(col_heads[c]).lower()
        if re.search(r"sub-?categor|subset|split|\blang(uage)?\b|sub-?task", h):
            roles[c] = "subset"
        elif re.search(r"benchmark|dataset|\btask|eval|test|suite|name", h):
            roles[c] = "benchmark"
        elif re.search(r"shot|setting|mode|prompt", h):
            roles[c] = "setting"
        elif re.search(r"metric|measure", h):
            roles[c] = "metric"
        elif re.search(r"categor|domain|type|capabilit|area|abilit|group|field|aspect|dimension|discipline", h):
            roles[c] = "category"
    if "benchmark" not in roles.values():
        # a lone label column headed 'Metric'/'Benchmark (Metric)' etc. is the benchmark column
        cand = [c for c in label_cols if roles.get(c) in ("metric", None, "category")]
        if len(label_cols) == 1:
            roles[label_cols[0]] = "benchmark"
        elif cand and all(roles.get(c) != "metric" for c in cand) is False:
            mc = [c for c in cand if roles.get(c) == "metric"]
            vals = [r[mc[0]] for r in body if r[mc[0]].strip()]
            if vals and sum(bool(norm_metric(v)) for v in vals) / len(vals) < 0.3:
                roles[mc[0]] = "benchmark"
    bcands = [c for c, r in roles.items() if r == "benchmark"]
    if len(bcands) > 1:
        strong = [c for c in bcands if re.search(r"benchmark|dataset", " ".join(col_heads[c]), re.I)]
        keep = strong[0] if strong else bcands[-1]
        for c in bcands:
            if c != keep:
                roles[c] = "category"
    rest = [c for c in label_cols if c not in roles]
    for c in list(rest):
        vals = [r[c] for r in body if r[c].strip()]
        if vals and sum(bool(SHOT_RE.search(v)) or bool(norm_metric(v)) for v in vals) / len(vals) >= 0.6:
            roles[c] = "setting"
            rest.remove(c)
    if "benchmark" not in roles.values() and rest:
        if len(rest) == 1:
            roles[rest[0]] = "benchmark"
        else:
            # leftmost repeated/blank column -> category, next -> benchmark, rest -> setting
            roles[rest[0]] = "category"
            roles[rest[1]] = "benchmark"
            for c in rest[2:]:
                roles[c] = "setting"
    else:
        for c in rest:
            roles[c] = "category" if c < min([k for k, v in roles.items() if v == "benchmark"] or [99]) else "setting"
    return roles


SUBSET_WORDS = re.compile(r"^(stem|humanities|social sciences?|others?|hard|easy|medium|avg\.?|average|"
                          r"chinese|english|en|zh|level ?\d|l\d|other subjects|\d+(\.\d+)?\s*[km]|"
                          r"python|java|c\+\+|cpp|c#|cs|ts|js|php|bash|sh|go|rust|typescript|javascript|swift|scala|"
                          r"ruby|kotlin|perl|lua|julia|haskell|r|d|racket|line|function|api|"
                          r"arabic|ar|spanish|es|french|fr|german|de|japanese|ja|korean|ko|russian|ru|portuguese|pt|"
                          r"italian|it|indonesian|id|thai|th|vietnamese|vi|hindi|hi|bengali|bn|swahili|sw|turkish|tr|"
                          r"dutch|nl|polish|pl|hebrew|he|persian|fa|ukrainian|uk|czech|cs|malay|ms|telugu|te|yoruba|"
                          r"multilingual|global|local)$", re.I)
CAPTION_BENCH = re.compile(r"(?i:results?|performance|accuracy|scores?|evaluation|comparison)\s+(?i:on|of)\s+(?i:the\s+)?"
                           r"([A-Z][\w\-.+]*(?: [A-Z0-9][\w\-.+]*){0,2})", re.S)


GENERIC_CAT = re.compile(r"^(general|knowledge|reasoning|math(ematics)?|coding?|code|language|multilingual|"
                         r"long[- ]context|agents?|agentic|alignment|instruction following|safety|science|stem|"
                         r"chinese|english|others?|average|overall|tasks?|benchmarks?|categories|domains?)$", re.I)


def subset_fix(bench, context, category=""):
    """('STEM', '... Table 13: Results on MMLU ...') -> ('MMLU', 'STEM'); else (bench, '') or (None, None) to drop.
    A benchmark-like category label (e.g. 'Multilingual Hellaswag' over 'German (de)') wins over the caption."""
    if not SUBSET_WORDS.match(re.sub(r"\s*\([^()]*\)$", "", bench.strip())):
        return bench, ""
    cat = (category or "").strip()
    if cat and not SUBSET_WORDS.match(cat) and not GENERIC_CAT.match(cat) and len(cat) >= 3 and \
            (sum(ch.isupper() for ch in cat) >= 2 or re.search(r"\d|-", cat)):
        return cat, bench
    m = CAPTION_BENCH.search(context or "")
    if m:
        name = re.split(r"[.,;:]\s", m.group(1) + " ")[0].strip(" .,;:")
        name = re.sub(r"\s+(We|The|All|In|For|Results?|Models?|Our|Bold|Numbers?)$", "", name)
        if len(name) >= 3 and (sum(ch.isupper() for ch in name) >= 2 or re.search(r"\d|-", name)) and \
                name.lower() not in ("base", "instruct", "chat", "different", "various", "several", "benchmarks"):
            return name, bench
    return None, None


TRAIL_SET = re.compile(r"\s((?:(?:\d+-?\s?shots?|cot|pass@\d+|maj@\d+|avg@\d+|zero-?shot|few-?shot|em|acc\.?|f1)"
                       r"[\s,/]*)+)$", re.I)


def _split_bench(label):
    """'MMLU (EM)' -> ('MMLU', metric, [settings]). Settings-like parentheticals move out."""
    metric = None
    settings = []
    lab = label

    def repl(m):
        nonlocal metric
        inner = m.group(1).strip()
        nm = norm_metric(inner)
        if nm:
            metric = nm
            return " "
        if re.match(r"^(w/|w/o|with|without|no|using|\+)\s*\w", inner, re.I) or \
                re.fullmatch(r"(non-?)?thinking|reasoning|tools?|python|search|agentic|agentless|"
                             r"(high|low|medium|max|xhigh) ?(effort)?|pass@\d+ ?/ ?pass@\d+", inner, re.I):
            settings.append(inner)
            return " "
        parts = [p.strip() for p in re.split(r"[,;]", inner)]
        ok = True
        found_m, found_s = None, []
        for p in parts:
            if not p:
                continue
            if norm_metric(p):
                found_m = norm_metric(p)
                continue
            shots = SHOT_RE.findall(p)
            if not shots:
                ok = False
                break
            rest = SHOT_RE.sub(" ", p).strip()
            if rest and not norm_metric(rest):
                found_s.append(p)
            else:
                found_s += [x.strip() for x in re.findall(SHOT_RE.pattern, p, re.I)] if False else [SHOT_RE.search(p).group(0)]
                if rest:
                    found_m = norm_metric(rest)
        if ok and (found_m or found_s):
            if found_m:
                metric = found_m
            settings.extend(found_s)
            return " "
        return m.group(0)

    lab = re.sub(r"\(([^()]*)\)", repl, lab)
    lab = re.sub(r"\s+", " ", lab).strip(" -:")
    m = TRAIL_SET.search(lab)
    if m and m.start() > 0:
        for tok in re.findall(r"\d+-?\s?shots?|cot|pass@\d+|maj@\d+|avg@\d+|zero-?shot|few-?shot|em|acc\.?|f1", m.group(1), re.I):
            nm = norm_metric(tok)
            if nm:
                metric = nm
            else:
                settings.append(tok)
        lab = lab[:m.start()].strip(" -:,")
    return lab, metric, settings


DELTA = re.compile(r"^(Δ|∆|delta|diff\.?|difference|gain|improv\w*|change|\+/-|±)", re.I)


SELF_HDR = re.compile(r"^(ours|this model|original|.*\b20\d\d update|update|latest|new version|current)$", re.I)


def _clean_model(parts):
    parts = [p for p in parts if p]
    if any(DELTA.match(p.strip()) for p in parts):
        return "", ""
    if parts and PAGE_ALIAS.get("self") and SELF_HDR.match(parts[-1].strip()) and \
            not any(model_org(p) for p in parts):
        return f"{PAGE_ALIAS['self']} ({parts[-1].strip()})", " / ".join(parts[:-1])
    if not parts:
        return "", ""
    model_parts = [p for p in parts if model_org(p)]
    if not model_parts:
        return "", ""
    i = parts.index(model_parts[-1])
    base = parts[i]
    # parent model-like and child not model-like (e.g. '7B', 'Thinking') -> join
    tail = [p for p in parts[i + 1:]]
    groups = [p for p in parts[:i] if not model_org(p)]
    if i > 0 and model_org(parts[i - 1]) and parts[i - 1] not in base and len(model_parts) >= 2 and \
            re.fullmatch(r"[\w.\- ]{1,30}", base) and not re.search(r"qwen|gpt|llama|claude|gemini|deepseek", base, re.I):
        base = parts[i - 1] + " " + base
    model = " ".join([base] + tail).strip()
    model = re.sub(r"- (?=\S)", "-", model) if re.search(r"\w- \w", model) else model
    return model, " / ".join(groups)


def _bench_scale(bench_text, vals_hadpct):
    """Decide how to convert a set of numbers that share one benchmark: returns (mode, scale)."""
    vals = [v for v, _ in vals_hadpct]
    if any(p for _, p in vals_hadpct):
        return "pct", "fraction"
    if ELO_BENCH.search(bench_text) or any(v > 100 for v in vals):
        if re.search(r"arena|elo", bench_text, re.I) and not re.search(r"arena[- ]?hard", bench_text, re.I):
            return "raw", "elo"
        return "raw", "other"
    if NON_PCT_BENCH.search(bench_text):
        return "raw", "other"
    if vals and all(v <= 1.0 for v in vals) and any(len(f"{v}".split(".")[-1]) >= 2 for v in vals if v < 1):
        return "frac", "fraction"
    if vals and max(vals) <= 10 and not LOW_PCT_OK.search(bench_text):
        return "raw", "other"
    if any(v < 0 for v in vals):
        return "raw", "other"
    if vals and all(v <= 1.0 for v in vals):
        if any(abs(v * 100 - round(v * 100)) < 1e-9 and 0 < v < 1 and len(str(v)) >= 4 for v in vals) or \
                any(len(f"{v}".split(".")[-1]) >= 2 for v in vals if v < 1):
            return "frac", "fraction"
        return None, None
    return "pct", "fraction"


def _models_as_columns(rows, nh, numcols, label_cols, col_heads, page_org, log, page_id, table):
    body = rows[nh:]
    roles = _assign_label_roles(label_cols, col_heads, body)
    bcol = [c for c, r in roles.items() if r == "benchmark"]
    if not bcol:
        log.add("SKIP no benchmark column", page_id, table["start_line"])
        return []
    bcol = bcol[0]
    models = {}
    for c in numcols:
        m, grp = _clean_model(col_heads[c])
        if not m:
            h = " ".join(col_heads[c])
            log.unknown_models[h] = log.unknown_models.get(h, 0) + 1
            continue
        models[c] = (m, grp)
    out = []
    carry = {"category": "", "benchmark": ""}
    for r in body:
        nfrac, n = row_numeric_frac(r, numcols)
        labels_nonempty = [r[c] for c in label_cols if r[c].strip()]
        if n == 0:
            # category separator row
            if labels_nonempty and len(set(x for x in r if x.strip())) == 1:
                carry["category"] = labels_nonempty[0]
            continue
        cat = " / ".join(r[c] for c, ro in roles.items() if ro == "category" and r[c].strip())
        if cat:
            carry["category"] = cat
        bench_raw = r[bcol].strip()
        if not bench_raw:
            bench_raw = carry["benchmark"]
        else:
            carry["benchmark"] = bench_raw
        if not bench_raw or SKIP_LABEL.match(bench_raw.strip(" *:")):
            continue
        settings = [r[c] for c, ro in sorted(roles.items()) if ro == "setting" and r[c].strip()
                    and r[c].strip().lower() not in MISSING_L]
        metric_cells = [r[c] for c, ro in roles.items() if ro == "metric" and r[c].strip()]
        bench, metric, s2 = _split_bench(bench_raw)
        bench, subset = subset_fix(bench, (table.get("context") or "") + " " + carry["category"], carry["category"])
        if not bench:
            continue
        sub_cells = [r[c] for c, ro in sorted(roles.items()) if ro == "subset" and r[c].strip()]
        if sub_cells:
            subset = " / ".join([x for x in [subset] + sub_cells if x])
        if metric_cells:
            mc = metric_cells[0]
            nm = norm_metric(mc)
            if nm:
                metric = nm
            else:
                inner = re.findall(r"\(([^()]*)\)", mc)
                nm2 = norm_metric(inner[-1]) if inner else None
                head = SHOT_RE.search(mc)
                if nm2:
                    metric = nm2
                elif re.match(r"^(pass@\d+|avg@\d+|mean@\d+|pass\^\d+|maj@\d+)", mc.strip(), re.I):
                    metric = mc.strip().split()[0].lower()
                settings = settings + [mc]
        settings = s2 + settings
        cells = {c: parse_value(r[c]) for c in models if c < len(r)}
        cells = {c: v for c, v in cells.items() if v is not None}
        if not cells:
            continue
        btxt = f"{carry['category']} {bench_raw} {' '.join(metric_cells)}"
        if LOWER_CTX.search(btxt + " " + (table.get("context") or "")[-300:]):
            mode, scale = "raw", "other"
        else:
            mode, scale = _bench_scale(btxt, [(v[0], v[1]) for v in cells.values()])
        if mode is None:
            log.add("SKIP ambiguous scale", page_id, bench_raw, [v[0] for v in cells.values()])
            continue
        for c, (v, pct, extra) in cells.items():
            m, grp = models[c]
            val = round(v / 100, 6) if mode == "pct" else v
            if scale == "fraction" and not (0 <= val <= 1):
                log.add("SKIP out of range", page_id, m, bench_raw, v)
                continue
            out.append(dict(model=m, group=grp, benchmark=bench, bench_raw=bench_raw, category=carry["category"],
                            subset=subset,
                            setting="; ".join(settings), metric=metric, value=val, scale=scale,
                            extra=extra, raw_cell=r[c]))
    return out


def _models_as_rows(rows, nh, numcols, label_cols, col_heads, page_org, log, page_id, table):
    body = rows[nh:]
    mcol = None
    for c in label_cols:
        if sum(1 for r in body if r[c] and model_org(r[c])) >= 1:
            mcol = c
            break
    if mcol is None:
        return []
    out = []
    benches = {}
    for c in numcols:
        parts = col_heads[c]
        if not parts:
            continue
        bench_raw = parts[-1]
        cat = " / ".join(parts[:-1])
        if len(parts) >= 2:
            parent, child = parts[-2], parts[-1]
            if norm_metric(child) or SHOT_RE.fullmatch(child.strip()) or \
                    re.search(r"score|\bacc|win ?rate|rouge|bleu|\bf1\b|\bem\b|pass@|↑|↓|\(%\)", child, re.I):
                bench_raw = f"{parent} ({child})"
                cat = " / ".join(parts[:-2])
            elif (len(child) <= 5 or child.lower() in ("full", "hard", "easy", "complete", "instruct", "plus")) \
                    and child.lower() not in parent.lower() and not SUBSET_WORDS.match(child):
                bench_raw = f"{parent} {child}"
                cat = " / ".join(parts[:-2])
        if SKIP_LABEL.match(bench_raw.strip(" *:")):
            continue
        benches[c] = (bench_raw, cat)
    # per-column scale
    scales = {}
    for c, (b, cat) in benches.items():
        vals = [parse_value(r[c]) for r in body if c < len(r)]
        vals = [(v[0], v[1]) for v in vals if v]
        if not vals:
            continue
        if LOWER_CTX.search(f"{cat} {b} " + (table.get("context") or "")[-300:]):
            scales[c] = ("raw", "other")
        else:
            scales[c] = _bench_scale(f"{cat} {b}", vals)
    group = ""
    for r in body:
        mraw = r[mcol].strip()
        if not mraw:
            continue
        if row_numeric_frac(r, numcols)[1] == 0:
            group = mraw
            continue
        if not model_org(mraw):
            log.unknown_models[mraw] = log.unknown_models.get(mraw, 0) + 1
            continue
        size_cols = [c for c in label_cols if c != mcol and
                     (re.search(r"size|param|#|scale", " ".join(col_heads[c]), re.I) or
                      re.fullmatch(r"\d+(\.\d+)?\s*[BMK](-A\d+(\.\d+)?B)?", r[c].strip(), re.I))]
        extra_labels = [r[c] for c in label_cols if c != mcol and c not in size_cols and r[c].strip()]
        sizes = [r[c].strip() for c in size_cols if r[c].strip() and r[c].strip() not in mraw]
        if sizes:
            mraw = mraw + " " + " ".join(sizes)
        for c, (b, cat) in benches.items():
            pv = parse_value(r[c]) if c < len(r) else None
            if pv is None or c not in scales:
                continue
            mode, scale = scales[c]
            if mode is None:
                log.add("SKIP ambiguous scale (rows)", page_id, b)
                continue
            bench, metric, s2 = _split_bench(b)
            bench, subset = subset_fix(bench, (table.get("context") or "") + " " + cat, cat)
            if not bench:
                continue
            val = round(pv[0] / 100, 6) if mode == "pct" else pv[0]
            if scale == "fraction" and not (0 <= val <= 1):
                continue
            out.append(dict(model=mraw, group=group, benchmark=bench, bench_raw=b, category=cat, subset=subset,
                            setting="; ".join(s2), metric=metric, value=val, scale=scale, extra=pv[2],
                            raw_cell=r[c], row_labels=" / ".join(extra_labels)))
    return out
