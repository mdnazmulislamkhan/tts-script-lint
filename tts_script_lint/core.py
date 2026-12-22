from __future__ import annotations

import re
from dataclasses import dataclass

from .numbers import cardinal, ordinal, plural, spoken, year

NUM = r"\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?"
SCALE = r"thousand|million|billion|trillion"
MONTHS = ("January|February|March|April|May|June|July|August|September|October|"
          "November|December")
UNITS = ("seconds|minutes|hours|days|weeks|months|years|people|men|women|kids|homes|cities|"
         "towns|schools|miles|feet|dollars|degrees|pounds|other|more")
STARTERS = "He|She|It|They|We|You|I|The|A|An|This|That|These|But|And|So|Then|Now|His|Her|In|On|At|When|After"
MAX_WORDS = 25
MAX_COMMAS = 4


@dataclass(frozen=True)
class Issue:
    line: int
    col: int
    rule: str
    text: str
    message: str
    fix: str | None = None   # None means a person has to decide


def _money(m):
    amount, scale = m["amount"], m["scale"]
    if scale:
        scale = {"k": "thousand", "m": "million", "b": "billion"}.get(scale.lower(), scale.lower())
        return f"{spoken(amount)} {scale} dollars"
    whole, _, cents = amount.replace(",", "").partition(".")
    out = []
    if int(whole) or not int(cents or 0):
        out.append(cardinal(int(whole)) + (" dollar" if int(whole) == 1 else " dollars"))
    if int(cents or 0):
        c = int((cents + "0")[:2])
        out.append(cardinal(c) + (" cent" if c == 1 else " cents"))
    return " and ".join(out)


def _clock(m):
    hour, minute = int(m["h"]), int(m["m"] or 0)
    half = (m["half"] or "").replace(".", "").replace(" ", "").upper()
    out = cardinal(hour)
    if minute:
        out += (" oh " if minute < 10 else " ") + cardinal(minute)
    elif not half:
        out += " o'clock"
    return out + (" " + half if half else "")


def _initials(m):
    # "in the U.S. He left" still needs its period; "the U.S. Army" does not.
    tail = m.string[m.end():]
    ends = not tail.strip() or re.match(rf"\s+(?:{STARTERS})\b|\s*\n", tail)
    return m[0].replace(".", "") + ("." if ends else "")


def _paren(m):
    return ", " + m["inner"].strip() + ","


def _semicolon(m):
    return ". " + (m["next"] or "").upper()


def _ellipsis(m):
    nxt = m.string[m.end():].lstrip()
    return ", " if nxt[:1].islower() else ". " if nxt else "."


TITLES = {"Dr.": "Doctor", "Mr.": "Mister", "Mrs.": "Missus", "Ms.": "Miz",
          "vs.": "versus", "etc.": "and so on", "e.g.": "for example",
          "i.e.": "that is", "approx.": "about", "Jr.": "Junior", "Sr.": "Senior",
          "Sgt.": "Sergeant", "Lt.": "Lieutenant", "Gov.": "Governor", "Sen.": "Senator"}

# (rule, pattern, message, replacement function or None). Order matters: the first
# rule to claim a piece of text keeps it, so "$5" is money before it is a number.
RULES = [
    ("link", r"https?://\S+|www\.\S+", "a voice reads a link out letter by letter", None),
    ("stage-direction", r"\[[^\]\n]*\]", "a voice may read this note out loud", None),
    ("hashtag", r"(?<!\w)[#@]\w+", "tags and handles belong in the caption", None),
    ("phone", r"(?<!\d)(?:\(?\d{3}\)?[ -])?\d{3}-\d{4}(?!\d)",
     "write the digits out the way you want them said", None),
    ("money", rf"\$(?P<amount>{NUM})(?:\s?(?P<scale>{SCALE}|[kKmMbB])\b)?", "write money as words", _money),
    ("mixed", r"\b\d+(?:\.\d+){2,}\b|\b\d+(?:/\d+)+\b|\b[A-Za-z]+-?\d+[\w-]*|"
              r"\b\d+(?!(?:st|nd|rd|th|s|am|pm|AM|PM)\b)[A-Za-z]+\b",
     "voices disagree on this one, write it the way you want it said", None),
    ("emoji", "[\u2600-\u27bf\U0001f000-\U0001faff]\ufe0f?", "a voice may read the emoji name",
     lambda m: ""),
    ("time", r"\b(?P<h>1[0-2]|[1-9])(?::(?P<m>[0-5]\d))?\s?(?P<half>(?i:[ap]\.\s?m\.|[ap]m\b))"
             r"|\b(?P<h2>1[0-2]|[1-9]):(?P<m2>[0-5]\d)\b", "write the time as words", None),
    ("percent", rf"(?P<n>{NUM})\s?%", "write the percent sign as a word",
     lambda m: spoken(m["n"]) + " percent"),
    ("decade", r"\b(?P<n>1[1-9]\d0|20\d0)s\b", "write the decade as words",
     lambda m: plural(year(int(m["n"])))),
    ("ordinal", r"\b(?P<n>\d+)(?:st|nd|rd|th)\b", "write the number as words",
     lambda m: ordinal(int(m["n"]))),
    ("year", rf"(?i:(?<=\bin )|(?<=\bsince )|(?<=\buntil )|(?<=\bearly )|(?<=\blate ))"
             rf"(?P<n>1[1-9]\d\d|20\d\d)\b(?![,.]\d)(?! (?:{UNITS})\b)", "write the year as words",
     lambda m: year(int(m["n"]))),
    ("date-year", rf"(?P<mon>\b(?:{MONTHS})(?: \d{{1,2}},)?) (?P<n>1[1-9]\d\d|20\d\d)\b",
     "write the year as words", None),
    ("range", r"\b(?P<a>\d{1,3})\s?[-\u2013]\s?(?P<b>\d{1,3})\b(?!-)", "write the range as words",
     lambda m: f"{cardinal(int(m['a']))} to {cardinal(int(m['b']))}"),
    ("number", rf"(?<![\w.])(?P<neg>(?<!\S)-)?(?P<n>{NUM})(?!\w)", "write the number as words",
     lambda m: "nine one one" if m["n"] == "911" else ("minus " if m["neg"] else "") + spoken(m["n"])),
    ("abbreviation", "|".join(rf"(?<!\w){re.escape(t)}" for t in TITLES),
     "the period can stop the voice", lambda m: TITLES[m[0]]),
    ("initials", r"\b(?:[A-Z]\.){2,}", "the periods can stop the voice", _initials),
    ("ampersand", r"\s?&\s?", "write it as a word", lambda m: " and "),
    ("ellipsis", r"\s?(?:\.{3,}|\u2026)\s*", "long pause in the middle of a thought", _ellipsis),
    ("dash", r"\s?(?:\u2014|--)\s?|\s[-\u2013]\s", "a dash makes many voices stop",
     lambda m: ", "),
    ("parentheses", r"\s?\((?P<inner>[^()\n]*)\)", "brackets break the flow", _paren),
    ("semicolon", r";\s*(?P<next>[a-z])?", "use a period or a comma", _semicolon),
    ("colon", r"(?<=[A-Za-z]):(?=\s)", "a colon makes many voices stop", lambda m: ","),
    ("repeat", r"([!?])[!?]+", "one mark is enough",
     lambda m: "?" if "?" in m[0] else "!"),
]


