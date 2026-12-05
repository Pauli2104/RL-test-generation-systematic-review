"""Step 1: merge the database exports in ../Databases into one deduplicated record set.

Output: records_all.csv (every exported record, with its source) and
        records_dedup.csv (one row per unique work; DOI first, then normalised title).
"""
import csv, re, html
from pathlib import Path

HERE = Path(__file__).parent
DB = HERE.parent / "Databases"


def norm_title(t):
    t = html.unescape(re.sub(r"<[^>]+>", "", t or "")).lower()
    return re.sub(r"[^a-z0-9]+", " ", t).strip()


def norm_doi(d):
    d = (d or "").strip().lower()
    return re.sub(r"^https?://(dx\.)?doi\.org/", "", d)


def bib_entries(path):
    txt = path.read_text(encoding="utf8")
    out = []
    for m in re.finditer(r"@(\w+)\{([^,]+),(.*?)\n\}", txt, re.S):
        body = m.group(3)
        f = {}
        for k, v in re.findall(r"(\w+)\s*=\s*\{(.*?)\},?\s*\n", body + "\n", re.S):
            f[k.lower()] = re.sub(r"\s+", " ", v.replace("{", "").replace("}", "")).strip()
        out.append(f)
    return out


rows = []


def add(source, title, year, doi, abstract, venue, authors, doctype, extra_id=""):
    rows.append({"source": source, "title": html.unescape(re.sub(r"<[^>]+>", "", title or "")).strip(),
                 "year": str(year or "")[:4], "doi": norm_doi(doi), "abstract": (abstract or "").strip(),
                 "venue": (venue or "").strip(), "authors": (authors or "").strip(),
                 "doctype": (doctype or "").strip(), "id": extra_id})


# IEEE Xplore
for r in csv.DictReader(open(next(DB.glob("IEEEexport*.csv")), encoding="utf-8-sig")):
    add("IEEE", r["Document Title"], r["Publication Year"], r["DOI"], r["Abstract"], r["Publication Title"],
        r["Authors"], r.get("Publisher", ""))
# Scopus
for r in csv.DictReader(open(next(DB.glob("SCOPUSexport*.csv")), encoding="utf-8-sig")):
    add("Scopus", r["Title"], r["Year"], r["DOI"], r["Abstract"], r["Source title"], r["Authors"], r["Document Type"])
# Springer (no abstracts in export)
for r in csv.DictReader(open(DB / "SpringerSearchResults.csv", encoding="utf-8-sig")):
    add("Springer", r["Item Title"], r["Publication Year"], r["Item DOI"], "", r["Publication Title"], r["Authors"],
        r["Content Type"])
# Taylor & Francis (no abstracts)
for r in csv.DictReader(open(next(DB.glob("Taylor and Francis*.csv")), encoding="utf-8-sig")):
    add("Taylor & Francis", r["Article title"], r["Volume year"] if r["Volume year"].isdigit() else r["Published online date"][-4:],
        r["DOI"], "", r["Journal title"], r["Authors"], "Article")
# Wiley (RIS)
cur = {}
for line in (DB / "Wileypericles_exported_citations.txt").read_text(encoding="utf8").splitlines():
    if line.startswith("TY  -"):
        cur = {"AU": []}
    elif line.startswith("ER  -"):
        add("Wiley", cur.get("TI"), cur.get("PY"), cur.get("DO"), cur.get("AB"), cur.get("JO"), "; ".join(cur["AU"]), "Article")
    elif len(line) > 6 and line[2:6] == "  - ":
        k, v = line[:2], line[6:]
        if k == "AU":
            cur["AU"].append(v)
        else:
            cur[k] = v
# ACM (BibTeX)
for f in bib_entries(DB / "acm.bib"):
    add("ACM", f.get("title"), f.get("year"), f.get("doi") or f.get("url", "").replace("https://doi.org/", ""), f.get("abstract"),
        f.get("journal") or f.get("booktitle"), f.get("author"), "")
# arXiv (BibTeX made by arxiv_to_bib_ris.py)
for f in bib_entries(DB / "arxiv_combined_api_plus_form.bib"):
    add("arXiv", f.get("title"), f.get("year"), f.get("doi"), f.get("abstract"), "arXiv", f.get("author"), "Preprint",
        f.get("eprint", ""))

fields = list(rows[0])
with open(HERE / "records_all.csv", "w", newline="", encoding="utf8") as fh:
    w = csv.DictWriter(fh, fieldnames=fields); w.writeheader(); w.writerows(rows)

# Deduplicate: same DOI, or same normalised title. Prefer a peer-reviewed record over arXiv,
# and a record with an abstract over one without; keep the list of sources.
pref = {"IEEE": 0, "ACM": 1, "Scopus": 2, "Springer": 3, "Wiley": 4, "Taylor & Francis": 5, "arXiv": 6}
groups, key_of = {}, {}
for r in rows:
    keys = [k for k in (("doi:" + r["doi"]) if r["doi"] else None, "t:" + norm_title(r["title"])) if k]
    g = next((key_of[k] for k in keys if k in key_of), None)
    if g is None:
        g = len(groups); groups[g] = []
    groups[g].append(r)
    for k in keys:
        key_of[k] = g
dedup = []
for g, rs in groups.items():
    best = sorted(rs, key=lambda r: (pref[r["source"]], r["abstract"] == ""))[0].copy()
    if not best["abstract"]:
        best["abstract"] = next((r["abstract"] for r in rs if r["abstract"]), "")
    best["sources"] = "; ".join(sorted({r["source"] for r in rs}, key=pref.get))
    best["arxiv_id"] = next((r["id"] for r in rs if r["source"] == "arXiv"), "")
    dedup.append(best)
with open(HERE / "records_dedup.csv", "w", newline="", encoding="utf8") as fh:
    w = csv.DictWriter(fh, fieldnames=fields + ["sources", "arxiv_id"]); w.writeheader(); w.writerows(dedup)

from collections import Counter
print("exported:", Counter(r["source"] for r in rows), "total", len(rows))
print("after dedup:", len(dedup), "duplicates removed:", len(rows) - len(dedup))
