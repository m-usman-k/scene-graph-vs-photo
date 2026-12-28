# scene-graph-vs-photo

A scene graph is a list of things in a picture and how they belong together, like "mug on desk". Does an AI still need one if it can simply look at the photo?

I took 160 random photos from [Visual Genome](https://homes.cs.washington.edu/~ranjay/visualgenome/index.html), where people wrote such lists by hand, and 480 questions that people asked about them. Claude Haiku 5.5 answered every question three times:

| It gets | Right |
|---|---|
| Only the list | 290 of 480 (60.4%) |
| Only the photo | 343 of 480 (71.5%) |
| Both | 359 of 480 (74.8%) |

The photo clearly beats the list. The step from photo to both is small enough to be chance (p = 0.10).

Claude Opus 5.6 graded every answer against the human one, in random order and without knowing which of the three it was looking at. The human labels are not perfect. One photo of two giraffes has eight giraffe labels, and from the list alone the model counted five.

## How the photos were picked

Photos with 15 to 60 labelled relations, three random questions each, no "why" or "when" questions. I ran 40 photos first and then 120 new ones, and all of them count.

## Run it

```
pip install -r requirements.txt
python run.py report     # my saved answers
python pick.py           # draw the same photos again, downloads 140 MB
python run.py 1          # ask again, 40 photos
python run.py 2          # ask again, 120 photos
```

Asking again needs the [Claude Code](https://claude.com/claude-code) command line and uses your own account.

The labels and questions in `results/photos_1.json` and `results/photos_2.json` are from Visual Genome by Ranjay Krishna and others, CC BY 4.0.
