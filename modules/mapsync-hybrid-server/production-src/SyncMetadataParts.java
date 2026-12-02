package com.mapsyncer.server;

import com.mapsyncer.network.payload.ClientMeta;
import com.mapsyncer.network.payload.SyncRequestPayload;
import java.util.HashMap;
import java.util.Map;

/** Bounded accounting for one player's multipart map request. */
final class SyncMetadataParts {
    private final SyncRequestPayload reference;
    private final SyncRequestPayload[] parts;
    private final int[] characters;
    private volatile int received;
    private int entries;
    private int chars;

    SyncMetadataParts(SyncRequestPayload first) {
        reference = first;
        parts = new SyncRequestPayload[first.totalParts()];
        characters = new int[parts.length];
    }

    boolean accepts(SyncRequestPayload part) {
        return reference.requestId() == part.requestId()
                && parts.length == part.totalParts()
                && reference.syncAll() == part.syncAll()
                && reference.targetDimension().equals(part.targetDimension())
                && reference.silent() == part.silent()
                && (part.requestId() != 0 || part.partIndex() != 0);
    }

    boolean add(SyncRequestPayload part) {
        int at = part.partIndex();
        SyncRequestPayload previous = parts[at];
        int addedChars = 0;
        for (var entry : part.clientMeta().entrySet()) {
            addedChars += entry.getKey().length() + entry.getValue().hash().length();
        }
        int nextEntries = entries + part.clientMeta().size()
                - (previous == null ? 0 : previous.clientMeta().size());
        int nextChars = chars + addedChars - characters[at];
        if (nextEntries > SyncRequestPayload.MAX_META_ENTRIES || nextChars > SyncRequestPayload.MAX_ASSEMBLED_CHARS) {
            return false;
        }
        entries = nextEntries;
        chars = nextChars;
        parts[at] = part;
        characters[at] = addedChars;
        if (previous == null) received++;
        return true;
    }

    int received() { return received; }
    boolean complete() { return received == parts.length; }

    SyncRequestPayload assemble() {
        if (!complete()) throw new IllegalStateException("Incomplete map metadata");
        Map<String, ClientMeta> merged = HashMap.newHashMap(entries);
        for (var part : parts) merged.putAll(part.clientMeta());
        return new SyncRequestPayload(merged, 0, parts.length, reference.syncAll(),
                reference.targetDimension(), reference.silent(), reference.requestId());
    }
}
