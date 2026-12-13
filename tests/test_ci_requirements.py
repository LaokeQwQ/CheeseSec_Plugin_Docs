from __future__ import annotations

import re
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PIN_RE = re.compile(r"^([A-Za-z0-9][A-Za-z0-9._-]*)==([A-Za-z0-9][A-Za-z0-9._+-]*)$")
HASH_RE = re.compile(r"^--hash=sha256:([0-9a-f]{64})$")


def _normalize_name(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


def _parse_plain_requirements(path: Path) -> dict[str, str]:
    pins: dict[str, str] = {}
    for lineno, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        match = PIN_RE.fullmatch(line)
        if not match:
            raise AssertionError(f"{path.name}:{lineno}: expected exact name==version pin, got {line!r}")
        name = _normalize_name(match.group(1))
        if name in pins:
            raise AssertionError(f"{path.name}:{lineno}: duplicate requirement {name!r}")
        pins[name] = match.group(2)
    return pins


def _parse_hashed_requirements(path: Path) -> tuple[list[str], dict[str, tuple[str, list[str]]]]:
    options: list[str] = []
    entries: dict[str, tuple[str, list[str]]] = {}
    for lineno, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("--"):
            options.append(line)
            continue
        tokens = line.split()
        match = PIN_RE.fullmatch(tokens[0])
        if not match:
            raise AssertionError(f"{path.name}:{lineno}: expected exact name==version pin, got {tokens[0]!r}")
        name = _normalize_name(match.group(1))
        if name in entries:
            raise AssertionError(f"{path.name}:{lineno}: duplicate requirement {name!r}")
        hashes: list[str] = []
        for token in tokens[1:]:
            hash_match = HASH_RE.fullmatch(token)
            if not hash_match:
                raise AssertionError(f"{path.name}:{lineno}: invalid hash token {token!r}")
            hashes.append(hash_match.group(1))
        if not hashes:
            raise AssertionError(f"{path.name}:{lineno}: missing --hash entries for {name!r}")
        entries[name] = (match.group(2), hashes)
    return options, entries


class CIRequirementsTests(unittest.TestCase):
    """Ensure local and Linux CI requirement manifests stay aligned and hash-locked."""

    def test_local_and_linux_requirements_stay_aligned_and_hashed(self) -> None:
        local_pins = _parse_plain_requirements(ROOT / "requirements-ci.txt")
        options, linux_entries = _parse_hashed_requirements(ROOT / "requirements-ci-linux.txt")

        self.assertIn("--only-binary=:all:", options)
        linux_pins = {name: version for name, (version, _hashes) in linux_entries.items()}
        self.assertEqual(local_pins, linux_pins)

        # referencing<->Python 3.12 requires typing-extensions; keep it pinned in both files.
        self.assertIn("typing-extensions", local_pins)
        self.assertIn("jsonschema", local_pins)

        for name, (_version, hashes) in linux_entries.items():
            self.assertEqual(len(hashes), len(set(hashes)), f"{name}: duplicate sha256 hash")
            self.assertEqual(hashes, sorted(hashes), f"{name}: sha256 hashes must stay sorted")
            self.assertGreaterEqual(
                len(hashes),
                2,
                f"{name}: expected at least wheel and sdist sha256 hashes in requirements-ci-linux.txt",
            )


if __name__ == "__main__":
    unittest.main()
