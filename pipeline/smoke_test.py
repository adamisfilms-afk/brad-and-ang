"""Nearest-neighbour quality gate. Usage: python smoke_test.py  |  python smoke_test.py --probe "Serena Williams" """
import argparse, json, os, sys
import numpy as np
from config import ARTIFACT_DIR as DATA_DIR

people = json.load(open(os.path.join(DATA_DIR, "people.json")))
V = np.load(os.path.join(DATA_DIR, "embeddings.npy"))
idx = {p["name"].lower(): i for i, p in reversed(list(enumerate(people)))}


def find(name):
    i = idx.get(name.lower())
    if i is None:
        print(f"  ! {name} not in pool")
    return i


def rank_of(target, other):
    sims = V @ V[target]
    return int((sims > sims[other]).sum())  # 1 = nearest non-self


def show(name, k=10):
    i = find(name)
    if i is None:
        return None, []
    sims = V @ V[i]
    sims[i] = -9
    nn = list(np.argsort(-sims)[:k])
    print(f"\n== {people[i]['display_name']} ({people[i]['occupation']})")
    for r, j in enumerate(nn, 1):
        print(f"  {r:>2}. {sims[j]:.3f}  {people[j]['display_name']}  [{people[j]['occupation']}]")
    return i, nn


def share(nn, occs):
    return sum(1 for j in nn if (people[j]["occupation"] or "").upper() in occs) / len(nn)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--probe")
    a = ap.parse_args()
    if a.probe:
        show(a.probe, 20); return

    ok = True
    def check(label, cond):
        nonlocal ok
        print(f"  {'PASS' if cond else 'FAIL'}: {label}")
        ok &= bool(cond)

    _, nn = show("Brad Pitt")
    check("Brad Pitt neighbours mostly actors", nn and share(nn, {"ACTOR", "FILM DIRECTOR", "PRODUCER", "MODEL"}) >= 0.6)

    h, _ = show("Thierry Henry")
    if h is not None:
        ars = [x for x in (find("Robin van Persie"), find("Dennis Bergkamp"), find("Patrick Vieira"), find("Robert Pires")) if x is not None]
        non = [x for x in (find("Franck Ribéry"), find("Djibril Cissé"), find("Karim Benzema")) if x is not None]
        best_ars = min(rank_of(h, x) for x in ars)
        best_non = min(rank_of(h, x) for x in non)
        print(f"  best Arsenal rank {best_ars} vs best non-Arsenal French forward rank {best_non}")
        check("Henry: Arsenal team-mate closer than non-Arsenal French forward", best_ars < best_non)

    for name, occs in [("Freddie Mercury", {"SINGER", "MUSICIAN", "COMPOSER"}),
                       ("Barack Obama", {"POLITICIAN", "LAWYER", "JUDGE", "DIPLOMAT"}),
                       ("Stephen Hawking", {"PHYSICIST", "CHEMIST", "MATHEMATICIAN", "ASTRONOMER", "BIOLOGIST", "COMPUTER SCIENTIST", "INVENTOR", "ENGINEER"})]:
        _, nn = show(name)
        check(f"{name} neighbours same domain", nn and share(nn, occs) >= 0.5)

    _, nn = show("Lionel Messi")
    check("Lionel Messi neighbours are footballers", nn and share(nn, {"SOCCER PLAYER", "COACH"}) >= 0.7)

    print("\nALL PASSED" if ok else "\nSOME CHECKS FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
