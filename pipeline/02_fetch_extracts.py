"""Step 2 — Fetch the plain-text Wikipedia lead for every person (cached, resumable) -> data/texts.jsonl"""
import json, os, re, sys, time
import requests
from tqdm import tqdm
from config import *

CACHE = os.path.join(CACHE_DIR, "extracts.jsonl")
S = requests.Session()
S.headers["User-Agent"] = WIKI_USER_AGENT

def load_cache():
    out = {}
    if os.path.exists(CACHE):
        for line in open(CACHE):
            d = json.loads(line)
            out[d["title"]] = d["text"]
    return out

def fetch(titles):
    params = dict(action="query", prop="extracts", exintro=1, explaintext=1, exlimit="max",
                  redirects=1, format="json", formatversion=2, titles="|".join(titles))
    for attempt in range(10):
        try:
            r = S.get("https://en.wikipedia.org/w/api.php", params=params, timeout=30)
            if r.status_code in (429, 503):
                time.sleep(float(r.headers.get("Retry-After", 2 ** (attempt + 1)))); continue
            r.raise_for_status()
            q = r.json().get("query", {})
            break
        except requests.RequestException:
            time.sleep(2 ** attempt)
    else:
        return {}
    # map requested title -> final title through normalisation + redirects
    alias = {}
    for k in ("normalized", "redirects"):
        for m in q.get(k, []):
            alias[m["from"]] = m["to"]
    by_final = {p["title"]: p.get("extract", "") for p in q.get("pages", [])}
    out = {}
    for t in titles:
        f = t
        for _ in range(3):
            f = alias.get(f, f)
        out[t] = by_final.get(f, "")
    return out

PAREN = re.compile(r"\s*\([^()]*(?:\([^()]*\)[^()]*)*\)", re.S)

def clean(text):
    text = re.sub(r"\s+", " ", text or "").strip()
    # drop the first parenthetical if it's pronunciation / birth-date clutter near the name
    m = PAREN.search(text)
    if m and m.start() < 120 and re.search(r"pronunciation|born|;|/|\d{4}|IPA|listen", m.group(), re.I):
        text = (text[:m.start()] + text[m.end():]).strip()
    return text

def blurb(p):
    bits = [p["name"], "—"]
    if p["occupation"]: bits.append(p["occupation"].lower() + ";")
    if p["country"]: bits.append(f"from {p['country']};")
    if p["birth"] is not None:
        bits.append(f"born {p['birth']}" + (f", died {p['death']}" if p["death"] is not None else "") + ".")
    return " ".join(bits)

def main():
    people = json.load(open(os.path.join(DATA_DIR, "pool.json")))
    os.makedirs(CACHE_DIR, exist_ok=True)
    cache = load_cache()
    todo = [p["wiki_title"] for p in people if p["wiki_title"] not in cache]
    if "--offline" in sys.argv:  # assemble texts from whatever is cached
        todo = []
    print(f"{len(people):,} people, {len(todo):,} to fetch")
    from concurrent.futures import ThreadPoolExecutor
    batches = [todo[i:i + WIKI_BATCH_SIZE] for i in range(0, len(todo), WIKI_BATCH_SIZE)]
    with open(CACHE, "a") as fh, ThreadPoolExecutor(WIKI_WORKERS) as ex:
        for res in tqdm(ex.map(fetch, batches), total=len(batches)):
            for t, txt in res.items():
                cache[t] = txt
                fh.write(json.dumps({"title": t, "text": txt}, ensure_ascii=False) + "\n")
            fh.flush()
    n_wiki = 0
    with open(os.path.join(DATA_DIR, "texts.jsonl"), "w") as fh:
        for p in people:
            txt = clean(cache.get(p["wiki_title"], ""))
            src = "wiki"
            if len(txt.split()) < MIN_WORDS:
                txt, src = blurb(p), "blurb"
            else:
                n_wiki += 1
            fh.write(json.dumps({"id": p["id"], "text": txt, "source": src}, ensure_ascii=False) + "\n")
    print(f"wiki text: {n_wiki:,}  blurb fallback: {len(people) - n_wiki:,}")

if __name__ == "__main__":
    main()
