"""Écrit quizzes/moduleNN.json à partir de questions.py et contrôle les règles de rédaction."""
import json, pathlib, sys
from collections import Counter
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from questions import MODULES
DEST = pathlib.Path(__file__).parent.parent / "quizzes"
ok = True
for code, titre, lettres, qs in MODULES:
    assert len(qs) == 10 and len(lettres) == 10, code
    assert all(a != b for a, b in zip(lettres, lettres[1:])), f"{code} : deux bonnes réponses de suite sur la même lettre"
    assert set(Counter(lettres).values()) <= {2, 3} and set(lettres) == set("ABCD"), code
    out = []
    for i, ((enonce, bonne, mauvaises, expl), l) in enumerate(zip(qs, lettres)):
        assert len(mauvaises) == 3 and len({bonne, *mauvaises}) == 4, (code, i)
        opts = list(mauvaises); opts.insert("ABCD".index(l), bonne)
        lb, lm = len(bonne), [len(m) for m in mauvaises]
        if lb > 1.25 * max(lm) or lb < 0.8 * min(lm):
            ok = False; print(f"LONGUEUR {code} q{i+1} : bonne {lb}, autres {lm}")
        out.append({"id": ("T" if i < 5 else "S") + str(i % 5 + 1), "type": "théorie" if i < 5 else "mise en situation",
                    "enonce": enonce, "options": dict(zip("ABCD", opts)), "correcte": l, "explication": expl})
    plus_longue = sum(len(q["options"][q["correcte"]]) > max(len(v) for k, v in q["options"].items() if k != q["correcte"]) for q in out)
    plus_courte = sum(len(q["options"][q["correcte"]]) < min(len(v) for k, v in q["options"].items() if k != q["correcte"]) for q in out)
    print(code, lettres, dict(sorted(Counter(lettres).items())), f"bonne réponse la plus longue : {plus_longue}/10, la plus courte : {plus_courte}/10")
    if plus_longue > 3 or plus_courte > 3: ok = False; print("  -> trop révélateur")
    (DEST / f"{code}.json").write_text(json.dumps({"code": code, "titre": titre,
        "description": "5 questions de théorie, puis 5 mises en situation. Une seule tentative.", "questions": out}, ensure_ascii=False, indent=1), encoding="utf-8")
tot = Counter("".join(m[2] for m in MODULES)); print("Total", dict(sorted(tot.items())), "| contrôle des longueurs :", "OK" if ok else "À CORRIGER")
