"""Check that every clause of an ordinary review quotes a recorded source.

This checks quotes only. It cannot tell whether a clause exaggerates its quote or
whether a source is real, so REFERENCES_OK never means the facts passed.
Exit codes: 0 REFERENCES_OK or TEMPLATE, 1 REVISE, 2 invalid input.
"""
import argparse
import json
from pathlib import Path
import re

KINDS = ("user", "photo", "venue")
# Code points are written as numbers so that no invisible character hides in this file.
CJK = "[%s-%s]" % (chr(0x3400), chr(0x9fff))
ACCENTS = "%s-%s" % (chr(0x300), chr(0x36f))
LETTER = "[A-Za-z%s-%s%s]" % (chr(0xc0), chr(0x24f), ACCENTS)
LINES = "[\r\n%s%s]" % (chr(0x2028), chr(0x2029))
# Any symbol ends a clause unless it is listed here: joiners inside numbers, times and
# ranges (4.5, 1,000, 18:30, 10~15, 3+1), letters (It's, A&B, A+B), quotation marks,
# units and accents.
MARKS = re.compile(
    r"(?P<keep>(?<=\d)(?:[.．:：~～〜/–—+-]|,(?=\d{3}(?!\d)))(?=\d)"
    r"|(?<=" + LETTER + r")['’&+-](?=" + LETTER + r")|[\"“”‘’「」『』《》%％‰¥￥$€£°℃" + ACCENTS + r"])"
    r"|(?P<stop>[^\w\s]|_|" + LINES + r"|(?<=" + CJK + r")\s+(?=" + CJK + r"))")


def need(condition, message):
    if not condition:
        raise ValueError(message)


def spans(text):
    """Return the start and end of every clause that contains a word."""
    stops = [m.span() for m in MARKS.finditer(text) if m.lastgroup == "stop"]
    starts = [0] + [end for _, end in stops]
    ends = [start for start, _ in stops] + [len(text)]
    result = []
    for start, end in zip(starts, ends):
        part = text[start:end]
        if re.search(r"\w", part):
            start += len(part) - len(part.lstrip())
            result.append((start, start + len(part.strip())))
    return result


def clauses(draft):
    return [draft[start:end] for start, end in spans(draft)]


def words(quote):
    return len(re.findall(r"\w", quote))


def places(text, quote):
    """Find a quote; a single word counts only where it is a whole clause."""
    found = [(m.start(), m.start() + len(quote)) for m in re.finditer("(?=" + re.escape(quote) + ")", text)]
    return found if words(quote) > 1 else [place for place in found if place in spans(text)]


def claim(found, used, owner):
    """Reserve a place no other clause has used, preferring one this clause already uses."""
    def overlaps(place, mine):
        return any(place[0] < b and a < place[1] for a, b, other in used if (other == owner) == mine)
    free = [place for place in found if not overlaps(place, False)]
    if not free:
        return False
    used.append((*min(free, key=lambda place: not overlaps(place, True)), owner))
    return True


def check(record):
    need(isinstance(record, dict) and set(record) <= {"sources", "draft", "evidence"}
         and isinstance(record.get("draft"), str), "use sources, draft and evidence")
    parts = clauses(record["draft"])
    need(parts, "the draft is empty")
    need(isinstance(record.get("sources"), list) and record["sources"], "sources must be a non-empty list")
    sources, seen = {}, set()
    for source in record["sources"]:
        need(isinstance(source, dict) and set(source) <= {"id", "kind", "text", "origin"}
             and all(isinstance(v, str) and v.strip() for v in source.values())
             and {"id", "kind", "text"} <= set(source) and source["kind"] in KINDS,
             f"each source needs id, text and a kind from {list(KINDS)}")
        need(source["kind"] == "user" or "origin" in source, "photo and venue sources need an origin")
        need(source["id"] not in sources, "source ids must be unique")
        need((source["kind"], source["text"].strip()) not in seen, "the same source text is listed twice")
        seen.add((source["kind"], source["text"].strip()))
        sources[source["id"]] = source
    if "evidence" not in record:
        return {"verdict": "TEMPLATE", "evidence": [{"clause": part, "quotes": []} for part in parts]}
    evidence = record["evidence"]
    need(isinstance(evidence, list) and all(
        isinstance(item, dict) and set(item) == {"clause", "quotes"} and isinstance(item["quotes"], list)
        and all(isinstance(q, dict) and set(q) == {"source", "quote"}
                and all(isinstance(v, str) for v in q.values()) for q in item["quotes"])
        for item in evidence), "each evidence item needs clause and quotes with source and quote")
    need([item["clause"] for item in evidence] == parts,
         "evidence must list every clause of this draft in order; run again without evidence for a new template")
    problems, quotes, used = [], [], {name: [] for name in sources}
    for number, item in enumerate(evidence, 1):
        if not item["quotes"]:
            problems.append((number, "no evidence"))
        quotes += [(number, quote["source"], quote["quote"]) for quote in item["quotes"]]
    # Place long quotes first, so a short one does not take the only place of a longer one.
    for number, name, quote in sorted(quotes, key=lambda q: -len(q[2])):
        source = sources.get(name)
        if source is None:
            problems.append((number, "unknown source"))
            continue
        found = places(source["text"], quote)
        origin = source["kind"] != "user" and places(source["origin"], quote)
        if not found and origin:
            # The origin supports only a clause that names it, such as "the official site says".
            if quote not in parts[number - 1]:
                problems.append((number, "origin only names the source"))
        elif not found:
            problems.append((number, "quote too short" if words(quote) < 2 else "quote not in source"))
        elif not claim(found, used[name], number):
            problems.append((number, "quote already used"))
    problems = [{"number": number, "clause": parts[number - 1], "problem": problem}
                for number, problem in sorted(problems)]
    return {"verdict": "REVISE" if problems else "REFERENCES_OK", "problems": problems, "meaning": "not_checked"}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--file", type=Path, required=True)
    parser.add_argument("--template", type=Path,
                        help="write a new UTF-8 file with every clause, ready for its quotes")
    a = parser.parse_args(argv)
    try:
        record = json.loads(a.file.read_text(encoding="utf-8-sig"))
        if a.template:
            need(isinstance(record, dict), "use sources, draft and evidence")
            record.pop("evidence", None)
        result = check(record)
        if a.template:
            content = json.dumps({**record, "evidence": result["evidence"]}, ensure_ascii=False, indent=2).encode("utf-8")
            with open(a.template, "xb") as target:
                target.write(content)
            result = {"verdict": "TEMPLATE", "clauses": len(result["evidence"])}
    except FileExistsError:
        result = {"verdict": "ERROR", "message": "the template file already exists; use a new name"}
    except OSError:    # Its full text would show a private path.
        result = {"verdict": "ERROR", "message": "a file cannot be read or written"}
    except (ValueError, RecursionError) as error:
        result = {"verdict": "ERROR", "message": str(error)}
    # ASCII output cannot fail on a non-UTF-8 console.
    print(json.dumps(result, ensure_ascii=True, indent=2))
    return {"ERROR": 2, "REVISE": 1}.get(result["verdict"], 0)


if __name__ == "__main__":
    raise SystemExit(main())
