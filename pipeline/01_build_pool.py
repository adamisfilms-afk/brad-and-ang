"""Step 1 — Download Pantheon 2.0, keep the top POOL_SIZE individuals by HPI -> data/pool.json"""
import bz2, json, os, urllib.request
import pandas as pd
from config import *

def download():
    if os.path.exists(PANTHEON_CSV):
        return
    os.makedirs(os.path.dirname(PANTHEON_CSV), exist_ok=True)
    print("Downloading Pantheon dataset …")
    req = urllib.request.Request(PANTHEON_URL, headers={"User-Agent": WIKI_USER_AGENT})
    raw = urllib.request.urlopen(req).read()
    with open(PANTHEON_CSV, "wb") as f:
        f.write(bz2.decompress(raw))

def clean(v):
    return None if pd.isna(v) else v

def main():
    download()
    df = pd.read_csv(PANTHEON_CSV, low_memory=False)
    # note: Pantheon's is_group flag is unreliable (Messi/Ronaldo are TRUE), so it is not used
    df = df[df.slug.notna() & df.name.notna() & (df.birthyear >= MIN_BIRTH_YEAR)]
    df = df.sort_values("hpi", ascending=False).drop_duplicates("wd_id")
    top = df.head(POOL_SIZE)
    forced = df[df.name.isin(FORCE_INCLUDE) & ~df.wd_id.isin(top.wd_id)]
    pool = pd.concat([top, forced])

    counts = pool.name.value_counts()
    people = []
    for _, r in pool.iterrows():
        occ = str(r.occupation).title() if clean(r.occupation) else None
        display = r["name"]
        if counts[r["name"]] > 1:
            display = f"{r['name']} ({occ.lower() if occ else r.birthyear})"
        people.append({
            "id": r.wd_id, "name": r["name"], "display_name": display,
            "wiki_title": r.slug.replace("_", " "), "occupation": occ,
            "birth": int(r.birthyear) if clean(r.birthyear) is not None else None,
            "death": int(r.deathyear) if clean(r.deathyear) is not None else None,
            "country": clean(r.bplace_country), "gender": clean(r.gender),
            "hpi": round(float(r.hpi), 3),
            "views": int(r.non_en_page_views) if clean(r.non_en_page_views) is not None else 0,
        })
    # still-duplicated display names (same name + same occupation): append birth year
    seen = {}
    for p in people:
        seen.setdefault(p["display_name"], []).append(p)
    for group in seen.values():
        if len(group) > 1:
            for p in group:
                p["display_name"] = f"{p['name']} ({p['occupation'] or '?'}, b. {p['birth']})".replace("(None", "(")
    with open(os.path.join(DATA_DIR, "pool.json"), "w") as f:
        json.dump(people, f, ensure_ascii=False)
    print(f"Pool: {len(people):,} people")

if __name__ == "__main__":
    main()
