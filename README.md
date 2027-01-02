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

Check one file, or every Markdown and MDX file in a folder:

```shell
winreadme README.md
winreadme docs
```

With no file or folder, it checks the current folder. If your terminal can't find
`winreadme`, use `python -m winreadme` instead.

Skip a file or a folder with `--exclude`. Use the option more than once to skip
several paths. `docs/old` and `docs\old` both name the same folder.

```shell
winreadme . --exclude CHANGELOG.md --exclude docs/old
```

Use `-` to check text that another command sends, such as a file you haven't saved
yet. Reports then show `<stdin>` instead of a file name.

```shell
Get-Content README.md | winreadme -
```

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

List every rule and its short explanation:

```shell
winreadme --list-rules
```

```text
activate-venv       Python virtual environments are activated differently on Windows
and-operator        "&&" doesn't work in Windows PowerShell 5.1
backticks           PowerShell doesn't run a command inside backticks
basename-dirname    PowerShell has no "basename" or "dirname" command
chmod-execute       Windows has no "chmod" command
cp-several          PowerShell needs commas between several files
curl                In Windows PowerShell, "curl" is not the real curl command
dev-null            Windows PowerShell treats /dev/null as a file path
echo-to-file        Windows PowerShell saves "echo ... >" as UTF-16, which many programs can't read
export              "export" doesn't work in PowerShell
git-brace           PowerShell changes an unquoted name such as "stash@{0}"
git-diff-redirect   Windows PowerShell saves "git diff >" as UTF-16, so "git apply" rejects the patch
if-block            PowerShell doesn't understand "if [ ... ]; then"
inline-code-quotes  PowerShell 5.1 removes the double quotes from python -c and node -e code
inline-variable     PowerShell can't set a variable in front of a command
input-redirect      "<" doesn't read a file in Windows PowerShell 5.1
json-quotes         Windows PowerShell removes the double quotes from JSON before the program gets it
line-continuation   PowerShell doesn't continue lines with "\"
mkdir-braces        PowerShell doesn't expand "{a,b}" in a path
mkdir-several       PowerShell needs commas between several folders
open                PowerShell has no "open" or "xdg-open" command
or-operator         "||" doesn't work in Windows PowerShell 5.1
pwd-volume          PowerShell needs quotes and braces around the current folder here
realpath            PowerShell has no "realpath" or "readlink" command
rm-force            PowerShell's "rm" doesn't understand "-rf" or "-f"
set-variable        PowerShell reads "NAME=value" as the name of a command
shell-script        Windows can't run a .sh script by itself
sudo                "sudo" is missing or turned off on most Windows PCs
tilde-path          Programs on Windows get "~/" as it is, and most can't read it
touch               PowerShell has no "touch" command
trailing-ampersand  "&" to run a command in the background doesn't work in Windows PowerShell 5.1
unset               PowerShell has no "unset" command
wildcard            PowerShell passes "*" on to a program instead of a list of files
```

These names are the ones to use in an ignore comment.

### Read the results in a script

```shell
winreadme --format json README.md
```

This prints a JSON array with one object per problem and no summary. Each object
has `path`, `line`, `rule_id`, `message`, `found`, `suggestion` and `note`.
If there are no problems, the output is `[]`. The exit codes stay the same.

In your own GitHub workflow, use `--format github` to show each problem as a warning
next to its line in the pull request.

### Run it on every pull request

Save this as `.github/workflows/winreadme.yml`. The action works on Ubuntu and Windows. `paths` is optional and defaults to the whole repository.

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
      - uses: roggzy/winreadme@v0.1.0
        with:
          paths: README.md docs
```

### Run it before each commit

[pre-commit](https://pre-commit.com) can run the check on Markdown files. Add this
to `.pre-commit-config.yaml`:

```yaml
repos:
  - repo: https://github.com/roggzy/winreadme
    rev: v0.1.0
    hooks:
      - id: winreadme
