package com.mapsyncer.server;

/** Execute in a fresh JVM for each operator property profile. */
public final class DownloadRateProfileTest {
    public static void main(String[] args) throws Exception {
        int player = Integer.parseInt(args[0]);
        int total = Integer.parseInt(args[1]);
        Class<?> controller = Class.forName("com.mapsyncer.server.DownloadController");
        check(controller.getField("PLAYER_KIB").getInt(null), player, "player ceiling");
        check(controller.getField("TOTAL_KIB").getInt(null), total, "aggregate ceiling");
        var effective = controller.getDeclaredMethod("effectiveKiB", int.class);
        effective.setAccessible(true);
        int ceiling = Math.min(player, total);
        check((int)effective.invoke(null, 0), ceiling, "zero-config ceiling");
        check((int)effective.invoke(null, 10240), ceiling, "stock-config ceiling");
        check((int)effective.invoke(null, 128), Math.min(ceiling, 128), "operator TOML still lowers rate");
        System.out.printf("PASS player=%d aggregate=%d effective=%d%n", player, total, ceiling);
    }

    private static void check(int actual, int expected, String name) {
        if (actual != expected) {
            throw new AssertionError(name + " expected " + expected + " KiB/s, got " + actual);
        }
    }
}
