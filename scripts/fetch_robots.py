#!/usr/bin/env python3
"""Fetch pinned Panda and G1 models. Meshes are not stored in git.

Panda MJCF: MuJoCo Menagerie, Apache-2.0.
Panda URDF: example-robot-data panda_description.
G1 MJCF: MuJoCo Menagerie unitree_g1.
G1 URDF: unitree_ros g1_description, BSD-3-Clause.

Each archive is checked against a SHA-256 pin before extraction.
"""

from __future__ import annotations

import hashlib
import shutil
import sys
import tarfile
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "robots" / ".cache"

ARCHIVES = {
    "menagerie": {
        "url": (
            "https://codeload.github.com/google-deepmind/mujoco_menagerie/"
            "tar.gz/75baad4273c9baa79bbafd158a96098831a96b3a"
        ),
        "sha256": "a06bf2ce0ec23e4039ce3fbc1c7e26ff71e6ad24f0e02ecfdbef5f23170724c1",
        "prefix": "mujoco_menagerie-75baad4273c9baa79bbafd158a96098831a96b3a",
    },
    "example_robot_data": {
        "url": (
            "https://codeload.github.com/Gepetto/example-robot-data/"
            "tar.gz/d0d9098d752014aec3725b07766962acf06c5418"
        ),
        "sha256": "ff76ce653b6ae14f6a6de1760880a04054e3b87534b478fbe8305377e3b3b9ec",
        "prefix": "example-robot-data-d0d9098d752014aec3725b07766962acf06c5418",
    },
    "unitree_ros": {
        "url": (
            "https://codeload.github.com/unitreerobotics/unitree_ros/"
            "tar.gz/267182b8521c8d6a631bab1fe63836873237a525"
        ),
        "sha256": "19f07cec4b0c29621b77cf685264aa599ac283dfa344a811fc66f4802c684f07",
        "prefix": "unitree_ros-267182b8521c8d6a631bab1fe63836873237a525",
    },
}

PANDA_PACKAGE_PREFIX = "package://example-robot-data/robots/panda_description/"


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _download(name: str) -> Path:
    spec = ARCHIVES[name]
    CACHE.mkdir(parents=True, exist_ok=True)
    dest = CACHE / f"{name}.tar.gz"
    if dest.is_file() and _sha256(dest) == spec["sha256"]:
        return dest
    print(f"downloading {name}", flush=True)
    urllib.request.urlretrieve(spec["url"], dest)
    got = _sha256(dest)
    if got != spec["sha256"]:
        dest.unlink(missing_ok=True)
        raise SystemExit(f"{name} SHA-256 mismatch: {got}")
    return dest


def _extract_members(archive: Path, prefixes: list[str], dest: Path) -> None:
    """Extract only the listed archive prefixes."""

    if dest.exists():
        shutil.rmtree(dest)
    dest.mkdir(parents=True)
    with tarfile.open(archive, "r:gz") as tar:
        for member in tar.getmembers():
            if any(
                member.name == prefix or member.name.startswith(prefix + "/")
                for prefix in prefixes
            ):
                tar.extract(member, dest, filter="data")


def _copy_tree(src: Path, dst: Path) -> None:
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(src, dst)


def _rewrite_panda_urdf(path: Path) -> None:
    text = path.read_text()
    path.write_text(text.replace(PANDA_PACKAGE_PREFIX, ""))


def fetch() -> None:
    menagerie = _download("menagerie")
    example = _download("example_robot_data")
    unitree = _download("unitree_ros")

    staging = CACHE / "extract"
    if staging.exists():
        shutil.rmtree(staging)
    staging.mkdir()

    menagerie_prefix = ARCHIVES["menagerie"]["prefix"]
    example_prefix = ARCHIVES["example_robot_data"]["prefix"]
    unitree_prefix = ARCHIVES["unitree_ros"]["prefix"]
    _extract_members(
        menagerie,
        [
            f"{menagerie_prefix}/franka_emika_panda",
            f"{menagerie_prefix}/unitree_g1",
        ],
        staging / "menagerie",
    )
    _extract_members(
        example,
        [f"{example_prefix}/robots/panda_description"],
        staging / "example",
    )
    _extract_members(
        unitree,
        [
            f"{unitree_prefix}/robots/g1_description",
            f"{unitree_prefix}/LICENSE",
        ],
        staging / "unitree",
    )

    menagerie_root = staging / "menagerie" / ARCHIVES["menagerie"]["prefix"]
    example_root = staging / "example" / ARCHIVES["example_robot_data"]["prefix"]
    unitree_root = staging / "unitree" / ARCHIVES["unitree_ros"]["prefix"]

    panda_mjcf = ROOT / "robots" / "panda" / "mjcf"
    panda_urdf = ROOT / "robots" / "panda" / "urdf"
    g1_mjcf = ROOT / "robots" / "g1" / "mjcf"
    g1_urdf = ROOT / "robots" / "g1" / "urdf"

    _copy_tree(menagerie_root / "franka_emika_panda", panda_mjcf)
    license_src = panda_mjcf / "LICENSE"
    if license_src.is_file():
        license_src.replace(panda_mjcf / "LICENSE.menagerie")

    panda_desc = example_root / "robots" / "panda_description"
    if panda_urdf.exists():
        shutil.rmtree(panda_urdf)
    panda_urdf.mkdir(parents=True)
    shutil.copy2(panda_desc / "urdf" / "panda.urdf", panda_urdf / "panda.urdf")
    _copy_tree(panda_desc / "meshes", panda_urdf / "meshes")
    shutil.copy2(panda_desc / "LICENSE", panda_urdf / "LICENSE")
    _rewrite_panda_urdf(panda_urdf / "panda.urdf")

    _copy_tree(menagerie_root / "unitree_g1", g1_mjcf)

    g1_desc = unitree_root / "robots" / "g1_description"
    if g1_urdf.exists():
        shutil.rmtree(g1_urdf)
    g1_urdf.mkdir(parents=True)
    shutil.copy2(
        g1_desc / "g1_29dof_rev_1_0.urdf", g1_urdf / "g1_29dof_rev_1_0.urdf"
    )
    _copy_tree(g1_desc / "meshes", g1_urdf / "meshes")
    license_src = unitree_root / "LICENSE"
    if license_src.is_file():
        shutil.copy2(license_src, g1_urdf / "LICENSE")

    required = [
        panda_mjcf / "panda.xml",
        panda_urdf / "panda.urdf",
        g1_mjcf / "g1.xml",
        g1_urdf / "g1_29dof_rev_1_0.urdf",
    ]
    missing = [str(path) for path in required if not path.is_file()]
    if missing:
        raise SystemExit("fetch incomplete: " + ", ".join(missing))
    shutil.rmtree(staging, ignore_errors=True)
    for archive in (menagerie, example, unitree):
        archive.unlink(missing_ok=True)
    print("fetched panda and g1 models", flush=True)
    from fetch_morphology import fetch_morphology

    fetch_morphology()


def main() -> int:
    fetch()
    return 0


if __name__ == "__main__":
    sys.exit(main())
