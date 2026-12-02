"""Build the Android rendering libraries from pinned NG-GL4ES and dependencies."""

from argparse import ArgumentParser
from io import BytesIO
import json
import os
from pathlib import Path
import shutil
import subprocess
from zipfile import ZipFile


MODULE = Path(__file__).resolve().parent
REPOSITORY = MODULE.parents[1]
LOCK = json.loads((MODULE / "dependencies.lock.json").read_bytes())
ABIS = ("arm64-v8a", "x86_64")


def git(source, *args):
    return subprocess.check_output(["git", "-C", source, *args], text=True, encoding="utf-8").strip()


def executable(folder, name):
    file = folder / (name + (".exe" if os.name == "nt" else ""))
    if not file.is_file():
        raise FileNotFoundError(file)
    return file


def prepare_source(original, checkout):
    if git(original, "rev-parse", "HEAD") != LOCK["upstream"]["revision"]:
        raise ValueError("Use the pinned NG-GL4ES revision")
    dependencies = LOCK["submodules"]
    for relative, expected in dependencies.items():
        if git(original / relative, "rev-parse", "HEAD") != expected["revision"]:
            raise ValueError(f"Pinned submodule revision required for {relative}")
    export_revision(original, LOCK["upstream"]["revision"], checkout)
    for relative, expected in dependencies.items():
        export_revision(original / relative, expected["revision"], checkout / relative)
    patches = [MODULE / "patches" / name for name in LOCK["patchSeries"]]
    git(checkout, "apply", "--check", *patches)
    git(checkout, "apply", *patches)


def export_revision(source, revision, destination):
    data = subprocess.check_output(["git", "-C", source, "archive", "--format=zip", revision])
    with ZipFile(BytesIO(data)) as archive:
        archive.extractall(destination)


def build(source, sdk, work, output, abis, jobs):
    cmake_bin = sdk / "cmake" / LOCK["toolchain"]["cmake"] / "bin"
    cmake = executable(cmake_bin, "cmake")
    ninja = executable(cmake_bin, "ninja")
    ndk = sdk / "ndk" / LOCK["toolchain"]["ndk"]
    toolchain = ndk / "build/cmake/android.toolchain.cmake"
    if not toolchain.is_file():
        raise FileNotFoundError(toolchain)
    if work.resolve().is_relative_to(REPOSITORY) or output.resolve().is_relative_to(REPOSITORY):
        raise ValueError("Put build and output folders outside the repository")
    work.mkdir(parents=True, exist_ok=True)
    output.mkdir(parents=True, exist_ok=True)
    checkout = work / "upstream"
    if checkout.exists():
        raise ValueError("Use a fresh work directory")
    prepare_source(source, checkout)
    for abi in abis:
        obj = work / abi
        subprocess.run([cmake, "-S", checkout, "-B", obj, "-G", "Ninja", f"-DCMAKE_MAKE_PROGRAM={ninja.as_posix()}",
                        f"-DCMAKE_TOOLCHAIN_FILE={toolchain.as_posix()}", "-DCMAKE_BUILD_TYPE=Release",
                        "-DCMAKE_OBJECT_PATH_MAX=200", "-DANDROID_PLATFORM=android-26", f"-DANDROID_ABI={abi}",
                        "-DANDROID_STL=c++_static", "-DSPIRV_CROSS_ENABLE_TESTS=OFF"], check=True)
        subprocess.run([cmake, "--build", obj, "--target", "ng_gl4es", "--parallel", str(jobs)], check=True)
        destination = output / abi
        destination.mkdir(exist_ok=True)
        shutil.copyfile(obj / "libng_gl4es.so", destination / "libng_gl4es.so")


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument("--sdk", required=True, type=Path)
    parser.add_argument("--work", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--abi", action="append", choices=ABIS)
    parser.add_argument("--jobs", default=4, type=int)
    args = parser.parse_args()
    if args.jobs < 1:
        parser.error("--jobs must be positive")
    build(args.source.resolve(), args.sdk.resolve(), args.work.resolve(), args.output.resolve(), args.abi or ABIS, args.jobs)


if __name__ == "__main__":
    main()
