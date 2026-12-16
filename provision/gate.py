"""Every command, change and question goes through these functions.

In a dry run, audit() stops whatever does not."""

import os
import shlex
import stat
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path

from options import args
from paths import DOTFILES

QUERIES = (  # all that query() may run: these change nothing
    ("git", "ls-files"),
    ("gt", "auth", "status"),
    ("id", "-nG"),
    ("pacman", "-Qq"),
    ("pacman", "-Qqd"),
    ("pacman", "-Qqet"),
    ("pacman", "-Qqtt"),
    ("pacman", "-T"),
    ("pacman-conf", "IgnorePkg"),
    ("ssh-keygen", "-l"),
    ("systemctl", "is-active"),
    ("systemctl", "is-enabled"),
    ("systemctl", "--user", "is-active"),
    ("systemctl", "--user", "is-enabled"),
)

done: list[str] = []
skipped: list[str] = []
warned: list[str] = []
failed: list[str] = []


def key_fingerprint(public_key: str) -> str | None:
    """Let OpenSSH validate one public key, without putting it in argv or logs."""
    result = subprocess.run(
        ("ssh-keygen", "-l", "-f", "-"),
        input=public_key + "\n", capture_output=True, text=True, check=False,
    )
    if result.returncode == 255:  # invalid public key
        return None
    result.check_returncode()
    return result.stdout.split()[1]


def is_query(cmd) -> bool:
    return any(tuple(cmd[: len(allowed)]) == allowed for allowed in QUERIES)


def audit(event: str, info: tuple) -> None:
    """Audit hook for dry runs: refuse whatever could change something."""
    if event == "open":
        # subprocess wraps a pipe descriptor for ssh-keygen's standard input.
        if isinstance(info[0], int) and stat.S_ISFIFO(os.fstat(info[0]).st_mode):
            return
        refuse = info[2] & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC)
    elif event == "subprocess.Popen":
        refuse = not is_query(info[1])
    elif event in ("os.listdir", "os.scandir", "os.walk"):
        refuse = False
    else:
        refuse = event.startswith(("os.", "shutil.", "socket.", "builtins.input"))
    if refuse:
        raise RuntimeError(f"a dry run must not do this: {event} {info}")


def query(*cmd: str, cwd: Path = DOTFILES) -> str:
    """Output of a command that only reads."""
    assert is_query(cmd), cmd
    result = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, check=False)
    if result.stderr:
        print(result.stderr, end="", file=sys.stderr)
    code, output = result.returncode, result.stdout.strip()
    if cmd[:2] == ("pacman", "-T") and code == 127:
        missing = set(output.split())
        if missing and missing <= set(cmd[2:]):
            return result.stdout  # unsatisfied dependencies
    filtered = cmd in (("pacman", "-Qqd"), ("pacman", "-Qqet"), ("pacman", "-Qqtt"))
    if filtered and code == 1 and not output and not result.stderr:
        return ""  # no packages matched the filter
    if cmd[0] == "systemctl" and (cmd[-2], code, output) in {
        ("is-enabled", 1, "disabled"),
        ("is-enabled", 4, "not-found"),
        ("is-active", 3, "inactive"),
        ("is-active", 3, "failed"),
    }:
        return output
    if cmd == ("gt", "auth", "status") and code == 1:
        return ""  # setup_common warns about missing login
    result.check_returncode()
    return result.stdout


def read_as_root(*cmd: str) -> str | None:
    """The same with sudo, which a dry run doesn't use."""
    assert cmd[0] in ("cat", "grep", "lsinitrd"), cmd
    if args.dry_run:
        print("! not read, as it needs sudo:", shlex.join(cmd))
        return None
    result = subprocess.run(
        ("sudo", *cmd),
        stdout=subprocess.PIPE,
        text=True,
        errors="replace",
        check=True,
    )
    return result.stdout


def run(*cmd: str | Path, text: str | None = None) -> bool:
    """Run a command that changes something, with text as its input."""
    output = None if text is None else subprocess.DEVNULL
    line = shlex.join(map(str, cmd))
    return do(
        line, subprocess.run, cmd, input=text, stdout=output, text=True, check=True
    )


def do(what: str, change: Callable, *params, **options) -> bool:
    """Show a change, and make it unless this is a dry run."""
    print("+", what, flush=True)
    if args.dry_run:
        done.append(what)
        return True
    try:
        change(*params, **options)
    except (OSError, subprocess.SubprocessError) as err:
        print("!", err)
        failed.append(what)
        return False
    done.append(what)
    return True


def warn(text: str) -> None:
    print("!", text)
    if text not in warned:
        warned.append(text)


def confirm(question: str) -> bool:
    if args.dry_run:
        print("? would ask:", question)
        return True
    yes = input(f"{question} (y/N) ").strip().lower() in ("y", "yes")
    if not yes:
        skipped.append(question)
    return yes


def choose(question: str, options: dict[str, str]) -> list[str]:
    """Some of the options (name: description), by name or number."""
    for number, (name, description) in enumerate(options.items(), 1):
        print(f"  {number}. {name}: {description}")
    if args.dry_run:
        print("? would ask:", question)
        return list(options)
    answer = input(f"{question} (names, numbers or all; default none) ").split()
    if answer == ["all"]:
        return list(options)
    chosen = [n for i, n in enumerate(options, 1) if n in answer or str(i) in answer]
    skipped.extend(f"{question} {name}" for name in options if name not in chosen)
    return chosen
