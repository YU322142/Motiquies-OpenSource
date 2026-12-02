"""Rebuild the November 2026 MapSyncer server from the published stage6i build."""

from copy import copy
import json
import os
from pathlib import Path
import sys
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
import zlib

sys.dont_write_bytecode = True

from build_mapsync import build_sources, replace_once
from build_support import Context, ROOT, digest, inside, overlay_receipt, parser


STAGE6I_ENTRIES_SHA = '03cf6482080d92dcb851a2c014d5529ec21939bd5335a9a08c3b96ed99e854e8'
SNAPSHOT_SHA = '79d51f768dab2b35b2a05ea06548e822c999f6a37009093557c2f96b76ebf90f'
RESUME_SHA = 'cf30296c777b8f0020663b5e8611574d64200bdf2a850b39258d529e656e1551'
PRODUCTION_SHA = '494940d5a2eebb3df760d91ef7342acb708ff32dc55520b90828001839feae8d'
CLIENT_BASE_SHA = 'eb8f12b8b083a13a21bd71145c8ab4c5f2be6046fe2c942d146292ceaa61afe3'
CLIENT_SHA = '7cc91a38f549e4eb411210cf02ff65ee08f80251e0d434d83da68a2657ddfbfe'
NOTICES = {'LICENSE-GPL-3.0.txt', 'LICENSE-UPSTREAM-QOS.txt', 'NOTICE.md'}
SOURCES = ROOT / 'production-src'
TESTS = ROOT / 'production-tests'

RATE_PROFILES = {
    'default': ({}, 256, 512),
    'raised': ({'downloadPlayerKiB': '1024'}, 1024, 1024),
    'bounded-total': ({'downloadPlayerKiB': '1024', 'downloadTotalKiB': '768'}, 1024, 768),
    'max-clamp': ({'downloadPlayerKiB': '1536', 'downloadTotalKiB': '2048'}, 1024, 1024),
    'invalid': ({'downloadPlayerKiB': '0', 'downloadTotalKiB': 'bad'}, 256, 512),
}


def class_entries(classes):
    return {path.relative_to(classes).as_posix(): path.read_bytes() for path in classes.rglob('*.class')}


def compile_overlay(context, sources, base, name):
    classes = context.output / name
    context.compile(sources, classes, name, os.pathsep.join((str(base), context.cp)))
    return class_entries(classes)


def verified_archive(path, expected):
    actual = digest(path.read_bytes())
    if actual != expected:
        raise ValueError(f'{path.name} SHA-256 mismatch: expected {expected}, got {actual}')
    return actual


def historical_entry(name, timestamp, mode):
    entry = ZipInfo(name, timestamp)
    entry.create_system = 0
    entry.external_attr = mode << 16
    entry.compress_type = ZIP_DEFLATED
    return entry


def stage6i_entries(stage6i):
    with ZipFile(stage6i) as archive:
        names = archive.namelist()
        if len(names) != len(set(names)):
            raise ValueError('Duplicate entry in stage6i')
        entries = {name: archive.read(name) for name in set(names) - NOTICES}
    manifest = ''.join(f'{digest(entries[name])}  {name}\n' for name in sorted(entries))
    if digest(manifest.encode('ascii')) != STAGE6I_ENTRIES_SHA:
        raise ValueError('Stage6i contents differ from the historical reference')
    return entries


def pack_snapshot(destination, official, entries):
    # stage6i copied the upstream ZIP entries, then appended the new class/package groups.
    timestamp = (2026, 11, 15, 18, 8, 34)
    with ZipFile(official) as base, ZipFile(destination, 'x', ZIP_DEFLATED) as output:
        output.comment = base.comment
        for entry in base.infolist():
            output.writestr(copy(entry), entries.pop(entry.filename))
        for prefix in ('org/motiquies/map/', 'com/mapsyncer/server/', 'com/mapsyncer/network/payload/'):
            names = (name for name in entries if name.startswith(prefix))
            for name in sorted(names, key=lambda name: (name.count('/'), name.casefold())):
                output.writestr(historical_entry(name, timestamp, 0o100666), entries.pop(name))
        mixin = 'motiquies.mapsync.saved-regions.mixins.json'
        output.writestr(historical_entry(mixin, timestamp, 0o600), entries.pop(mixin))
        if entries:
            raise ValueError(f'Unexpected stage6i additions: {sorted(entries)}')


