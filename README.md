# tts-script-lint

A small command-line tool that reads a voiceover script and finds what will make a text-to-speech voice stumble: numbers, money, times, dashes, brackets, abbreviations, emoji and sentences too long for one breath. It can fix most of them for you.

I make short videos with AI voices, and the voice kept stopping in the middle of a thought because of a dash or a stray period. I built this to catch those before I spend credits on a bad take.

It runs offline on Python 3.9 or newer and has no dependencies.

## Install

```bash
pip install git+https://github.com/mdnazmulislamkhan/tts-script-lint.git
```

## Use

Take this script ([examples/script.txt](examples/script.txt)):

```
Dr. Lee found $1,200 in a library book at 2:05 AM... and nobody claimed it.
She called 911 — but the police said keep it; 45% of lost cash never goes back.
[pause] Would you keep it?! 😳
```

Check it:

```
$ tts-script-lint check examples/script.txt
1:1  abbreviation    'Dr.' -> 'Doctor'  (the period can stop the voice)
1:15  money           '$1,200' -> 'one thousand two hundred dollars'  (write money as words)
1:43  time            '2:05 AM' -> 'two oh five AM'  (write the time as words)
1:50  ellipsis        '...' -> ','  (long pause in the middle of a thought)
2:12  number          '911' -> 'nine one one'  (write the number as words)
2:15  dash            '—' -> ','  (a dash makes many voices stop)
2:45  semicolon       ';' -> '.'  (use a period or a comma)
2:47  percent         '45%' -> 'forty five percent'  (write the percent sign as a word)
3:1  stage-direction '[pause]'  (a voice may read this note out loud)
3:26  repeat          '?!' -> '?'  (one mark is enough)
3:29  emoji           '😳' -> remove  (a voice may read the emoji name)
11 issues, 46 words, about 17 seconds at 160 words per minute
```

Fix it:

```
$ tts-script-lint fix examples/script.txt
Doctor Lee found one thousand two hundred dollars in a library book at two oh five AM, and nobody claimed it.
She called nine one one, but the police said keep it. Forty five percent of lost cash never goes back.
[pause] Would you keep it?
1 left for you to decide, run: tts-script-lint check
```

`[pause]` stays because only you know whether your voice tool understands it.

### Options

| Command | What it does |
|---|---|
| `check FILE --min-seconds 60` | Fails if the script is too short. `--max-seconds` works the same way |
| `check FILE --wpm 170` | Sets the speaking speed used for the time estimate |
| `check FILE --json` | Prints JSON for scripts and AI agents |
| `fix FILE -o clean.txt` | Writes the fixed script to a file |

Use `-` as the file name to read from stdin. `check` exits with 0 when the script is clean, 1 when it found something and 2 when it could not read the file.

From Python:

```python
from tts_script_lint import check, fix

fix("He won $1,200.")  # 'He won one thousand two hundred dollars.'
```

## Limits

- English only, with American number style.
- It cannot hear your voice tool. Some tools read "$5" perfectly well, so treat the list as advice.
- Years are guessed from nearby words, so "in 1999" becomes "nineteen ninety nine" while a bare "1999" is read as a plain number.
- Tokens such as `24/7`, `COVID-19` and `2.0.1` are reported and left alone.
- The time is an estimate from the word count.

## Tests

```bash
python -m unittest
```

## License

MIT. See [LICENSE](LICENSE).