def _replacement(rule, m):
    if rule == "time":
        g = m.groupdict()
        if g["h"] is None:
            g.update(h=g["h2"], m=g["m2"])
        return _clock(g)
    if rule == "date-year":
        mon = re.sub(r"\d+(?=,)", lambda d: ordinal(int(d[0])), m["mon"])
        return f"{mon} {year(int(m['n']))}"
    return dict((r[0], r[3]) for r in RULES)[rule](m)


MANUAL = {"link", "stage-direction", "hashtag", "phone", "mixed"}


def _spans(text):
    taken, found = [], []
    for rule, pattern, message, _ in RULES:
        for m in re.finditer(pattern, text):
            if any(m.start() < e and s < m.end() for s, e in taken):
                continue
            taken.append(m.span())
            new = None if rule in MANUAL else _replacement(rule, m)
            found.append((m.start(), m.end(), rule, message, new))
    return sorted(found)


def _where(text, pos):
    return text.count("\n", 0, pos) + 1, pos - (text.rfind("\n", 0, pos) + 1) + 1


def _sentences(text):
    for m in re.finditer(r"[^.!?\n]+[.!?]*", text):
        lead = len(m[0]) - len(m[0].lstrip())
        if m[0].strip():
            yield m.start() + lead, m[0].strip()


def fix(text: str) -> str:
    """Return the script with every safe fix applied. Manual items are left alone."""
    out, last = [], 0
    for start, end, _, _, new in _spans(text):
        if new is None:
            continue
        before = text[:start].rstrip(" \t")
        if new[:1].islower() and (not before or before[-1] in ".!?;\n"):
            new = new[0].upper() + new[1:]
        out += [text[last:start], new]
        last = end
    result = "".join(out) + text[last:]
    result = re.sub(r",\s*([.,!?])", r"\1", result)
    result = re.sub(r"[ \t]{2,}", " ", result)
    result = re.sub(r"[ \t]+([.,!?])", r"\1", result)
    return re.sub(r"[ \t]+$", "", result, flags=re.M)


def check(text: str) -> list[Issue]:
    """List everything that could trip a text-to-speech voice, in reading order."""
    found, fixed = [], fix(text)
    for start, end, rule, message, new in _spans(text):
        found.append((start, Issue(*_where(text, start), rule, text[start:end].strip(), message,
                                   None if new is None else new.strip())))
    for start, sentence in _sentences(fixed):
        words, commas = word_count(sentence), sentence.count(",")
        opening = " ".join(sentence.split()[:5]) + "..."
        # Fixes keep line breaks, so the line number still matches the original.
        line = fixed.count("\n", 0, start) + 1
        if words > MAX_WORDS:
            found.append((float("inf"), Issue(line, 1, "long-sentence", opening,
                                              f"{words} words in one breath, try to split it")))
        if commas >= MAX_COMMAS:
            found.append((float("inf"), Issue(line, 1, "many-commas", opening,
                                              f"{commas} commas make the voice stop and start")))
    return [issue for _, issue in sorted(found, key=lambda p: (p[1].line, p[0]))]


def word_count(text: str) -> int:
    return len(re.findall(r"[^\W_]+(?:['\u2019-][^\W_]+)*", text))


def estimate_seconds(text: str, wpm: int = 160) -> float:
    """Rough spoken length, counted after numbers have become words."""
    return word_count(fix(text)) * 60 / wpm