```

Then run `pre-commit install`. After that, each commit checks the Markdown files
that changed.

## What it finds

| Rule | Example | Use in PowerShell |
|---|---|---|
| `activate-venv` | `source venv/bin/activate` | `venv\Scripts\Activate.ps1` |
| `and-operator` | `npm install && npm start` | One command per line |
| `backticks` | ``echo `whoami` `` | `echo $(whoami)` |
| `basename-dirname` | `basename docs/guide.md` | `Split-Path -Leaf docs/guide.md` |
| `chmod-execute` | `chmod +x run.sh` | Not needed |
| `cp-several` | `cp a.txt b.txt backup` | `Copy-Item a.txt, b.txt backup` |
| `curl` | `curl -fsSL https://example.com/file` | `curl.exe -fsSL https://example.com/file` |
| `dev-null` | `npm test 2>/dev/null` | `npm test 2>$null` |
| `echo-to-file` | `echo "PORT=3000" > .env` | `Set-Content .env "PORT=3000"` |
| `export` | `export KEY=abc` | `$env:KEY = "abc"` |
| `git-brace` | `git stash pop stash@{0}` | `git stash pop "stash@{0}"` |
| `git-diff-redirect` | `git diff > fix.patch` | `git diff --output=fix.patch` |
| `if-block` | `if [ -f .env ]; then npm start; fi` | `if (Test-Path .env) { npm start }` |
| `inline-code-quotes` | `python -c 'print("hi")'` | `python -c "print('hi')"` |
| `inline-variable` | `PORT=3000 npm start` | `$env:PORT = "3000"`, then `npm start` |
| `input-redirect` | `mysql app < schema.sql` | `Get-Content schema.sql \| mysql app` |
| `json-quotes` | `curl.exe -d '{"a":1}' localhost` | `curl.exe -d '{\"a\":1}' localhost` |
| `line-continuation` | A line ending in `\` | One long line |
| `mkdir-braces` | `mkdir -p src/{api,web}` | `mkdir src/api, src/web` |
| `mkdir-several` | `mkdir -p logs data` | `mkdir logs, data` |
| `open` | `open http://localhost:3000` | `Start-Process http://localhost:3000` |
| `or-operator` | `npm test \|\| echo failed` | `npm test`, then `if (-not $?) { echo failed }` |
| `pwd-volume` | `docker run -v $PWD:/app node` | `docker run -v "${PWD}:/app" node` |
| `realpath` | `realpath notes.txt` | `(Resolve-Path notes.txt).Path` |
| `rm-force` | `rm -rf dist` | `Remove-Item -Recurse -Force dist` |
| `set-variable` | `VERSION=1.2.3` | `$env:VERSION = "1.2.3"` |
| `shell-script` | `./install.sh` | Use Git Bash or WSL |
| `sudo` | `sudo npm install -g app` | PowerShell opened as administrator |
| `tilde-path` | `python ~/tools/setup.py` | `python $HOME/tools/setup.py` |
| `touch` | `touch .env` | `New-Item -ItemType File .env` |
| `trailing-ampersand` | `npm start &` | Open a second window |
| `unset` | `unset API_KEY` | `Remove-Item Env:API_KEY` |
| `wildcard` | `python check.py *.txt` | `python check.py (Get-ChildItem *.txt -Name)` |

The target is Windows PowerShell 5.1, because it comes with Windows. The newer
PowerShell 7 has to be installed separately. It accepts `&&`, but most of the other
problems are the same.

## When it stays quiet

- **Sections for macOS or Linux.** It looks at headings, the line before a code
  block, and comments inside it.
- **Commands that already have a Windows version** in the same section.
- **Linux and macOS package managers**, such as `apt` and `brew`.
- **Code that isn't a shell example**, and ordinary sentences.

To hide a report, put a comment right before the code block. Readers won't see it.
Markdown files use `<!-- -->`. MDX files use `{/* */}`. The names come from
`winreadme --list-rules`:

```markdown
<!-- winreadme: ignore -->
<!-- winreadme: ignore export, touch -->
{/* winreadme: ignore */}
{/* winreadme: ignore export, touch */}
```

The comments without rule names ignore every rule for that block. The others
ignore only the rules you name.

## Limits

- It reads fenced code blocks (the ones between triple-backtick marks) and HTML `<pre>`
  blocks in Markdown and MDX files. It doesn't read other formats yet.
- It knows some common problems, not all of them. A clean report doesn't promise that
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
