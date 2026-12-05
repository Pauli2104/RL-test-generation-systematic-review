"""Step 7: backward and forward citation searching (snowballing; Wohlin 2014) for the included studies.

Uses the Semantic Scholar Graph API (references = backward, citations = forward). New candidates (not already
in records_dedup.csv by DOI/arXiv ID/normalised title) are passed through the same stage-1 concept screen as
the database records (02_prescreen.py rules). Output: snowball_candidates.csv; the forwarded candidates still
require independent title/abstract and full-text screening by two reviewers.
"""
import csv, json, re, time, urllib.parse, urllib.request
from pathlib import Path

HERE = Path(__file__).parent
API = "https://api.semanticscholar.org/graph/v1/paper/"
FIELDS = "title,abstract,year,externalIds,venue,publicationTypes"
src = open(HERE / "02_prescreen.py", encoding="utf8").read()
C1 = re.search(r'^C1 = (r".*")$', src, re.M).group(1); C1 = eval(C1)
C2 = eval(re.search(r"^C2 = \((.*?)\)\n", src, re.M | re.S).group(1).replace("\n", " "))
C3 = eval(re.search(r"^C3 = \((.*?)\)\n", src, re.M | re.S).group(1).replace("\n", " "))
norm = lambda t: re.sub(r"[^a-z0-9]+", " ", (t or "").lower()).strip()


def get(url, tries=6):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "systematic-review-snowballing/1.0"})
            return json.loads(urllib.request.urlopen(req, timeout=60).read().decode("utf8"))
        except Exception as e:
            wait = 10 * (i + 1); print("   retry", i + 1, str(e)[:60], f"(wait {wait}s)"); time.sleep(wait)
    return None


known_doi, known_title, known_arx = set(), set(), set()
for r in csv.DictReader(open(HERE / "records_dedup.csv", encoding="utf8")):
    if r["doi"]: known_doi.add(r["doi"].lower())
    if r.get("arxiv_id"): known_arx.add(r["arxiv_id"])
    known_title.add(norm(r["title"]))

seeds = list(csv.DictReader(open(HERE / "included_studies.csv", encoding="utf8")))
cands, seen = {}, set()
for s in seeds:
    pid = f"DOI:{s['doi']}" if s["doi"] and not s["doi"].startswith("10.48550") else (f"ARXIV:{s['arxiv_id']}" if s["arxiv_id"] else None)
    if not pid:
        continue
    for direction, key in (("references", "citedPaper"), ("citations", "citingPaper")):
        d = get(API + urllib.parse.quote(pid) + f"/{direction}?fields={FIELDS}&limit=1000")
        time.sleep(3.5)
        n = 0
        for item in (d or {}).get("data", []) or []:
            p = item.get(key) or {}
            t = p.get("title");
            if not t: continue
            ext = p.get("externalIds") or {}
            doi, arx = (ext.get("DOI") or "").lower(), ext.get("ArXiv") or ""
            k = doi or arx or norm(t)
            n += 1
            if k in seen:
                if k in cands:
                    cands[k]["via"].add(("backward" if direction == "references" else "forward") + ":" + s["title"][:40])
                continue
            seen.add(k)
            if doi in known_doi or arx in known_arx or norm(t) in known_title:
                continue
            text = f"{t} {p.get('abstract') or ''}"
            c1, c2, c3 = [re.search(pat, text, re.I) is not None for pat in (C1, C2, C3)]
            cands[k] = {"title": t, "year": p.get("year"), "doi": doi, "arxiv": arx, "venue": p.get("venue") or "",
                        "has_abstract": int(bool(p.get("abstract"))), "c1": int(c1), "c2": int(c2), "c3": int(c3),
                        "stage1": "forward" if (c1 and c2 and c3) else "exclude",
                        "via": {("backward" if direction == "references" else "forward") + ":" + s["title"][:40]}}
        print(f"{s['title'][:45]:45s} {direction:10s} {n}")

rows = [{**v, "via": "; ".join(sorted(v["via"]))} for v in cands.values()]
with open(HERE / "snowball_candidates.csv", "w", newline="", encoding="utf8") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
summary = {"seeds": len(seeds), "new_unique_candidates": len(rows), "forwarded_by_concept_screen": sum(r["stage1"] == "forward" for r in rows),
           "date": time.strftime("%Y-%m-%d")}
json.dump(summary, open(HERE / "snowball_summary.json", "w"), indent=1); print(summary)