def pack_overlay(destination, base, classes, expected_changes, added_timestamp=None):
    with ZipFile(base) as original, ZipFile(destination, 'x', ZIP_DEFLATED) as output:
        output.comment = original.comment
        changed = set()
        for entry in original.infolist():
            data = original.read(entry)
            replacement = classes.pop(entry.filename, data)
            if replacement != data:
                changed.add(entry.filename)
            output.writestr(copy(entry), replacement)
        if classes and added_timestamp is None:
            raise ValueError(f'Unexpected new classes: {sorted(classes)}')
        for name, data in sorted(classes.items()):
            output.writestr(historical_entry(name, added_timestamp, 0o600), data)
        changed.update(classes)
        if changed != expected_changes:
            raise ValueError(f'Unexpected class changes: {sorted(changed)}')


def snapshot_source(output):
    original = ROOT / 'patchsrc/com/mapsyncer/server/SavedRegionSnapshot.java'
    source = replace_once(
        original.read_text(encoding='utf-8'),
        '            ready(active,pressure);Files.setLastModifiedTime(snapshot.mca,FileTime.fromMillis(sourceTimestamp));success=true;return snapshot;',
        '''            ready(active,pressure);
            if(snapshot.chunks==0&&Files.size(snapshot.mca)==0){
                // An empty Anvil region still needs its location and timestamp sectors.
                Files.write(snapshot.mca,new byte[8192],StandardOpenOption.WRITE);
            }
            Files.setLastModifiedTime(snapshot.mca,FileTime.fromMillis(sourceTimestamp));
            success=true;
            return snapshot;''',
    )
    generated = output / original.name
    generated.write_text(source, encoding='utf-8', newline='\n')
    return generated


def test_server(context, artifact):
    classpath = os.pathsep.join((str(artifact), context.cp))
    tests = context.output / 'tests'
    context.compile(TESTS.glob('*.java'), tests, 'production-tests', classpath)
    classpath = os.pathsep.join((str(tests), classpath))
    context.run([context.java, '-Djava.awt.headless=true', '-cp', classpath,
                 'com.mapsyncer.server.SavedRegionSnapshotTest', context.output / 'snapshot-fixture'], 'snapshot-test')
    context.run([context.java, '-cp', classpath,
                 'com.mapsyncer.server.NativeMetadataAssemblyProbe'], 'metadata-assembly-test')
    for name, (properties, player, total) in RATE_PROFILES.items():
        flags = [f'-Dmotiquies.mapsync.{key}={value}' for key, value in properties.items()]
        context.run([context.java, *flags, '-cp', classpath, 'com.mapsyncer.server.DownloadRateProfileTest',
                     player, total], 'rate-' + name)


def build_client(context, official, upstream, lock):
    inputs = []
    for entry in lock['sourceInputs']:
        path = (upstream / entry['path']).resolve(strict=True)
        if not inside(path, upstream):
            raise ValueError('Upstream source escapes input tree')
        verified_archive(path, entry['sha256'])
        inputs.append((path, entry['sha256']))

    snapshot = context.output / 'mapsyncer-legacy-client-snapshot.jar'
    sources = build_sources(upstream, context.output, legacy_snapshot=True)
    patch = compile_overlay(context, sources, official, 'legacy-client-classes')
    additions = ('com/mapsyncer/client/MotiquiesRegionPolicy.class', 'com/mapsyncer/server/PublishedMapCache.class')
    with ZipFile(official) as base, ZipFile(snapshot, 'x', ZIP_DEFLATED) as output:
        output.comment = base.comment
        for entry in base.infolist():
            data = base.read(entry)
            output.writestr(copy(entry), patch.pop(entry.filename, data))
        for name in additions:
            output.writestr(historical_entry(name, (2026, 11, 7, 15, 26, 46), 0o100666), patch.pop(name))
        if patch:
            raise ValueError(f'Unexpected legacy snapshot classes: {sorted(patch)}')
    verified_archive(snapshot, CLIENT_BASE_SHA)

    client = context.output / 'mapsyncer-motiquies-snapshot-neoforge-1.21.1.jar'
    patch = compile_overlay(context, [SOURCES / 'SyncRequestPayload.java', SOURCES / 'MapSyncerCommandLogic.java'],
                            snapshot, 'client-resume-classes')
    pack_overlay(client, snapshot, patch, {
        'com/mapsyncer/client/MapSyncerCommandLogic.class',
        'com/mapsyncer/network/payload/SyncRequestPayload.class',
    })
    verified_archive(client, CLIENT_SHA)
    tests = context.output / 'tests'
    classpath = os.pathsep.join((str(client), context.cp))
    context.compile([TESTS / 'NativeMetadataCapacityProbe.java'], tests, 'client-tests', classpath)
    context.run([context.java, '-cp', os.pathsep.join((str(tests), classpath)),
                 'NativeMetadataCapacityProbe'], 'metadata-capacity-test')
    for path, expected in inputs:
        verified_archive(path, expected)
    overlay_receipt(context, client, {
        'legacySnapshotSha256': CLIENT_BASE_SHA,
        'clientReferenceSha256': CLIENT_SHA,
        'upstreamSourceLock': lock,
        'pythonVersion': sys.version.split()[0],
        'zlibRuntimeVersion': zlib.ZLIB_RUNTIME_VERSION,
    })


