#!/usr/bin/env python3
# Generate synthetic examples around profanity lists for multiple languages.

import csv, json, random
import argparse

TEMPLATES = {
  "en": [
    "you are a {term}",
    "stop being a {term}",
    "what a {term}",
    "this is {term} behavior",
  ],
  "ta": ["நீ {term}", "{term} மாதிரி இருக்கே", "இது {term} தான்"],
  "te": ["నువ్వు ఒక {term}", "{term} లా ఉంటావు"],
  "ml": ["നീ ഒരു {term}", "{term} പോലെയാണ്"],
  "kn": ["ನೀನು ಒಂದು {term}", "{term} ತರ ಇದ್ದೀಯ"],
}

def main(csv_in, out_jsonl):
    with open(csv_in, encoding="utf-8") as f, open(out_jsonl, "w", encoding="utf-8") as out:
        r = csv.DictReader(f)
        for row in r:
            lang = row["language"]
            term = row["term"]
            if not term.strip(): continue
            tmpls = TEMPLATES.get(lang.lower(), []) + TEMPLATES.get(lang, []) + TEMPLATES.get("en", [])
            for t in random.sample(tmpls, k=min(3, len(tmpls))):
                text = t.replace("{term}", term)
                item = {"text": text, "language": lang, "label": "toxic", "source":"synthetic"}
                out.write(json.dumps(item, ensure_ascii=False) + "\n")

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--input_csv", required=True)
    ap.add_argument("--out_jsonl", default="data/synthetic.jsonl")
    args = ap.parse_args()
    main(args.input_csv, args.out_jsonl)