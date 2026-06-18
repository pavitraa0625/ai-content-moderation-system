#!/usr/bin/env python3
# Text normalization, tokenization, emoji handling, slang mapping, transliteration, language detection.

import re, unicodedata, json
from typing import Dict, Any
import emoji
from langid import classify

EMOJI_MAP = { "🤬": "<anger>", "😡": "<anger>", "😂": "<laugh>", "🤣": "<laugh>" }
SLANG_MAP = {
    # Extend per language
    "en": {"wtf": "what the fuck", "fkn": "fucking"},
}
WHITESPACE_RE = re.compile(r"\s+")

def normalize_unicode(text: str) -> str:
    return unicodedata.normalize("NFC", text)

def replace_emoji(text: str) -> str:
    out = []
    for ch in text:
        if ch in EMOJI_MAP:
            out.append(EMOJI_MAP[ch])
        else:
            out.append(ch)
    return "".join(out)

def normalize_punctuation(text: str) -> str:
    text = text.replace("’", "'").replace("“","\"").replace("”","\"")
    text = re.sub(r"[!?]{2,}", " ! ", text)
    text = re.sub(r"\.{2,}", " ... ", text)
    return text

def slang_expand(text: str, lang: str) -> str:
    m = SLANG_MAP.get(lang, {})
    tokens = text.split()
    return " ".join(m.get(t.lower(), t) for t in tokens)

def lang_detect(text: str) -> Dict[str, Any]:
    # langid returns (lang, score)
    lang, score = classify(text)
    return {"lang": lang, "confidence": float(score)}

def preprocess(text: str, language_hint: str = None) -> Dict[str, Any]:
    t = normalize_unicode(text.strip())
    t = replace_emoji(t)
    t = normalize_punctuation(t)
    t = WHITESPACE_RE.sub(" ", t).strip()
    ld = lang_detect(t)
    lang = language_hint or ld["lang"]
    t = slang_expand(t, lang)
    return {"text": t, "language": lang, "lang_conf": ld["confidence"]}

if __name__ == "__main__":
    import sys
    print(json.dumps(preprocess("WTF 😂 you idiot!!"), ensure_ascii=False, indent=2))