def build_server(context, official, stage6i):
    entries = stage6i_entries(stage6i)
    snapshot = context.output / 'mapsyncer-stage6i-empty-snapshot-fix.jar'
    patch = compile_overlay(context, [snapshot_source(context.output)], stage6i, 'snapshot-classes')
    changes = {name for name, data in patch.items() if entries.get(name) != data}
    if changes != {'com/mapsyncer/server/SavedRegionSnapshot.class'}:
        raise ValueError(f'Unexpected snapshot class changes: {sorted(changes)}')
    entries.update(patch)
    pack_snapshot(snapshot, official, entries)
    verified_archive(snapshot, SNAPSHOT_SHA)

    resume = context.output / 'mapsyncer-resume-scale-server.jar'
    patch = compile_overlay(context, [SOURCES / name for name in (
        'SyncRequestPayload.java', 'SyncMetadataParts.java', 'ServerSyncHandlerLogic.java',
    )], snapshot, 'resume-classes')
    pack_overlay(resume, snapshot, patch, {
        'com/mapsyncer/network/payload/SyncRequestPayload.class',
        'com/mapsyncer/server/ServerSyncHandlerLogic.class',
        'com/mapsyncer/server/SyncMetadataParts.class',
    }, added_timestamp=(2026, 11, 19, 23, 2, 26))
    verified_archive(resume, RESUME_SHA)

    production = context.output / 'mapsyncer-motiquies-bandwidth-server-neoforge-1.21.1.jar'
    patch = compile_overlay(context, [SOURCES / 'DownloadController.java'], resume, 'rate-classes')
    pack_overlay(production, resume, patch, {
        'com/mapsyncer/server/DownloadController.class', 'com/mapsyncer/server/DownloadController$Context.class',
    })
    verified_archive(production, PRODUCTION_SHA)
    test_server(context, production)
    overlay_receipt(context, production, {
        'stage6iEntryManifestSha256': STAGE6I_ENTRIES_SHA,
        'emptySnapshotSha256': SNAPSHOT_SHA,
        'resumeScaleSha256': RESUME_SHA,
        'productionReferenceSha256': PRODUCTION_SHA,
        'testedRateProfiles': list(RATE_PROFILES),
        'pythonVersion': sys.version.split()[0],
        'zlibRuntimeVersion': zlib.ZLIB_RUNTIME_VERSION,
    })


def main():
    command = parser(__doc__)
    command.add_argument('--base', required=True, type=Path, help='Locked original beta2 JAR')
    side = command.add_mutually_exclusive_group(required=True)
    side.add_argument('--stage6i', type=Path, help='Server build input from build.py')
    side.add_argument('--upstream-root', type=Path, help='Pinned upstream source tree for client build')
    args = command.parse_args()
    output = args.output.resolve()
    source = (args.stage6i or args.upstream_root).resolve(strict=True)
    if inside(source, output) or inside(output, source):
        command.error('Build inputs and output directory must be separate')
    context = Context(args)
    official = args.base.resolve(strict=True)
    if args.stage6i is not None:
        build_server(context, official, source)
    else:
        lock = json.loads((ROOT / 'upstream-source.lock.json').read_text(encoding='utf-8'))
        build_client(context, official, source, lock)


if __name__ == '__main__':
    main()
