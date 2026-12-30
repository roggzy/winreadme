# winreadme

**Find the commands in your README that break in Windows PowerShell, and get a version that works.**

Many setup guides are written on macOS or Linux. A Windows user copies the first
command, gets a red error, and gives up. `winreadme` reads your Markdown files,
points out those commands, and suggests what to write instead.

```text
README.md:4  "&&" doesn't work in Windows PowerShell 5.1  [and-operator]
  Found: python -m venv venv && source venv/bin/activate
  Try:   python -m venv venv
         venv\Scripts\Activate.ps1
  Note:  Run each command on its own line

README.md:5  "export" doesn't work in PowerShell  [export]
  Found: export API_KEY=abc
  Try:   $env:API_KEY = "abc"
```

It only reads files. It never runs the commands it finds and never changes your
documents. It works on Windows, macOS and Linux.

## Install

You need Python 3.9 or newer.

```shell
python -m pip install https://github.com/roggzy/winreadme/archive/refs/heads/main.zip
```

## Use

Check one file, or every Markdown file in a folder:

```shell
winreadme README.md
winreadme docs
```

With no file or folder, it checks the current folder. If your terminal can't find
`winreadme`, use `python -m winreadme` instead.

The exit code is `0` when everything is fine, `1` when it found problems, and `2`
when it couldn't find a file or a `--disable` name is not a rule. That lets
automated checks pass or fail on it.

### Turn off a rule

Some projects don't want every rule. For example, a project that asks for
PowerShell 7 can use `&&`.

```shell
winreadme --disable and-operator --disable sudo README.md
```

Use `--disable` once for each rule to turn off. The names are the ones in the
table below, and in `winreadme --list-rules`. An unknown name prints an error
and exits with code `2`.

### Read the results in a script

```shell
winreadme --format json README.md
```

This prints a JSON array with one object per problem and no summary. Each object
has `path`, `line`, `rule_id`, `message`, `found`, `suggestion` and `note`.
If there are no problems, the output is `[]`. The exit codes stay the same.

### Run it on every pull request

Save this as `.github/workflows/winreadme.yml`:

```yaml
name: Windows docs
on: [push, pull_request]
permissions:
  contents: read
jobs:
  winreadme:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - uses: actions/setup-python@v6
        with:
          python-version: "3.13"
      - run: python -m pip install https://github.com/roggzy/winreadme/archive/refs/heads/main.zip
      - run: winreadme .
```

## What it finds

| Rule | Example | Use in PowerShell |
|---|---|---|
| `activate-venv` | `source venv/bin/activate` | `venv\Scripts\Activate.ps1` |
| `and-operator` | `npm install && npm start` | One command per line |
| `chmod-execute` | `chmod +x run.sh` | Not needed |
| `dev-null` | `npm test 2>/dev/null` | `npm test 2>$null` |
| `export` | `export KEY=abc` | `$env:KEY = "abc"` |
| `inline-variable` | `PORT=3000 npm start` | `$env:PORT = "3000"`, then `npm start` |
| `line-continuation` | A line ending in `\` | One long line |
| `mkdir-several` | `mkdir -p logs data` | `mkdir logs, data` |
| `rm-force` | `rm -rf dist` | `Remove-Item -Recurse -Force dist` |
| `sudo` | `sudo npm install -g app` | PowerShell opened as administrator |
| `touch` | `touch .env` | `New-Item -ItemType File .env` |

The target is Windows PowerShell 5.1, because it comes with Windows. The newer
PowerShell 7 has to be installed separately. It accepts `&&`, but most of the other
problems are the same.

## When it stays quiet

- **Sections for macOS or Linux.** It looks at headings, the line before a code
  block, and comments inside it.
- **Commands that already have a Windows version** in the same section.
- **Linux and macOS package managers**, such as `apt` and `brew`.
- **Code that isn't a shell example**, and ordinary sentences.

To hide a report, put a comment right before the code block. Readers won't see it:

```markdown
<!-- winreadme: ignore -->
<!-- winreadme: ignore export, touch -->
```

The first one ignores every rule for that block. The second ignores only the rules
you name.

## Limits

- It reads fenced code blocks (the ones between ` ``` ` marks) in Markdown files. It
  doesn't read other formats yet.
- It knows ten common problems, not all of them. A clean report doesn't promise that
  every command works on Windows.
- Suggestions are a starting point. Try them before you publish them.

## Help out

Adding a rule takes one short file and one test, so it makes a good first
contribution. You don't need a Windows PC: the tests also run on Windows when you
open a pull request. Start with [CONTRIBUTING.md](CONTRIBUTING.md) or the
[good first issues](https://github.com/roggzy/winreadme/labels/good%20first%20issue).

Did it miss something, or flag a command that works?
[Open an issue](https://github.com/roggzy/winreadme/issues) with the command.

## License

[MIT](LICENSE)
