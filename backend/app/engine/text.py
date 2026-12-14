"""Turns everyday English, Hindi or Marathi text into known symptoms and warning signs.

Exact phrases are tried first. Anything left over goes to a scikit-learn TF-IDF
character model, which forgives spelling mistakes such as "hedache".
"""
import re
import unicodedata

from sklearn.feature_extraction.text import TfidfVectorizer

from ..data.redflags import RED_FLAGS

DEVANAGARI = "ऀ-ॣ॰-ॿ"
FUZZY_THRESHOLD = 0.62

# Only clear, adjacent denials count ("no fever", "don't have any chest pain").
# "no relief from chest pain" must still raise the alarm.
NEG_BEFORE = re.compile(
    r"(?:\bno|\bnot having|\bdo not have|\bdon't have|\bdont have|\bdoes not have|\bdoesn't have|\bwithout|\bnever had|\bhaven't had)"
    r"(?:\s+(?:any|a|an|the|more|severe))?\s*$")
NEG_AFTER = re.compile(rf"^[{DEVANAGARI}]{{0,4}}\s*(?:नहीं है|नही है|नहीं हैं|नहीं था|नहीं हो रहा|नाही|नाहीये|नाहीत)\s*(?:$|[।.,!?])")


def normalise(text):
    text = unicodedata.normalize("NFD", (text or "").lower())
    text = text.replace("़", "").replace("ँ", "ं")   # nukta, chandrabindu
    text = re.sub("[​-‍﻿]", "", text).replace("’", "'").replace("‘", "'")
    return re.sub(r"\s+", " ", text).strip()


def _pattern(phrase):
    p = normalise(phrase)
    body = re.escape(p).replace(r"\ ", r"\s+")
    if re.search(f"[{DEVANAGARI}]", p):
        tail = "(?!मान)" if p == "ताप" else ""      # ताप = fever, तापमान = temperature
        return re.compile(f"(?<![{DEVANAGARI}]){body}{tail}")
    return re.compile(rf"(?<![a-z]){body}(?![a-z])")


class PhraseMatcher:
    def __init__(self, vocabulary):
        """vocabulary: {id: [phrases]}"""
        pairs = [(normalise(p), key) for key, phrases in vocabulary.items() for p in phrases]
        pairs.sort(key=lambda x: -len(x[0]))        # longest phrase wins
        self.patterns = [(_pattern(p), key) for p, key in pairs]
        latin = [(p, k) for p, k in pairs if re.fullmatch(r"[a-z' -]+", p) and len(p) >= 5]
        self.fuzzy = latin
        self.vectoriser = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 3), sublinear_tf=True)
        self.matrix = self.vectoriser.fit_transform([p for p, _ in latin])

    def find(self, text, fuzzy=True):
        text = normalise(text)
        found, remaining = [], text
        for pattern, key in self.patterns:
            for m in list(pattern.finditer(remaining)):
                negated = NEG_BEFORE.search(text[:m.start()]) or NEG_AFTER.search(text[m.end():])
                # Same-length mask keeps positions aligned with the full text.
                remaining = remaining[:m.start()] + "#" * (m.end() - m.start()) + remaining[m.end():]
                if not negated and key not in found:
                    found.append(key)
        if fuzzy:
            for key in self._fuzzy(remaining):
                if key not in found:
                    found.append(key)
        return found

    def _fuzzy(self, text):
        hits = []
        for clause in re.split(r"[#,.;!?।\n]+", text):
            words = re.findall(r"[a-z']+", clause)
            windows = []
            for size in (1, 2, 3, 4):
                for i in range(len(words) - size + 1):
                    w = " ".join(words[i:i + size])
                    if len(w) >= 5:
                        windows.append((w, i))
            if not windows:
                continue
            sims = (self.vectoriser.transform([w for w, _ in windows]) @ self.matrix.T).toarray()
            for row, (window, start) in zip(sims, windows):
                best = row.argmax()
                phrase, key = self.fuzzy[best]
                if (row[best] >= FUZZY_THRESHOLD and len(phrase.split()) == len(window.split())
                        and _close(phrase, window)
                        and not NEG_BEFORE.search(" ".join(words[:start]))):
                    hits.append(key)
        return hits


def _close(a, b):
    """Every word must be a near-miss of its partner, so 'back pain' never reads as 'neck pain'."""
    return all(x == y or (len(x) >= 5 and _edits(x, y) <= (1 if len(x) < 8 else 2)) for x, y in zip(a.split(), b.split()))


def _edits(a, b):
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        row = [i]
        for j, cb in enumerate(b, 1):
            row.append(min(prev[j] + 1, row[-1] + 1, prev[j - 1] + (ca != cb)))
        prev = row
    return prev[-1]


_red_matcher = PhraseMatcher({k: v["phrases"] for k, v in RED_FLAGS.items()})


def find_red_flags(text):
    clean = normalise(text)
    for flag in RED_FLAGS.values():
        for phrase in flag.get("not_phrases", []):
            clean = re.sub(re.escape(phrase) + r"\w*", "stomach upset", clean)
    return _red_matcher.find(clean)
