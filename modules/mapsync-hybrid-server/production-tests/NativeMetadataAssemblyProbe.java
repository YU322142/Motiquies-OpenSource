package com.mapsyncer.server;

import com.mapsyncer.network.payload.ClientMeta;
import com.mapsyncer.network.payload.SyncRequestPayload;
import com.mapsyncer.network.payload.SyncRequestWireCodec;
import io.netty.buffer.Unpooled;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.Map;
import net.minecraft.network.FriendlyByteBuf;

public final class NativeMetadataAssemblyProbe {
    private static void check(boolean condition, String text) {
        if (!condition) throw new AssertionError(text);
    }

    public static void main(String[] args) throws Exception {
        var approved = new LinkedHashMap<String, ClientMeta>();
        for (int i = 0; i < 70_583; i++) {
            approved.put("synthetic-dimension/region_" + i + ".zip", new ClientMeta(i, "aabbccdd"));
        }
        var parts = SyncRequestPayload.split(approved, true, "", false);
        var decoded = new ArrayList<SyncRequestPayload>();
        long wireBytes = 0;
        for (var source : parts) {
            var buffer = new FriendlyByteBuf(Unpooled.buffer());
            try {
                SyncRequestWireCodec.write(buffer, source);
                wireBytes += buffer.readableBytes();
                check(buffer.readableBytes() <= SyncRequestPayload.MAX_PAYLOAD_BYTES, "part exceeds wire limit");
                var read = SyncRequestWireCodec.read(buffer);
                check(read.clientMeta().equals(source.clientMeta()) && read.hasValidPartBounds()
                        && read.requestId() == source.requestId() && read.partIndex() == source.partIndex()
                        && read.totalParts() == parts.length && !buffer.isReadable(), "wire metadata changed");
                decoded.add(read);
            } finally {
                buffer.release();
            }
        }

        var assembly = new SyncMetadataParts(decoded.getLast());
        check(!assembly.accepts(new SyncRequestPayload(Map.of(), 0, parts.length, true, "", false, 0)),
                "different request cannot join existing assembly");
        int collected = 0;
        long before = System.nanoTime();
        for (var part : decoded.reversed()) {
            check(assembly.accepts(part) && assembly.add(part), "legitimate map part rejected");
            check(assembly.received() == ++collected, "unexpected part accounting");
        }
        // Duplicate packet on another route does not add a second receipt.
        check(assembly.add(decoded.getFirst()) && assembly.received() == parts.length, "duplicate counted twice");
        long newMillis = (System.nanoTime() - before) / 1_000_000;
        before = System.nanoTime();
        check(assembly.complete() && assembly.assemble().clientMeta().equals(approved), "server receipts differ");
        long workerMergeMillis = (System.nanoTime() - before) / 1_000_000;

        long rescanned = 0;
        long totalChars = 0;
        before = System.nanoTime();
        var received = new ArrayList<SyncRequestPayload>();
        for (var part : decoded) {
            received.add(part);
            for (var existing : received) {
                for (var entry : existing.clientMeta().entrySet()) {
                    totalChars += entry.getKey().length() + entry.getValue().hash().length();
                    rescanned++;
                }
            }
        }
        long oldMillis = (System.nanoTime() - before) / 1_000_000;
        check(totalChars > 0 && rescanned > approved.size(), "old scan fixture lacks repeated work");

        Map<String, ClientMeta> tooLarge = new HashMap<>(approved);
        for (int i = tooLarge.size(); i <= SyncRequestPayload.MAX_META_ENTRIES; i++) {
            tooLarge.put("qa/" + i, new ClientMeta(1, "aabbccdd"));
        }
        try {
            SyncRequestPayload.split(tooLarge, true, "", false);
            throw new AssertionError("oversized metadata silently became a full redownload");
        } catch (IllegalArgumentException expected) {
            check(expected.getMessage().contains("Too many"), "unexpected oversized failure");
        }
        System.out.printf(
                "PASS metadataEntries=%d wireParts=%d wireBytes=%d oldChecks=%d newChecks=%d oldMillis=%d newMillis=%d workerMergeMillis=%d%n",
                approved.size(), parts.length, wireBytes, rescanned, approved.size() + decoded.getFirst().clientMeta().size(),
                oldMillis, newMillis, workerMergeMillis);
    }
}
