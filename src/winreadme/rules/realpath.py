"""realpath file and readlink -f file"""

from ..powershell import as_list
from ..shell import split_words
from . import Match, Rule

NOTE = (
    "PowerShell has no direct match for these options; "
    "(Resolve-Path file).Path covers the plain case"
)


def check(command):
    for segment in command.segments:
        words = split_words(segment)
        if not words or words[0] not in ("realpath", "readlink"):
            continue
        name, args = words[0], words[1:]
        if not args:
            continue
        if name == "readlink":
            if args[0] not in ("-f", "--canonicalize"):
                yield Match(segment, note=NOTE)
                continue
            args = args[1:]
        if args[:1] == ["--"]:
            args = args[1:]
        if not args:
            continue
        if any(arg.startswith("-") for arg in args):
            yield Match(segment, note=NOTE)
        elif any(any(ch in arg for ch in "*?[") for arg in args):
            # Resolve-Path treats these as wildcards and can match several
            # files, so it is not the same as one plain path.
            yield Match(
                segment,
                note="Resolve-Path treats * ? [ as wildcards and can match "
                "several files, so there is no direct match for a pattern",
            )
        else:
            yield Match(segment, f"(Resolve-Path {as_list(args)}).Path")


RULE = Rule("realpath", 'PowerShell has no "realpath" or "readlink" command', check)
