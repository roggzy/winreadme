# Contributing

Thanks for helping! First-time contributors are welcome, and questions are fine.

## Pick something

Look at the [good first issues](https://github.com/roggzy/winreadme/labels/good%20first%20issue).
Leave a comment before you start, so that two people don't do the same work. For an
idea without an issue, please open one first.

## Set up

You need Python 3.9 or newer. Fork the repository, clone your fork, and open a
terminal in its folder.

On Windows:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
python -m pytest
```

If Windows blocks the second line, run
`Set-ExecutionPolicy -Scope Process RemoteSigned` and try again. It only affects
the window you have open.

On macOS or Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
python -m pytest
```

## Add a rule

1. **Add a file in `src/winreadme/rules/`.** It is picked up by itself, with nothing
   to register. [`touch.py`](src/winreadme/rules/touch.py) is a short one to copy.
2. **Write a `check` function.** It gets one command and yields a `Match` for each
   problem. `command.segments` gives you the separate parts of `a && b` or `a | b`,
   and `split_words` splits one part into words.
3. **Say it in plain English.** The `Rule` message is one sentence about what goes wrong.
   The `suggestion` holds only commands that work in Windows PowerShell 5.1.
   Use `note` for advice and `skip=True` when a step isn't needed on Windows.
   Explain why the step can be left out in the `note`.
4. **Add a test in `tests/rules/`.** Include commands that should be flagged, and
   similar ones that should *not* be.
5. **Prove it, if it's safe to run.** Add a line to `tests/test_real_powershell.py`.
   It checks that the original fails and the suggestion works. It is skipped on macOS
   and Linux, but runs on Windows when you open a pull request.
6. **Add the rule to the table** in `README.md`.

False alarms are worse than missed problems. When you aren't sure, stay quiet.

## Send it

- Keep each pull request to one change.
- Check that `python -m pytest` passes.
- Say what you changed and why. If it's for an issue, write `Fixes #12` with its
  number.

## Where things are

| File | What it does |
|---|---|
| `markdown.py` | Finds code blocks, and the text around them |
| `labels.py` | Works out which system a heading or sentence is about |
| `shell.py` | Splits a code block into commands |
| `checker.py` | Decides what to check, and runs the rules |
| `powershell.py` | Helps rules write PowerShell |
| `cli.py` | The `winreadme` command |

Please be kind and patient with each other. Insults and harassment aren't welcome.
