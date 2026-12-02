# Powerful Dummy damage log fix

Motiquies 3.4.0-Beta1 ships this server-side Mixin as `motiquies-dummy-quiet-0.1.0.jar` for Minecraft 1.21.1 and NeoForge 21.1.248. It redirects the unconditional damage-source console print in `DummyEventUtils.sendHurtMessage`. Powerful Dummy's DPS packets and action bar feedback still use the original method.

The Motiquies maintainers wrote the Mixin and its metadata under the included [MIT license](LICENSE). Powerful Dummy is maintained by WhiseNT. Its implementation and the Sponge Mixin library are external dependencies with their own terms. [Powerful Dummy 0.0.9-hotfix](https://www.curseforge.com/minecraft/mc-mods/powerful-dummy/files/8232901) · [Fabric Maven](https://maven.fabricmc.net/net/fabricmc/sponge-mixin/0.15.2%2Bmixin.0.8.7/)

## Build the historical JAR

Use 64-bit Windows, CPython 3.14.6 and Eclipse Temurin 21.0.10+7 HotSpot. Put the two JARs from the links in the [dependency lock](dependencies.lock.json) in an external SDK directory. The build verifies their SHA-256 values and the pinned JDK files before compiling. [Python 3.14.6](https://www.python.org/downloads/release/python-3146/) · [Temurin 21.0.10+7](https://github.com/adoptium/temurin21-binaries/releases/tag/jdk-21.0.10%2B7)

```text
python -B build.py --sdk <external-sdk> --jdk <temurin-directory> --output <new-external-directory>
```

The output contains the historical JAR and its accompanying MIT license. Keep them together when redistributing. The build uses the historical archive timestamps, compression and entry attributes and verifies the full output SHA-256. All three JAR entries come from the Mixin source and its two resource files.

## Release verification

Two fresh outputs built on Windows matched the entire JAR at `mods/motiquies-dummy-quiet-0.1.0.jar` in the released server overlay. The lock records the overlay and JAR hashes. A SHA-256 mismatch in an external dependency stopped the build before output creation.

The historical isolated NeoForge 21.1.248 test used the same full JAR SHA-256 and observed 0 damage-source log lines and 1,128 DPS packets after 256 melee hits and 16 arrow hits. The server saved and exited normally. This source export reran the build and archive comparison. The runtime results above are from the release qualification run.
