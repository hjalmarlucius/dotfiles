"""The tables in hosts.toml."""

import tomllib
from pathlib import Path

TABLES = tomllib.loads(Path(__file__).with_name("hosts.toml").read_text())
SHARED: list[str] = TABLES["shared"]
HOSTS: dict[str, list[str]] = TABLES["hosts"]
PACKAGES: dict[str, list[str]] = TABLES["packages"]
PINS: dict[str, list[str]] = TABLES["pins"]
UNITS: dict[str, str] = TABLES["units"]
CLEANUP: dict[str, str] = TABLES["cleanup"]


def validate_groups() -> None:
    assigned = set(SHARED).union(*HOSTS.values())
    if unknown := assigned - PACKAGES.keys():
        raise ValueError(f"unknown package groups: {sorted(unknown)}")
    if unused := PACKAGES.keys() - assigned:
        raise ValueError(f"unassigned package groups: {sorted(unused)}")


validate_groups()


def groups_for(host: str) -> list[str]:
    selected = set(SHARED).union(HOSTS[host])
    return [group for group in PACKAGES if group in selected]


def packages_for(host: str) -> set[str]:
    return {package for group in groups_for(host) for package in PACKAGES[group]}
