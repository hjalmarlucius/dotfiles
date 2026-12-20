"""Units and the other steps after the packages."""

import os
import pwd
import shutil

import gate
from copies import copy_system_files
from links import delete, into_checkout, may_delete
from paths import CFG, CUSTOM, DOTFILES, HOME
from tables import UNITS

GITEA = "git.hjarl.com"
FONT_URL = "https://raw.githubusercontent.com/SUNET/static_sunet_se/refs/heads/master/fonts/Akkurat-Mono.otf"


def enable(unit: str, sudo: tuple[str, ...] = ("sudo",), *options: str) -> None:
    enabled = gate.query("systemctl", *options, "is-enabled", unit).strip()
    if enabled == "disabled":
        gate.run(*sudo, "systemctl", *options, "enable", "--now", unit)
    elif enabled in ("enabled", "enabled-runtime"):
        active = gate.query("systemctl", *options, "is-active", unit).strip()
        if active in ("inactive", "failed"):
            gate.run(*sudo, "systemctl", *options, "start", unit)
        elif active not in ("active", "activating", "reloading"):
            gate.failed.append(f"{unit}: unexpected active state {active!r}")
    else:
        gate.failed.append(f"{unit}: cannot enable from state {enabled!r}")


def setup_common() -> None:
    font = HOME / ".local/share/fonts/Akkurat-Mono.otf"
    if not font.exists():
        options = ("--fail", "--location", "--create-dirs", "--remove-on-error")
        gate.run("curl", *options, "--output", font, FONT_URL)
    if pwd.getpwuid(os.getuid()).pw_shell != "/usr/bin/zsh":
        gate.run("chsh", "-s", "/usr/bin/zsh")
    tpm = CFG / "tmux/plugins/tpm"
    if not tpm.exists():
        gate.run("git", "clone", "https://github.com/tmux-plugins/tpm", tpm)
    setup_yazi()
    for folder in (HOME / "Downloads", HOME / "Calendars", HOME / "Contacts"):
        if not folder.is_dir():
            gate.do(f"make folder {folder}", folder.mkdir)
    waybar = CFG / "waybar/config"  # EndeavourOS's; hides our config.jsonc
    if os.path.lexists(waybar) and may_delete(waybar):
        delete(waybar)
    enable("vdirsyncer.timer", (), "--user")
    if shutil.which("gt") and GITEA not in gate.query("gt", "auth", "status"):
        gate.warn(f"no Gitea login: gt auth login --host {GITEA}")


def setup_yazi() -> None:
    """Install the plugins in CONFIG/yazi/package.toml, in a folder of their own:
    older versions linked it to the checkout."""
    plugins, old = CFG / "yazi/plugins", DOTFILES / "CONFIG/yazi/plugins"
    linked = into_checkout(plugins)
    if linked and not gate.do(f"remove the folder link {plugins}", plugins.unlink):
        return
    if not gate.run("ya", "pkg", "install") and linked and not plugins.exists():
        gate.do(f"link {plugins} -> {old} again", plugins.symlink_to, old)


def setup_antigravity() -> None:
    """agy rewrites its settings. Give it a private copy on first use."""
    settings = HOME / ".gemini/antigravity-cli/settings.json"
    if os.path.lexists(settings):
        return
    if gate.do(
        f"create settings directory {settings.parent}",
        settings.parent.mkdir,
        mode=0o700,
        parents=True,
        exist_ok=True,
    ):
        gate.run(
            "sh",
            "-c",
            'umask 077 && cp --update=none -- "$1" "$2"',
            "sh",
            DOTFILES / "provision/antigravity-settings.json",
            settings,
        )


def join_group(group: str) -> None:
    user = pwd.getpwuid(os.getuid()).pw_name
    if group not in gate.query("id", "-nG", user).split():
        gate.run("sudo", "usermod", "-aG", group, user)


def setup_virtwin() -> None:
    join_group("libvirt")
    if not os.path.exists("/sys/class/net/virbr0"):
        gate.run("sudo", "virsh", "net-start", "default")
    if not os.path.lexists("/etc/libvirt/qemu/networks/autostart/default.xml"):
        gate.run("sudo", "virsh", "net-autostart", "default")


def set_up(groups: list[str]) -> None:
    if "sway" in groups:
        copy_system_files(DOTFILES / "shared/ROOT")
    copy_system_files(CUSTOM / "ROOT")
    if "k8s" in groups:
        copy_system_files(DOTFILES / "ROOT")
    for unit, group in UNITS.items():
        if group in groups:
            enable(unit)
    setup_common()
    if "editors" in groups:
        gate.run(
            "nvim",
            "--headless",
            "-i",
            "NONE",
            "-u",
            DOTFILES / "CONFIG/nvim/init.lua",
            "-l",
            DOTFILES / "provision/nvim_tools.lua",
        )
    if "agents" in groups:
        setup_antigravity()
    if "docker" in groups:
        join_group("docker")
    if "virtwin" in groups:
        setup_virtwin()
