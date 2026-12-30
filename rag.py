"""Sectioning + BM25 over a small JSON index (no vector DB)."""
import hashlib, json, math, re
from collections import Counter
from pathlib import Path
from pdf_extract import extract_pages

INDEX_PATH = Path(__file__).parent / "data" / "guide.json"
STOP = set("ازاي ازاى كيف عايز عاوز انا هو هي في من على علي الى عن مع او و ده دي اللي لو ايه فين اعمل ممكن كده ان ما لا".split())

def build_index(source):
    sections, parent, cur = [], "", None
    for number, lines in enumerate(extract_pages(source), 1):
        if number <= 2:  # cover and table of contents
            continue
        for size, text in lines:
            if size < 8.5:  # footer
                continue
            if size >= 13:
                if size >= 20:
                    parent = text
                cur = {"parent": parent, "title": text, "pages": [number], "text": ""}
                sections.append(cur)
            elif cur:
                if number not in cur["pages"]:
                    cur["pages"].append(number)
                    cur["text"] += f"[ص {number}]\n"
                cur["text"] += text + "\n"
    sections = [s for s in sections if s["text"].strip()]
    total = sum(len(s["text"]) for s in sections)
    if len(sections) < 5 or total < 2000:
        raise ValueError("لم أستطع استخراج نص كافٍ من الملف (قد يكون صورًا ممسوحة أو بتنسيق عناوين مختلف).")
    version = hashlib.sha1(json.dumps(sections, ensure_ascii=False).encode()).hexdigest()[:10]
    return {"version": version, "sections": sections}

def save_index(index):
    INDEX_PATH.parent.mkdir(exist_ok=True)
    tmp = INDEX_PATH.with_suffix(".tmp")
    tmp.write_text(json.dumps(index, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(INDEX_PATH)

def tokens(text):
    text = re.sub(r"[\u064B-\u0652\u0640]", "", text.lower())
    text = text.translate(str.maketrans("أإآىة", "ااايه"))
    out = []
    for w in re.findall(r"\w+", text):
        if w in STOP:
            continue
        w = re.sub(r"^(وال|بال|لل|ال)(?=\w{3})", "", w)
        out.append(w)
        out += [w[i:i + 3] for i in range(len(w) - 2)]  # helps اضيف/اضافه
    return out

class BM25:
    def __init__(self, sections):
        self.sections = sections
        self.docs = [Counter(tokens(f'{(s["title"] + " ") * 4}{s["parent"]} {s["text"]}')) for s in sections]
        self.avg = sum(sum(d.values()) for d in self.docs) / len(self.docs)
        df = Counter(t for d in self.docs for t in d)
        self.idf = {t: math.log(1 + (len(self.docs) - n + .5) / (n + .5)) for t, n in df.items()}

    def search(self, query, budget=6500):
        q = set(tokens(query))
        scores = []
        for d in self.docs:
            norm = 1.5 * (.25 + .75 * sum(d.values()) / self.avg)
            scores.append(sum(self.idf.get(t, 0) * d[t] * 2.5 / (d[t] + norm) for t in q if t in d))
        ranked = sorted((i for i in range(len(scores)) if scores[i] > 0), key=lambda i: -scores[i])
        picked, used = [], 0
        def add(i):
            nonlocal used
            size = len(self.sections[i]["text"])
            if i not in picked and (not picked or used + size <= budget):
                picked.append(i)
                used += size
        for rank, i in enumerate(ranked[:6]):
            add(i)
            if rank == 0:  # pull the rest of the same procedure
                for j, s in enumerate(self.sections):
                    if s["parent"] == self.sections[i]["parent"] and abs(j - i) <= 3:
                        add(j)
        return [self.sections[i] for i in sorted(picked)]
