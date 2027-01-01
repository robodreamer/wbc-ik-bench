#!/usr/bin/env python3
"""Fetch morphology-suite models and build the gated bimanual Rizon pair.

Meshes stay out of git. Archives are SHA-256 pinned. The generated Rizon4 URDF
hash is pinned after xacro expansion.
"""

from __future__ import annotations

import hashlib
import shutil
import tarfile
import urllib.request
import xml.etree.ElementTree as ET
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
    "franka_description": {
        "url": (
            "https://codeload.github.com/frankarobotics/franka_description/"
            "tar.gz/7aeeddc449edf8d62b594f9e36a81da53e7796f9"
        ),
        "sha256": "cf625af64ea29a03358d6adc049accc60e622d02a6f6434f33beeb703cf308c2",
        "prefix": "franka_description-7aeeddc449edf8d62b594f9e36a81da53e7796f9",
    },
    "i2rt": {
        "url": (
            "https://codeload.github.com/i2rt-robotics/i2rt/"
            "tar.gz/d4efb66d81bd8bde42909880b16591d4af82e8c0"
        ),
        "sha256": "08adde90d3657579b898489014e29d44ba1a782664c2aaea81536b36537a9998",
        "prefix": "i2rt-d4efb66d81bd8bde42909880b16591d4af82e8c0",
    },
    "flexiv_description": {
        "url": (
            "https://codeload.github.com/flexivrobotics/flexiv_description/"
            "tar.gz/4345ffdffafdd09444564be620d6a577abf906f8"
        ),
        "sha256": "2199c7c1a73f45629102655e5a8d22006cfeee66cc55575a0c5f10aee9886eb0",
        "prefix": "flexiv_description-4345ffdffafdd09444564be620d6a577abf906f8",
    },
    "rby1_sdk": {
        "url": (
            "https://codeload.github.com/RainbowRobotics/rby1-sdk/"
            "tar.gz/dc2b2c35cfc41f9dc0a2793540e94ec25566e8a1"
        ),
        "sha256": "25bb9b65b9f068c11ee45d8ecd69344ddad43434847085163b8b33ec1cf62844",
        "prefix": "rby1-sdk-dc2b2c35cfc41f9dc0a2793540e94ec25566e8a1",
    },
}

# Filled after the first successful expansion. The fetch fails if xacro output changes.
RIZON4_URDF_SHA256 = "79c25cfe99e6fa8889e633e72559b8b8f4e6c21786aa050d1b1dcd0f067aee33"

LEFT_Y = 1.0
RIGHT_Y = 0.0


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


def _extract(archive: Path, prefixes: list[str], dest: Path) -> None:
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


def _rewrite_find(root: Path, package: str) -> None:
    token = f"$(find {package})"
    for path in root.rglob("*"):
        if path.is_file() and path.suffix in {".xacro", ".xml", ".yaml", ".urdf"}:
            text = path.read_text(errors="ignore")
            if token in text:
                path.write_text(text.replace(token, str(root)))


def _expand_rizon4(flexiv_root: Path) -> str:
    import xacro

    _rewrite_find(flexiv_root, "flexiv_description")
    doc = xacro.process_file(
        str(flexiv_root / "urdf" / "flexiv.urdf.xacro"),
        mappings={"robot_type": "Rizon4", "load_gripper": "false"},
    )
    return doc.toxml()


def _prefix_urdf_arm(
    arm_xml: str, prefix: str, mount_y: float
) -> tuple[list[ET.Element], list[ET.Element]]:
    root = ET.fromstring(arm_xml)
    links = []
    joints = []
    for link in root.findall("link"):
        name = link.get("name")
        if name == "world":
            continue
        link.set("name", prefix + name)
        for mesh in link.findall(".//mesh"):
            filename = mesh.get("filename", "")
            mesh.set(
                "filename",
                filename.replace("package://flexiv_description/", ""),
            )
        links.append(link)
    for joint in root.findall("joint"):
        joint.set("name", prefix + joint.get("name"))
        parent = joint.find("parent")
        child = joint.find("child")
        if parent.get("link") == "world":
            parent.set("link", "mount")
            origin = joint.find("origin")
            if origin is None:
                origin = ET.SubElement(joint, "origin")
            origin.set("xyz", f"0 {mount_y} 0")
            origin.set("rpy", "0 0 0")
        else:
            parent.set("link", prefix + parent.get("link"))
        child.set("link", prefix + child.get("link"))
        joints.append(joint)
    return links, joints


