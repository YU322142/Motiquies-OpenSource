# GPL MapSyncer hybrid saved-region and download overlay

This is a complete reproducible source-to-source overlay route, not a standalone replacement for the full upstream source. MapSyncer is by Ruo_Chen/RuoChennn and declares GPL-3.0. This module and its generated modified upstream classes are GPL version 3; see `LICENSE-GPL-3.0.txt` and `NOTICE.md`. The original embedded QOS.ch/Sarl notice is MIT for its third-party component, is separately retained and is not mistaken for the MapSyncer GPL text. No blanket MIT grant is applied to upstream classes.

Supply original upstream source externally from [1.0.4beta2](https://github.com/RuoChennn/MapSyncer-for-XaeroWorldmap/releases/tag/1.0.4beta2), exact commit `04e5d9c542d5fd0e56fb63b3be87f0dba3091a47`. Original source archive SHA-256 is `e48ccc986efd98139aeec234d310578c6c67cc379ba9209efed43c3dee60ece1`; all 12 source files actually read by the producer are individually pinned in `upstream-source.lock.json` and must match before generation and after tests. The complete original upstream tree remains obtainable at that pinned source version; no unlicensed vendor tree is copied into this repository. When distributing a rebuilt GPL binary, preserve the complete corresponding upstream source and these modifications/build scripts under the applicable GPL terms; this source-only project is not a statement that merely relabeling a binary meets those terms.

The original official beta2 NeoForge JAR must be separately supplied with SHA-256 `7e96f19dc703fe1a8c22b7deea8144e2b69c3632b3afc591d2bb84024f8c184a`.

```powershell
python build.py --sdk-root <external-sdk> --java-home <jdk21> --output <external-empty-output> --base <original-beta2.jar> --upstream-root <external-pinned-source-tree>
```

`build_mapsync.py`, `run_tests.py`, `run_snapshot_tests.py` and `run_freshness_tests.py` are equivalent complete public-build entrypoints with those same arguments. The preserved audited transformations in `build_mapsync.py` and `policy_patch.py` generate full modified upstream sources only in external output, compile those plus every current patchsrc, and overlay the original archive. Original client archive entries stay unchanged. This route reconstructs all modified classes; copying only patchsrc would not. JAR output is `mapsyncer-motiquies-hybrid-source-neoforge-1.21.1.jar`. It retains original archive notices and adds real GPL text and explicit modifications/attribution.

All 17 original Java regression classes execute against the freshly compiled overlay. They include download policy/snapshot/heartbeat/rate/estimates, dirty queue and metadata, real native MCA/NBT snapshot IO, source-freshness fences, writer determinism, empty layer publication, saved-level lifecycle and synthetic 65,537/100,000-region replay with restart. `verify_artifact.py` retains its original optional progress channel-guard and permitted-entry/client-preservation checks, with explicit external base/Java/output arguments. Native IO here means isolated test fixtures, not a running Minecraft server or a copy of a player's world.

Runtime deployment requires separate configuration/data: `motiquies.mapsync.active` may identify a publisher manifest with `artifacts.xaero`; `motiquies.mapsync.snapshot` is an explicit frozen converter input root. Dirty journals, snapshot inputs, map ZIPs, real MCA/worlds and player download policy are runtime state, excluded from source. No datapack is a compile input. Publisher/launcher/deployment integration is outside this module; compilation alone does not recreate a production world or its map.

## November 2026 production server and client snapshot

The public `build.py` stage6i output matches all 370 uncompressed entries in the historical stage6i JAR (`4546ac07…`) and adds three license and attribution files. The following command checks the complete stage6i entry manifest, compiles the empty-native-region snapshot fix, then applies multipart resume support and configurable download rate limits. It verifies the complete historical SHA-256 at every step.

```powershell
python build_production.py --sdk-root <external-sdk> --java-home <jdk21> --output <new-server-output> --base <original-beta2.jar> --stage6i <stage6i-output>/mapsyncer-motiquies-hybrid-source-neoforge-1.21.1.jar
```

| Server artifact | SHA-256 |
| --- | --- |
| Empty snapshot fix | `79d51f768dab2b35b2a05ea06548e822c999f6a37009093557c2f96b76ebf90f` |
| Resume and multipart metadata | `cf30296c777b8f0020663b5e8611574d64200bdf2a850b39258d529e656e1551` |
| Production reference, 2026-11-21 | `494940d5a2eebb3df760d91ef7342acb708ff32dc55520b90828001839feae8d` |

The final archive is `mapsyncer-motiquies-bandwidth-server-neoforge-1.21.1.jar`. The build runs native MCA snapshot tests, a synthetic multipart round trip with 70,583 entries, and five rate profiles. The two Java properties are `motiquies.mapsync.downloadPlayerKiB` and `motiquies.mapsync.downloadTotalKiB`, defaulting to 256 and 512 KiB/s. Both allow at most 1024 KiB/s. The effective per-player ceiling also respects positive `syncSpeedLimitKBps` values from MapSyncer's server TOML.

To rebuild the exact client snapshot required by `client-data-migration`, pass the original upstream source tree instead of stage6i. This compiles the archived `eb8f12b8…` snapshot from the same upstream release before applying the client side of multipart resume support.

```powershell
python build_production.py --sdk-root <external-sdk> --java-home <jdk21> --output <new-client-output> --base <original-beta2.jar> --upstream-root <external-pinned-source-tree>
```

The client output is `mapsyncer-motiquies-snapshot-neoforge-1.21.1.jar`, SHA-256 `7cc91a38f549e4eb411210cf02ff65ee08f80251e0d434d83da68a2657ddfbfe`. The build checks the synthetic 70,583-entry request and writes a receipt. Both exact reconstruction paths were tested with Windows, Temurin `21.0.10+7` and Python `3.14.6` using zlib `1.3.1.zlib-ng`. Historical output retains the original archive entry order, timestamps, compression and notices for byte comparison. Distribute corresponding source and license notices if distributing a rebuilt GPL binary. See [production source and output provenance](PRODUCTION-PROVENANCE.json).

Both hashes also match the corresponding JARs in the Motiquies 3.4.0-Beta1 client and server overlay.

## Offline SDK and deterministic build

Python 3.10+ standard library and an installed Java 21 JDK are required. Windows is tested; JDK executable selection also supports Linux names, but Linux has not been exercised. Builds download nothing and run no game. Supply legally obtained matching dependencies outside this source repository. `dependencies.lock.json` lists every used compile/runtime classpath archive in order, by relative path and SHA-256; unlisted SDK JARs are not selected. A nested dependency has both outer archive and member SHA-256 locked. Original archives remain read-only and all output, generated test files, extracted dependencies and bytecode must be outside repository and SDK.

SDK layout:

```text
<sdk-root>/game/mods/<locked mod archives>
<sdk-root>/original/.minecraft/libraries/<locked Maven-style paths>
```

All outputs must use a new or empty directory. The receipt records source hashes, complete input classpath lock, Java/compiler versions, compiler executable hash and artifact SHA. The stage6i `build.py` archive uses sorted entries with fixed timestamps, modes and stored compression. `build_production.py` uses the historical archive format described above. No dependency or generated `.class`/JAR belongs in the source repository.

`SOURCE-PROVENANCE.json` records original canonical file hashes, public hashes and each adaptation. Canonical source is `b94bdffa1b2df170ea49d0271b992b56c9a36fef`. Source publication is separate from actual game acceptance, production deployment and general release approval.
