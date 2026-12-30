"""Arabic-aware PDF extraction: rebuilds logical reading order from glyph positions."""
import re, unicodedata
import pdfplumber

LTR = re.compile(r"[A-Za-z0-9\u0660-\u0669%](?:[A-Za-z0-9\u0660-\u0669%.,:/\-_×+ ]*[A-Za-z0-9\u0660-\u0669%])?")
MIRROR = str.maketrans("()[]«»", ")(][»«")

MARKS = re.compile(r"[\u064B-\u0652\u0640 ]+")

def _line(chars):
    chars = [c for c in chars if MARKS.sub("", unicodedata.normalize("NFKC", c["text"])) or c["text"] == " "]
    chars.sort(key=lambda c: -c["x0"])
    out, prev = [], None
    for c in chars:
        if prev and prev["x0"] - c["x1"] > c["size"] * 0.18:
            out.append(" ")
        t = unicodedata.normalize("NFKC", c["text"])
        out.append(t)
        prev = c
    s = "".join(out).translate(MIRROR)
    s = LTR.sub(lambda m: m.group()[::-1], s)
    return re.sub(r"\s+", " ", s).strip()

def extract_pages(source):
    """Return [[(font_size, text), ...] per page]."""
    pages = []
    with pdfplumber.open(source) as pdf:
        for page in pdf.pages:
            rows = []
            for c in sorted(page.chars, key=lambda c: c["bottom"]):
                if rows and abs(c["bottom"] - rows[-1][0]) <= c["size"] * 0.35:
                    rows[-1][1].append(c)
                else:
                    rows.append((c["bottom"], [c]))
            lines = [(max(c["size"] for c in cs), _line(cs)) for _, cs in rows]
            pages.append([(round(s, 1), t) for s, t in lines if t])
    return pages
