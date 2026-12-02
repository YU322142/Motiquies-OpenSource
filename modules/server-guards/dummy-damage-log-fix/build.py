"""Rebuild the first-party 3.4.0-Beta1 dummy log fix from pinned SDK inputs."""

import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import tempfile
import zipfile
import zlib

ROOT = Path(__file__).resolve().parent
SOURCE = "org/motiquies/dummylog/mixin/DummyDamageLogMixin"
CLASS = SOURCE + ".class"
RESOURCES = ("META-INF/neoforge.mods.toml", "motiquies-dummy-quiet.mixins.json")


def verify_file(path, expected, label):
    if not path.is_file():
        raise SystemExit(f"Missing {label}")
    with path.open("rb") as stream:
        actual = hashlib.file_digest(stream, "sha256").hexdigest()
    if actual != expected:
        raise SystemExit(f"SHA-256 mismatch for {label}: {actual}")


def package(class_file):
    entries = [(CLASS, class_file.read_bytes(), (2026, 11, 29, 21, 47, 32))]
    for name in RESOURCES:
        entries.append((name, (ROOT / "src/main/resources" / name).read_bytes(), (2026, 11, 29, 21, 45, 54)))

    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        for name, content, timestamp in entries:
            info = zipfile.ZipInfo(name, timestamp)
            info.create_system = 0
            info.external_attr = 0o100666 << 16
            archive.writestr(info, content, compress_type=zipfile.ZIP_DEFLATED)
    return buffer.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sdk", required=True, type=Path, help="External folder with the two locked JARs")
    parser.add_argument("--jdk", required=True, type=Path, help="Locked Windows x64 Temurin JDK directory")
    parser.add_argument("--output", required=True, type=Path, help="New external output directory")
    args = parser.parse_args()
    sdk, jdk, output = (path.resolve() for path in (args.sdk, args.jdk, args.output))
    source_root = next((path for path in ROOT.parents if (path / "publication-manifest.json").is_file()), ROOT)
    if any(output == path or output.is_relative_to(path) for path in (source_root, sdk, jdk)):
        raise SystemExit("Output must be outside the source repository, SDK and JDK")
    if output.exists():
        raise SystemExit("Refusing to overwrite an existing output directory")

    lock = json.loads((ROOT / "dependencies.lock.json").read_text(encoding="utf-8"))
    if platform.python_implementation() != "CPython" or platform.python_version() != lock["python"]["version"]:
        raise SystemExit(f"Use CPython {lock['python']['version']}")
    if zlib.ZLIB_RUNTIME_VERSION != lock["python"]["zlib"]:
        raise SystemExit(f"Use the locked compression runtime {lock['python']['zlib']}")
    for name, digest in lock["jdk"]["files"].items():
        verify_file(jdk / name, digest, f"JDK file {name}")
    classpath = []
    for item in lock["classpath"]:
        jar = sdk / item["fileName"]
        verify_file(jar, item["sha256"], item["fileName"])
        classpath.append(str(jar))

    with tempfile.TemporaryDirectory(prefix="motiquies-dummy-") as temporary:
        classes = Path(temporary)
        subprocess.run(
            [
                str(jdk / "bin/javac.exe"), "--release", "21", "-encoding", "UTF-8", "-proc:none",
                "-cp", os.pathsep.join(classpath), "-d", str(classes),
                str(ROOT / "src/main/java" / (SOURCE + ".java")),
            ],
            check=True,
        )
        generated = {path.relative_to(classes).as_posix() for path in classes.rglob("*.class")}
        if generated != {CLASS}:
            raise SystemExit(f"Unexpected compiled classes: {sorted(generated)}")
        artifact = package(classes / CLASS)

    reference = lock["reference"]
    digest = hashlib.sha256(artifact).hexdigest()
    if digest != reference["memberSha256"]:
        raise SystemExit(f"Rebuilt JAR differs from Beta1: {digest}")
    name = Path(reference["member"]).name
    output.mkdir(parents=True)
    (output / name).write_bytes(artifact)
    shutil.copyfile(ROOT / "LICENSE", output / "LICENSE")
    print(f"{digest}  {name}")


if __name__ == "__main__":
    main()