def _write_bimanual_urdf(arm_xml: str, mesh_root: Path, dest: Path) -> None:
    robot = ET.Element("robot", {"name": "rizon4_bimanual"})
    ET.SubElement(robot, "link", {"name": "mount"})
    for prefix, mount_y in (("left_", LEFT_Y), ("right_", RIGHT_Y)):
        links, joints = _prefix_urdf_arm(arm_xml, prefix, mount_y)
        for link in links:
            robot.append(link)
        for joint in joints:
            robot.append(joint)
    dest.parent.mkdir(parents=True, exist_ok=True)
    tree = ET.ElementTree(robot)
    tree.write(dest, encoding="unicode", xml_declaration=True)
    mesh_dest = dest.parent / "meshes"
    if mesh_dest.exists():
        shutil.rmtree(mesh_dest)
    shutil.copytree(mesh_root / "meshes" / "Rizon4", mesh_dest / "Rizon4")
    text = dest.read_text()
    dest.write_text(text.replace("meshes/Rizon4/", "meshes/Rizon4/"))


def _prefix_mjcf(src_xml: Path, dest_dir: Path) -> None:
    if dest_dir.exists():
        shutil.rmtree(dest_dir)
    dest_dir.mkdir(parents=True)
    shutil.copytree(src_xml.parent / "assets", dest_dir / "assets")
    source = ET.parse(src_xml).getroot()
    mujoco = ET.Element("mujoco", {"model": "rizon4_bimanual"})
    for child in list(source):
        if child.tag in {"compiler", "option", "default", "asset"}:
            mujoco.append(child)
    world = ET.SubElement(mujoco, "worldbody")
    for prefix, mount_y in (("left_", LEFT_Y), ("right_", RIGHT_Y)):
        mount = ET.SubElement(world, "body", {"name": prefix + "mount", "pos": f"0 {mount_y} 0"})
        arm = source.find("worldbody")
        for body in list(arm):
            mount.append(_rename_mjcf(body, prefix))
    ET.ElementTree(mujoco).write(dest_dir / "rizon4_bimanual.xml", encoding="unicode")


def _rename_mjcf(node: ET.Element, prefix: str) -> ET.Element:
    clone = ET.fromstring(ET.tostring(node))
    for element in clone.iter():
        if "name" in element.attrib and element.tag in {"body", "joint", "geom", "site"}:
            element.set("name", prefix + element.get("name"))
    return clone


def fetch_morphology() -> None:
    archives = {name: _download(name) for name in ARCHIVES}
    staging = CACHE / "morphology"
    if staging.exists():
        shutil.rmtree(staging)
    staging.mkdir()
    menagerie = ARCHIVES["menagerie"]["prefix"]
    _extract(
        archives["menagerie"],
        [
            f"{menagerie}/flexiv_rizon4",
            f"{menagerie}/franka_fr3_duo",
            f"{menagerie}/i2rt_yam",
            f"{menagerie}/rainbow_robotics_rby1",
        ],
        staging / "menagerie",
    )
    _extract(
        archives["flexiv_description"],
        [ARCHIVES["flexiv_description"]["prefix"]],
        staging / "flexiv",
    )
    # Gate sources stay in the staging tree only long enough to rebuild the
    # published pair. The consistency test re-fetches them when CI runs.
    flexiv_root = staging / "flexiv" / ARCHIVES["flexiv_description"]["prefix"]
    arm_xml = _expand_rizon4(flexiv_root)
    digest = hashlib.sha256(arm_xml.encode()).hexdigest()
    if RIZON4_URDF_SHA256 != "PIN_ME" and digest != RIZON4_URDF_SHA256:
        raise SystemExit(f"Rizon4 URDF SHA-256 mismatch: {digest}")
    robot_dir = ROOT / "robots" / "rizon4_bimanual"
    _write_bimanual_urdf(arm_xml, flexiv_root, robot_dir / "urdf" / "rizon4_bimanual.urdf")
    menagerie_root = staging / "menagerie" / menagerie
    _prefix_mjcf(
        menagerie_root / "flexiv_rizon4" / "flexiv_rizon4.xml",
        robot_dir / "mjcf",
    )
    license_src = menagerie_root / "flexiv_rizon4" / "LICENSE"
    shutil.copy2(license_src, robot_dir / "mjcf" / "LICENSE")
    flex_license = flexiv_root / "LICENSE"
    shutil.copy2(flex_license, robot_dir / "urdf" / "LICENSE")
    (robot_dir / "urdf" / "rizon4.urdf.sha256").write_text(digest + "\n")
    shutil.rmtree(staging, ignore_errors=True)
    for archive in archives.values():
        archive.unlink(missing_ok=True)
    print(f"fetched morphology models; rizon4 urdf sha256 {digest}", flush=True)


if __name__ == "__main__":
    fetch_morphology()
