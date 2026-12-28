"""Editorial measurements for one UTF-8 museum label."""
from collections import Counter
from pathlib import Path
import re
from statistics import median, fmean, pstdev
from unicodedata import normalize

# COMM034 (2026), Figure 1. Apply only to the word ranking.
STOP = frozenset("""
i me my myself we our ours ourselves you your yours yourself yourselves
he him his himself she her hers herself it its itself they them their
theirs themselves what which who whom this that these those am is are
was were be been being have has had having do does did doing a an the
and but if or because as until while of at by for with about against
between into through during before after above below to from up down in
out on off over under again further then once here there when where why
how all any both each few more most other some such no nor not only own
same so than too very s t can will just don should now
""".split())
TOKEN = re.compile(r"[^\W_]+(?:['-][^\W_]+)*")
END = re.compile(r"""[.!?]+["'”»)\]]*(?=\s|$)|\n\s*\n""")
TITLE = re.compile(r"\b(?:dr|prof|mr|mrs|ms|st)$")


def sentences(raw):
    s = normalize("NFC", raw.decode("utf-8-sig"))
    s = s.casefold().replace("’", "'").replace("\r\n", "\n")
    start = 0
    for mark in END.finditer(s):
        part = s[start:mark.start()]
        if mark.group() == "." and TITLE.search(part):
            continue
        if words := TOKEN.findall(part):
            yield words
        start = mark.end()
    if words := TOKEN.findall(s[start:]):
        yield words


def rank(tally, limit):
    return sorted(tally.items(), key=lambda p: (-p[1], p[0]))[:limit]


def measure(raw):
    terms, starts, sizes = Counter(), Counter(), []
    for row in sentences(raw):
        terms.update(w for w in row if w not in STOP)
        starts[row[0]] += 1
        sizes.append(len(row))
    stats = [fmean(sizes), median(sizes), pstdev(sizes)] if sizes else [None]*3
    return {
        "words": sum(sizes), "sentences": len(sizes),
        "terms": rank(terms, 50), "openings": rank(starts, 30),
        "lengths": dict(zip(("mean", "median", "sd"), stats)),
        "histogram": sorted(Counter(sizes).items())
    }


def word_frequency(filename):
    return measure(Path(filename).read_bytes())["terms"]


def sentence_starts(filename):
    return measure(Path(filename).read_bytes())["openings"]


def sentence_lengths(filename):
    return measure(Path(filename).read_bytes())["lengths"]
