"""Tests for the pre-commit hook manifest (.pre-commit-hooks.yaml)."""
from __future__ import annotations

import shlex
import tomllib
from pathlib import Path

from ornito.cli import main as cli_main

ROOT = Path(__file__).resolve().parent.parent


def _load_hooks() -> list[dict[str, str]]:
    """Parse the flat `- key: value` list used by .pre-commit-hooks.yaml without a YAML dependency."""
    hooks: list[dict[str, str]] = []
    for line in (ROOT / ".pre-commit-hooks.yaml").read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if line.startswith("- "):
            hooks.append({})
            line = line[2:]
        key, _, value = line.strip().partition(":")
        hooks[-1][key.strip()] = value.strip().strip("\"'")
    return hooks


def test_pre_commit_hook_manifest_exposes_ornito_audit():
    hooks = _load_hooks()
    assert [hook["id"] for hook in hooks] == ["ornito-audit"]

    hook = hooks[0]
    assert {"id", "name", "entry", "language"} <= hook.keys()
    assert hook["language"] == "python"
    # `ornito audit` takes one target from `args`, not the staged file names.
    assert hook["pass_filenames"] == "false"

    scripts = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]["scripts"]
    entry = shlex.split(hook["entry"])
    assert entry[0] in scripts
    assert scripts[entry[0]] == "ornito.cli:main"
    assert entry[1] == "audit"


def test_pre_commit_hook_entry_runs_as_a_gate(capsys):
    entry = shlex.split(_load_hooks()[0]["entry"])
    sample = ROOT / "examples" / "sample_product.html"

    # pre-commit appends the user's `args` to the entry.
    assert cli_main(entry[1:] + [str(sample)]) == 0
    assert "Score:" in capsys.readouterr().out
    assert cli_main(entry[1:] + [str(sample), "--fail-under", "101"]) == 2
    capsys.readouterr()
