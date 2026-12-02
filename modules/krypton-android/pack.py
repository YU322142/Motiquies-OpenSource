"""Assemble an aligned renderer plugin APK for later signing."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from zipfile import ZIP_STORED, ZipFile

from build import ABIS, LOCK, MODULE, REPOSITORY, executable


def assemble(sdk, out, libraries=None, qa2=None):
    tools = sdk / "build-tools" / LOCK["toolchain"]["buildTools"]
    aapt2 = executable(tools, "aapt2")
    zipalign = executable(tools, "zipalign")
    android = sdk / "platforms/android-35/android.jar"
    if not android.is_file():
        raise FileNotFoundError(android)
    if out.resolve().is_relative_to(REPOSITORY) or out.exists():
        raise ValueError("Choose a new output APK outside the repository")
    payloads = {}
    if qa2:
        if sha256(qa2.read_bytes()).hexdigest() != LOCK["testedQa2"]["apkSha256"]:
            raise ValueError("The QA2 APK differs from the verified input")
        with ZipFile(qa2) as archive:
            if archive.testzip() is not None:
                raise ValueError("Invalid QA2 ZIP contents")
            payloads = {abi: archive.read(f"lib/{abi}/libng_gl4es.so") for abi in ABIS}
        if any(sha256(payloads[abi]).hexdigest() != LOCK["testedQa2"]["libraries"][abi] for abi in ABIS):
            raise ValueError("QA2 native payload mismatch")
    else:
        payloads = {abi: (libraries / abi / "libng_gl4es.so").read_bytes() for abi in ABIS}
    out.parent.mkdir(parents=True, exist_ok=True)
    staging = out.with_suffix(".unaligned.apk")
    if staging.exists():
        raise ValueError("The staging APK already exists")
    subprocess.run([aapt2, "link", "--manifest", MODULE / "AndroidManifest.xml", "-I", android, "-o", staging], check=True)
    provenance = {"version": "1.0", "nativePayload": "verified QA2" if qa2 else "source build",
                  "upstream": LOCK["upstream"], "submodules": LOCK["submodules"],
                  "libraries": {abi: {"sha256": sha256(payloads[abi]).hexdigest(), "bytes": len(payloads[abi])} for abi in ABIS}}
    with ZipFile(staging, "a", ZIP_STORED) as archive:
        archive.write(MODULE / "LICENSE", "assets/licenses/Motiquies-MIT.txt")
        for notice in sorted((MODULE / "licenses").iterdir()):
            archive.write(notice, f"assets/licenses/{notice.name}")
        for patch in LOCK["patchSeries"]:
            archive.write(MODULE / "patches" / patch, f"assets/source/{patch}")
        archive.writestr("assets/source/PROVENANCE.json", json.dumps(provenance, indent=2) + "\n")
        for abi, payload in payloads.items():
            archive.writestr(f"lib/{abi}/libng_gl4es.so", payload)
    subprocess.run([zipalign, "-P", "16", "-f", "4", staging, out], check=True)
    subprocess.run([zipalign, "-c", "-P", "16", "4", out], check=True)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--sdk", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    inputs = parser.add_mutually_exclusive_group(required=True)
    inputs.add_argument("--libraries", type=Path)
    inputs.add_argument("--verified-qa2", type=Path)
    args = parser.parse_args()
    assemble(args.sdk.resolve(), args.output.resolve(), libraries=args.libraries, qa2=args.verified_qa2)


if __name__ == "__main__":
    main()
