import com.mapsyncer.network.payload.ClientMeta;
import com.mapsyncer.network.payload.SyncRequestPayload;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.Map;

public final class NativeMetadataCapacityProbe {
    private static void check(boolean condition, String detail) {
        if (!condition) throw new AssertionError(detail);
    }

    public static void main(String[] args) throws Exception {
        Map<String, ClientMeta> actual = new LinkedHashMap<>();
        for (int i = 0; i < 70_583; i++) {
            actual.put("synthetic-dimension/region_" + i + ".zip", new ClientMeta(i, "aabbccdd"));
        }
        var empty = SyncRequestPayload.split(Map.of(), true, "", false);
        check(empty.length == 1 && empty[0].clientMeta().isEmpty(), "cold request must remain valid");
        long started = System.nanoTime();
        var parts = SyncRequestPayload.split(actual, true, "", false);
        long millis = (System.nanoTime() - started) / 1_000_000;
        Map<String, ClientMeta> reconstructed = new HashMap<>();
        for (var part : parts) {
            check(part.hasValidPartBounds(), "out-of-range part");
            check(part.syncAll() && !part.silent(), "full-map intent changed");
            reconstructed.putAll(part.clientMeta());
        }
        System.out.printf("actualKeys=%d transmittedKeys=%d parts=%d splitMillis=%d%n",
                actual.size(), reconstructed.size(), parts.length, millis);
        check(reconstructed.equals(actual), "synthetic region metadata was discarded or changed");
    }
}
