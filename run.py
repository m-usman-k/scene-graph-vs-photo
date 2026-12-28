"""Does a scene graph help a model that can already see the photo?

    python run.py 1          round 1, 40 photos
    python run.py 2          round 2, 120 new photos
    python run.py report     scores of both rounds together

Every question is answered from the photo, from the list of labels, and from both. A second model
grades each answer against the human one without knowing which of the three it is looking at.
"""
import json
import random
import re
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from math import comb
from pathlib import Path

from ask import ask

MODEL, JUDGE = "claude-haiku-5-5", "claude-opus-5-6"
HERE = Path(__file__).parent
RESULTS = HERE / "results"
SOURCES = {"photo": "the photo", "graph": "the scene graph", "both": "the photo and its scene graph"}


def photo_file(photo):
    file = HERE / "photos" / f"{photo['id']}.jpg"
    if not file.exists():
        file.parent.mkdir(exist_ok=True)
        urllib.request.urlretrieve(photo["url"], file)
    return file


def graph_text(graph):
    names = {o["object_id"]: f"{o['names'][0]}#{n}" for n, o in enumerate(graph["objects"], 1)}
    details = [f"{names[o['object_id']]}: {', '.join(o['attributes'])}"
               for o in graph["objects"] if o.get("attributes")]
    relations = [f"{names[r['subject_id']]} {r['predicate'].lower()} {names[r['object_id']]}"
                 for r in graph["relationships"]
                 if r["subject_id"] in names and r["object_id"] in names]
    return (f"Objects: {', '.join(names.values())}\nDetails: {'; '.join(details)}\n"
            "Relations:\n" + "\n".join(relations))


def answer(job):
    photo, source = job
    questions = "\n".join(f"{n}. {q['question']}" for n, q in enumerate(photo["qas"], 1))
    prompt = (f"Answer each question from {SOURCES[source]} in a few words. Always give your best "
              f"guess.\n{questions}\nReply with only three lines, like: 1. answer")
    if source != "photo":
        prompt = (f"Scene graph of one photo, written by people:\n{graph_text(photo['graph'])}"
                  f"\n\n{prompt}")
    pictures = [] if source == "graph" else [("", photo_file(photo))]
    lines = dict(re.findall(r"^\s*(\d)[.)]\s*(.+)$", ask(MODEL, prompt, pictures, "low"), re.M))
    return [{"photo": photo["id"], "source": source, "question": q["question"],
             "human": q["answer"], "answer": lines.get(str(n), "")}
            for n, q in enumerate(photo["qas"], 1)]


def grade(rows):
    """Grade in shuffled groups of 60."""
    order = list(range(len(rows)))
    random.Random(1).shuffle(order)

    def judge(group):
        listing = "\n".join(
            f"{n}. Q: {rows[i]['question']} | Human answer: {rows[i]['human']} | "
            f"Answer to grade: {rows[i]['answer']}" for n, i in enumerate(group, 1))
        reply = ask(JUDGE, "Grade each answer. 1 if it means the same as the human answer or is a "
                    "clearly equivalent or more exact version of it, else 0.\n"
                    f"{listing}\n\nReply with only lines like: 12: 1", effort="low")
        for n, mark in re.findall(r"^\s*(\d+)\s*:\s*([01])", reply, re.M):
            rows[group[int(n) - 1]]["right"] = int(mark)

    with ThreadPoolExecutor(6) as pool:
        list(pool.map(judge, [order[i:i + 60] for i in range(0, len(order), 60)]))


def run(number):
    photos = json.loads((RESULTS / f"photos_{number}.json").read_text(encoding="utf-8"))
    jobs = [(photo, source) for photo in photos for source in SOURCES]
    with ThreadPoolExecutor(8) as pool:
        list(pool.map(photo_file, photos))
        rows = [row for part in pool.map(answer, jobs) for row in part]
    grade(rows)
    (RESULTS / f"answers_{number}.json").write_text(json.dumps(rows, indent=1), encoding="utf-8")


def report():
    rows = [row for file in sorted(RESULTS.glob("answers_*.json"))
            for row in json.loads(file.read_text(encoding="utf-8"))]
    right = {source: [r.get("right", 0) for r in rows if r["source"] == source]
             for source in SOURCES}
    for source, marks in right.items():
        print(f"{source:6} {sum(marks)} of {len(marks)}  ({sum(marks) / len(marks) * 100:.1f}%)")
    for a, b in (("photo", "both"), ("graph", "photo")):
        pairs = list(zip(right[a], right[b]))
        wins, losses = pairs.count((0, 1)), pairs.count((1, 0))
        n = wins + losses
        p = min(1, 2 * sum(comb(n, k) for k in range(min(wins, losses) + 1)) / 2**n)
        print(f"{b} against {a}: {wins} won, {losses} lost, McNemar p = {p:.2g}")


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    if mode in ("1", "2"):
        run(int(mode))
        report()
    elif mode == "report":
        report()
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
