"""Draw the photos and questions from Visual Genome. Writes results/photos_1.json and photos_2.json.

Photos have 15 to 60 labelled relations and get 3 random questions each, without "why" and "when".
Round 1 has 40 photos, round 2 has 120 new ones.
"""
import json
import random
import re
import urllib.request
import zipfile
from pathlib import Path

HERE = Path(__file__).parent
SOURCE = "https://homes.cs.washington.edu/~ranjay/visualgenome/data/dataset/"
ROUNDS = ((1, 40, 22), (2, 120, 23))  # round, photos, seed


def load(name):
    file = HERE / "data" / f"{name}.json.zip"
    if not file.exists():
        print("downloading", name)
        file.parent.mkdir(exist_ok=True)
        urllib.request.urlretrieve(SOURCE + file.name, file)
    with zipfile.ZipFile(file) as z:
        return json.load(z.open(z.namelist()[0]))


def usable(questions):
    return [q for q in questions if not re.match(r"(why|when)", q["question"], re.I)]


def main():
    graphs = {g["image_id"]: g for g in load("scene_graphs")
              if 15 <= len(g["relationships"]) <= 60}
    questions = {q.get("id", q.get("image_id")): usable(q["qas"]) for q in load("question_answers")}
    images = {i["image_id"]: i for i in load("image_data")}
    pool = sorted(i for i in graphs if len(questions.get(i, [])) >= 3)
    print(len(pool), "photos fit")

    used = set()
    for number, count, seed in ROUNDS:
        rng = random.Random(seed)
        order = pool.copy()
        rng.shuffle(order)
        picked = [i for i in order if i not in used][:count]
        used.update(picked)
        photos = [{"id": i, "url": images[i]["url"], "w": images[i]["width"],
                   "h": images[i]["height"], "graph": graphs[i],
                   "qas": rng.sample(questions[i], 3)} for i in picked]
        (HERE / "results" / f"photos_{number}.json").write_text(json.dumps(photos))


if __name__ == "__main__":
    main()
