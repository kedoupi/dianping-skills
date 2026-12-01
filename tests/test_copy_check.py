import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills/dianping-assistant/scripts"))
import copy_check as c

CASES = json.loads((ROOT / "tests/copy_cases.json").read_text(encoding="utf-8"))
QUOTES = ["点了一壶茉莉花茶", "香气清淡", "靠窗的位置安静", "等了大约十分钟才上茶"]


def record(draft, quotes, **changes):
    evidence = [{"clause": part, "quotes": [{"source": "u1", "quote": q} for q in found]}
                for part, found in zip(c.clauses(draft), quotes)]
    return {"sources": [{"id": "u1", "kind": "user", "text": CASES["source"]}],
            "draft": draft, "evidence": evidence, **changes}


class CopyCheckTest(unittest.TestCase):
    def sources(self, text):
        return [{"id": "u1", "kind": "user", "text": text}]

    def test_short_real_opinions_are_kept(self):
        self.assertEqual(self.problems(record("就是贵，好吃", [["贵"], ["好吃"]],
                                              sources=self.sources("海底捞，贵，好吃"))), [])
        text = "菜、环境、服务都不错"
        self.assertEqual(self.problems(record(text, [["菜"], ["环境"], ["服务都不错"]], sources=self.sources(text))), [])
        self.assertEqual(self.problems(record("贵", [["贵"]], sources=self.sources("不贵"))), [("贵", "quote too short")])

    def test_quote_places(self):
        # The short quote must not take the only place of the longer one, whatever the order.
        text = "靠窗的位置安静，整体安静"
        for order in (("安静", "靠窗的位置安静"), ("靠窗的位置安静", "安静")):
            self.assertEqual(self.problems(record("很静，靠窗", [[q] for q in order], sources=self.sources(text))), [])
        # A clause reuses its own place first, so the other place stays free.
        self.assertEqual(self.problems(record("靠窗很静，整体静", [["靠窗的位置安静", "安静"], ["安静"]],
                                              sources=self.sources("整体安静，靠窗的位置安静"))), [])
        # A single word may not use the same word inside another clause.
        self.assertEqual(self.problems(record("贵，真贵", [["贵"], ["贵"]], sources=self.sources("饮料不贵， 贵"))),
                         [("真贵", "quote already used")])
        # Every place counts, even where a quote overlaps itself.
        self.assertEqual(self.problems(record("店很香，真香", [["店里很香"], ["很香很香"]],
                                              sources=self.sources("店里很香很香很香"))), [])
        # A quote is plain text, not a pattern.
        self.assertEqual(self.problems(record("打分", [["4.5分"]], sources=self.sources("打了4x5分"))),
                         [("打分", "quote not in source")])
        # One remark about two things stays one clause, so neither complaint is lost.
        both = "菜和环境都差"
        self.assertEqual(self.problems(record(both, [[both]], sources=self.sources(both))), [])
        # One clause may use overlapping quotes; another clause may not.
        self.assertEqual(self.problems(record("香气清淡", [["香气清淡", "清淡"]])), [])
        data = record("香气清淡，淡，没有", [["香气清淡"], ["清淡"], []])
        self.assertEqual(c.check(data)["problems"], [
            {"number": 2, "clause": "淡", "problem": "quote already used"},
            {"number": 3, "clause": "没有", "problem": "no evidence"}])

    def test_attribution_may_quote_the_origin(self):
        venue = [{"id": "u1", "kind": "venue", "origin": "商家官网", "text": "提供茉莉花茶"}]
        self.assertEqual(self.problems(record("茶特别好喝", [["商家官网"]], sources=venue)),
                         [("茶特别好喝", "origin only names the source")])
        self.assertEqual(self.problems(record("茶好喝", [["花茶\n商家"]], sources=venue)),
                         [("茶好喝", "quote not in source")])
        self.assertEqual(self.problems(record("官网写着有花茶", [["官网", "茉莉花茶"]], sources=venue)), [])
        quotes = [["商家官网"], ["提供茉莉花茶"]]
        self.assertEqual(self.problems(record("据商家官网介绍，提供茉莉花茶", quotes, sources=venue)), [])

    def test_template_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            source, target = Path(tmp) / "点评.json", Path(tmp) / "依据.json"
            data = record(CASES["faithful"], [[q] for q in QUOTES])
            source.write_text(json.dumps(data), encoding="utf-8")

            def run(*args):
                done = subprocess.run([sys.executable, c.__file__, *map(str, args)], cwd=tmp, capture_output=True,
                                      env={**os.environ, "PYTHONIOENCODING": "cp1252"})
                self.assertEqual(done.stderr, b"")
                self.assertNotIn(tmp, done.stdout.decode("ascii"))
                return done.returncode, json.loads(done.stdout)

            self.assertEqual(run("--file", source, "--template", target), (0, {"verdict": "TEMPLATE", "clauses": 4}))
            self.assertIn("靠窗的位置挺安静".encode(), target.read_bytes())
            made = json.loads(target.read_text(encoding="utf-8"))
            self.assertEqual([e["quotes"] for e in made["evidence"]], [[]] * 4)
            before = target.read_bytes()
            for blocked in (target, source, Path(tmp) / "missing" / "x.json"):
                self.assertEqual(run("--file", source, "--template", blocked)[0], 2)
            self.assertEqual(target.read_bytes(), before)
            made["evidence"] = data["evidence"]
            target.write_text(json.dumps(made, ensure_ascii=False), encoding="utf-8")
            self.assertEqual(run("--file", target)[1]["verdict"], "REFERENCES_OK")
            source.write_text("[]", encoding="utf-8")
            self.assertEqual(run("--file", source, "--template", Path(tmp) / "new.json")[0], 2)
            self.assertFalse((Path(tmp) / "new.json").exists())

    def problems(self, data):
        return [(p["clause"], p["problem"]) for p in c.check(data)["problems"]]

    def test_faithful_draft_only_confirms_references(self):
        result = c.check(record(CASES["faithful"], [[q] for q in QUOTES]))
        self.assertEqual(result, {"verdict": "REFERENCES_OK", "problems": [], "meaning": "not_checked"})

    def test_observed_additions_need_their_own_evidence(self):
        for draft in CASES["drafts"]:
            with self.subTest(host=draft["host"]):
                parts = c.clauses(draft["text"])
                self.assertTrue(set(draft["unsupported"]) <= set(parts))
                # Added clauses may cite nothing, or reuse the quote of a true clause.
                for extra, expected in (([], "no evidence"), (["香气清淡"], "quote already used")):
                    quotes, first = [], True
                    for part in parts:
                        if part in draft["unsupported"]:
                            quotes.append(extra)
                        else:
                            quotes.append(["香气清淡"] if first else [])
                            first = False
                    found = dict(self.problems(record(draft["text"], quotes)))
                    for clause in draft["unsupported"]:
                        self.assertEqual(found[clause], expected)

    def test_meaning_is_not_judged(self):
        # A known limit: a real, unused quote can still be exaggerated.
        result = c.check(record("全城最香的茶", [["香气清淡"]]))
        self.assertEqual((result["verdict"], result["meaning"]), ("REFERENCES_OK", "not_checked"))

    def test_quotes_must_exist_and_not_overlap(self):
        for quote, problem in (("香气浓郁", "quote not in source"), ("茶", "quote too short"), ("，。", "quote too short"),
                               ("", "quote too short")):
            self.assertEqual(self.problems(record("茶香", [[quote]])), [("茶香", problem)])
        self.assertEqual(self.problems(record("香气淡，很清淡", [["香气清淡"], ["清淡"]])),
                         [("很清淡", "quote already used")])
        data = record("茶香", [["香气清淡"]])
        data["evidence"][0]["quotes"][0]["source"] = "u2"
        self.assertEqual(self.problems(data), [("茶香", "unknown source")])
        # The same words may be used twice only when the source says them twice.
        data = record("很安静，真安静", [["安静"], ["安静"]],
                      sources=[{"id": "u1", "kind": "user", "text": "安静，真的安静"}])
        self.assertEqual(self.problems(data), [])

    def test_every_clause_is_listed(self):
        self.assertEqual(c.clauses("人均4.5分,花了1,000元！～\n好喝…… 😀。Nice, quiet."),
                         ["人均4.5分", "花了1,000元", "好喝", "Nice", "quiet"])
        for sep in "⭐【】[]/|·•〜．｡。-—🇨" + "\r\u2028":
            self.assertEqual(c.clauses(f"安静{sep}舒服"), ["安静", "舒服"], ascii(sep))
        for draft in ("安静 - 舒服", "安静+舒服", "安静 + 舒服", "安静_舒服", "安静^_^舒服"):
            self.assertEqual(c.clauses(draft), ["安静", "舒服"], draft)
        self.assertEqual(c.clauses("好吃^_^"), ["好吃"])
        self.assertEqual(c.clauses("花了200，100%推荐"), ["花了200", "100%推荐"])
        for line in ("\n", "\r\n", chr(0x2028), chr(0x2029)):
            self.assertEqual(c.clauses(f"Nice tea{line}quiet room"), ["Nice tea", "quiet room"], ascii(line))
        self.assertEqual(c.clauses("人均100,5个人都满意"), ["人均100", "5个人都满意"])
        for whole in ("18:30到店", "18：30到店", "等了10~15分钟", "等了10～15分钟", "3-4个人", "评分4.5", "花了1,000元",
                      "点了“桂花乌龙”", "点了《春日》套餐", "打了9折20%", "人均¥58", "It's nice", "A&B套餐", "A+B套餐", "3+1套餐",
                      "Café's tea", "Cafe" + chr(0x301) + "'s tea",
                      "cafe\u0301不错", "点了 3 杯"):
            self.assertEqual(c.clauses(whole), [whole], whole)
        for joined in ("安静、舒服", "安静 舒服", "安静（舒服）", "安静(舒服)", "安静😀舒服", "安静☕舒服", "安静☕\ufe0f舒服", "安静\u3000舒服"):
            self.assertEqual(c.clauses(joined), ["安静", "舒服"], joined)
        self.assertEqual(c.clauses("等了10,不错。共20。"), ["等了10", "不错", "共20"])
        data = record(CASES["faithful"], [[q] for q in QUOTES])
        for evidence in (data["evidence"][:-1], data["evidence"][::-1], []):
            with self.assertRaises(ValueError):
                c.check({**data, "evidence": evidence})
        template = {k: v for k, v in data.items() if k != "evidence"}
        result = c.check(template)
        self.assertEqual((result["verdict"], [e["clause"] for e in result["evidence"]]),
                         ("TEMPLATE", c.clauses(CASES["faithful"])))
        self.assertEqual(len(self.problems({**template, "evidence": result["evidence"]})), 4)

    def test_documented_example(self):
        guide = (ROOT / "skills/dianping-assistant/references/review-quality.md").read_text(encoding="utf-8")
        example = json.loads(guide.split("```json\n")[1].split("```")[0])
        template = c.check(example)
        self.assertEqual(template["verdict"], "TEMPLATE")
        for item, quote in zip(template["evidence"], ("香气清淡", "靠窗的位置安静")):
            item["quotes"] = [{"source": "u1", "quote": quote}]
        self.assertEqual(c.check({**example, "evidence": template["evidence"]})["verdict"], "REFERENCES_OK")

    def test_documented_rewrite(self):
        source, draft = "下午去的。买了两个可颂。外皮酥。店里没座位。", "下午去买了两个可颂，外皮是酥的，店里没有座位。"
        guide = (ROOT / "skills/dianping-assistant/references/review-quality.md").read_text(encoding="utf-8")
        self.assertIn(f"“{source}”可以写成“{draft}”", guide)
        quotes = [["下午去的", "买了两个可颂"], ["外皮酥"], ["店里没座位"]]
        self.assertEqual(self.problems(record(draft, quotes, sources=self.sources(source))), [])

    def test_invalid_input(self):
        good = record("茶香", [["香气清淡"]])
        user = good["sources"][0]
        for changes in ({"sources": []}, {"sources": [user, {**user, "text": "别的话"}]},
                        {"sources": [user, {**user, "id": "u2", "text": user["text"] + " "}]}, {"sources": [{**user, "kind": "guess", "origin": "x"}]},
                        {"sources": [{**user, "kind": "venue"}]}, {"sources": [{**user, "text": " "}]},
                        {"draft": "，。"}, {"draft": None}, {"evidence": None}, {"evidence": [{"clause": "茶香"}]},
                        {"evidence": [{"clause": "茶香", "quotes": ["香气清淡"]}]}, {"passed": True}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                c.check({**good, **changes})
        with self.assertRaises(ValueError):
            c.check({"sources": [user], "draft": "，。"})
        venue = {**good, "sources": [{**user, "kind": "venue", "origin": "高德"}]}
        self.assertEqual(c.check(venue)["verdict"], "REFERENCES_OK")

    def test_real_process_on_a_non_utf8_console(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "点评.json"
            good = json.dumps(record("茶香é", [["香气清淡"]]), ensure_ascii=False).encode()
            bad = json.dumps(record("茶香é", [[]]), ensure_ascii=False).encode()
            for content, code in ((b"\xef\xbb\xbf" + good, 0), (bad, 1), (b"{", 2), (b"\xff", 2), (b"[]", 2),
                                  (b"[" * 200000, 2), (None, 2)):
                path.write_bytes(content) if content is not None else path.unlink()
                done = subprocess.run([sys.executable, c.__file__, "--file", str(path)], cwd=tmp, capture_output=True,
                                      env={**os.environ, "PYTHONIOENCODING": "cp1252"})
                self.assertEqual((done.returncode, done.stderr), (code, b""), (content or b"")[:20])
                self.assertTrue(done.stdout.isascii())
                self.assertNotIn(tmp, json.loads(done.stdout).get("message", ""))


if __name__ == "__main__":
    unittest.main()
