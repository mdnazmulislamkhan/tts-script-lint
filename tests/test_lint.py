import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from tts_script_lint import check, estimate_seconds, fix, word_count
from tts_script_lint.cli import main
from tts_script_lint.numbers import cardinal, ordinal, year

FIXES = {
    "He won $1,200.": "He won one thousand two hundred dollars.",
    "It cost $3.5 million today.": "It cost three point five million dollars today.",
    "Rent is $2k and $1.5M.": "Rent is two thousand dollars and one point five million dollars.",
    "Gone in 1500 days.": "Gone in one thousand five hundred days.",
    "It fell to -5 degrees.": "It fell to minus five degrees.",
    "It was $4.99 or $1.": "It was four dollars and ninety nine cents or one dollar.",
    "Just $0.50 left.": "Just fifty cents left.",
    "Up 45% now.": "Up forty five percent now.",
    "It hit at 2:05 AM.": "It hit at two oh five AM.",
    "Call at 7 p.m. sharp.": "Call at seven PM sharp.",
    "Meet at 3:00 then.": "Meet at three o'clock then.",
    "Back in 1999 it closed.": "Back in nineteen ninety nine it closed.",
    "On May 4, 2021 it sank.": "On May fourth, twenty twenty one it sank.",
    "The 1990s were loud.": "The nineteen nineties were loud.",
    "Her 21st birthday.": "Her twenty first birthday.",
    "Ages 5-10 only.": "Ages five to ten only.",
    "They called 911 twice.": "They called nine one one twice.",
    "12 people left.": "Twelve people left.",
    "One.\n12 people left.": "One.\nTwelve people left.",
    "Dr. Lee vs. Mr. Ray": "Doctor Lee versus Mister Ray",
    "The U.S. Army came.": "The US Army came.",
    "He left the U.S. She stayed.": "He left the US. She stayed.",
    "Salt & pepper": "Salt and pepper",
    "He ran \u2014 then fell.": "He ran, then fell.",
    "Wait... what happened?": "Wait, what happened?",
    "Then... Nothing.": "Then. Nothing.",
    "She left (alone) at noon.": "She left, alone, at noon.",
    "She left (alone).": "She left, alone.",
    "He ran; she hid.": "He ran. She hid.",
    "Keep it; 45% never do.": "Keep it. Forty five percent never do.",
    "One rule: never look.": "One rule, never look.",
    "No way?!": "No way?",
    "So sad \U0001f494": "So sad",
}


class Numbers(unittest.TestCase):
    def test_words(self):
        self.assertEqual(cardinal(0), "zero")
        self.assertEqual(cardinal(1_000_015), "one million fifteen")
        self.assertEqual(ordinal(12), "twelfth")
        self.assertEqual(ordinal(20), "twentieth")
        self.assertEqual(year(2005), "two thousand five")
        self.assertEqual(year(1905), "nineteen oh five")
        self.assertEqual(year(1900), "nineteen hundred")


class Fix(unittest.TestCase):
    def test_each_fix(self):
        for before, after in FIXES.items():
            with self.subTest(before):
                self.assertEqual(fix(before), after)

    def test_fix_twice_changes_nothing(self):
        for before in FIXES:
            with self.subTest(before):
                self.assertEqual(fix(fix(before)), fix(before))

    def test_clean_script_is_untouched(self):
        text = "This man slept in his car, and nobody knew. He's a well-known coach.\n\nWould you?\n"
        self.assertEqual(fix(text), text)
        self.assertEqual(check(text), [])

    def test_manual_items_are_reported_and_left_alone(self):
        text = "[pause] Go to https://example.com or call 555-1234 #fyp"
        self.assertEqual(fix(text), text)
        issues = check(text)
        self.assertEqual([i.rule for i in issues], ["stage-direction", "link", "phone", "hashtag"])
        self.assertTrue(all(i.fix is None for i in issues))

    def test_unclear_numbers_are_left_for_a_person(self):
        for token in ("2.0.1", "24/7", "9/11", "COVID-19", "A4", "3x", "4K"):
            with self.subTest(token):
                text = f"It said {token} today."
                self.assertEqual(fix(text), text)
                self.assertEqual([i.rule for i in check(text)], ["mixed"])


class Check(unittest.TestCase):
    def test_position(self):
        issue = check("Fine.\nHe paid $5.")[0]
        self.assertEqual((issue.line, issue.col, issue.rule, issue.fix), (2, 9, "money", "five dollars"))

    def test_long_and_comma_heavy_sentences(self):
        self.assertEqual([i.rule for i in check("word " * 26 + ".")], ["long-sentence"])
        self.assertEqual([i.rule for i in check("a, b, c, d, e.")], ["many-commas"])

    def test_duration_counts_spoken_words(self):
        self.assertEqual(word_count("He's well-known, right?"), 3)
        self.assertEqual(estimate_seconds("$1,200", wpm=60), 5)


class Cli(unittest.TestCase):
    def run_cli(self, text, *args):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "s.txt"
            path.write_text(text, encoding="utf-8")
            out, err = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                code = main([args[0], str(path), *args[1:]])
            return code, out.getvalue()

    def test_exit_codes(self):
        self.assertEqual(self.run_cli("All good here.", "check")[0], 0)
        self.assertEqual(self.run_cli("He paid $5.", "check")[0], 1)
        self.assertEqual(self.run_cli("All good here.", "check", "--min-seconds", "60")[0], 1)
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(main(["check", "/no/such/file"]), 2)

    def test_json_and_fix(self):
        data = json.loads(self.run_cli("He paid $5.", "check", "--json")[1])
        self.assertEqual(data["issues"][0]["fix"], "five dollars")
        self.assertEqual(self.run_cli("He paid $5.", "fix"), (0, "He paid five dollars.\n"))


if __name__ == "__main__":
    unittest.main()
