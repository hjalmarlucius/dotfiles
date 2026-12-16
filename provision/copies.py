"""Files that are copied instead of linked."""

import os
import stat
from pathlib import Path

import gate
from links import may_replace, same, tracked
from options import args
from unlock import CRYPT_CONF


def copy_system_files(source: Path) -> None:
    """Copy to / with sudo, with the file modes of the checkout."""
    units = False
    for rel in tracked(source):
        src, tgt = source / rel, Path("/") / rel
        if rel == CRYPT_CONF:  # see check_unlock()
            continue
        mode = src.stat().st_mode & 0o777
        if same(src, tgt):
            current = stat.S_IMODE(tgt.stat().st_mode)
            if current == mode:
                continue
            may = args.overwrite or gate.confirm(
                f"change permissions on {tgt} from {current:o} to {mode:o}?"
            )
        elif os.path.lexists(tgt):
            may = may_replace(src, tgt)
        else:
            may = args.overwrite or gate.confirm(f"install {tgt}?")
        if may:
            gate.run("sudo", "install", "-D", "-m", f"{mode:o}", src, tgt)
            units |= rel.is_relative_to("etc/systemd/system")
    if units:
        gate.run("sudo", "systemctl", "daemon-reload")

