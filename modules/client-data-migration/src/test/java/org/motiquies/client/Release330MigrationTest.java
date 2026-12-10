package org.motiquies.client;

import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;
import java.util.Set;

public final class Release330MigrationTest {
    private static final String CONFIG = "config/motiquies-client/";
    private static final String WAYPOINT = "xaero/minimap/Multiplayer_Any Address/dim%0/mw$release_1.txt";
    private static final String JEI = "config/jei/world/server/Motiquies/";
    private static final String SAVE = "saves/Synthetic World/level.dat";

    public static void main(String[] args) throws Exception {
        String version = args.length == 0 ? "3.3.0" : args[0];
        for (String marker : List.of(version, "Motiquies-" + version,
                                    version + "-release", "Motiquies-" + version + "-release")) {
            verifyImport(marker);
        }
        verifyInPlace(version);
        verifyRejected(version + "-unknown");
        verifyRejected("3.4.0-QA3");
    }

    private static void verifyImport(String marker) throws Exception {
        Path root = Files.createTempDirectory("release-import-");
        Path source = Files.createDirectory(root.resolve("old"));
        Path target = Files.createDirectory(root.resolve("new"));
        String waypoint = "waypoint:QA Release Route:R:12:70:34:0:false:0:gui.xaero_default:false:0:0:false\n";
        String keys = "version:3955\nautoJump:false\nkey_key.inventory:key.keyboard.g\n";
        String history = "[{\"version\":1},{\"ingredient\":{\"id\":\"minecraft:copper_ingot\"},\"type\":\"item_stack\"}]";
        String bookmark = "[{\"version\":2},{\"ingredient\":{\"id\":\"minecraft:iron_ingot\"},\"type\":\"item_stack\",\"bookmarkType\":\"INGREDIENT\"}]";
        put(source, WAYPOINT, waypoint);
        put(source, JEI + "lookupHistory.json", history);
        put(source, JEI + "bookmarks.json", bookmark);
        put(source, "options.txt", keys);
        put(source, SAVE, "Synthetic save fixture\n");
        put(source, CONFIG + "migration-v1.done", "1\n");
        put(target, "options.txt", "version:3955\nautoJump:true\nkey_key.inventory:key.keyboard.e\n");
        put(target, CONFIG + "previous-version.txt", marker + "\n");
        put(target, CONFIG + "previous-instance.txt", source + "\n");

        Migration migration = new Migration(target);
        require(migration.upgradeSource().filter(source::equals).isPresent(),
                "Explicit official " + marker + " should resolve the separate instance");
        var preview = migration.preview(source);
        var selection = migration.automaticSelection(preview);
        migration.migrate(source, selection, Set.of("key.inventory"));
        migration.markComplete();
        require(Files.readString(target.resolve(WAYPOINT)).equals(waypoint), "Waypoint was not imported");
        require(Files.readString(target.resolve(JEI + "lookupHistory.json")).contains("minecraft:copper_ingot"), "JEI history was not imported");
        require(Files.readString(target.resolve(JEI + "bookmarks.json")).contains("minecraft:iron_ingot"), "JEI bookmark was not imported");
        require(Files.readString(target.resolve("options.txt")).contains("key_key.inventory:key.keyboard.g"), "Inventory key was not imported");
        require(Files.readString(target.resolve("options.txt")).contains("autoJump:true"), "Destination non-key option was not retained");
        require(Files.mismatch(source.resolve(SAVE), target.resolve(SAVE)) == -1, "Save fixture was not copied byte for byte");
        require(Files.readString(source.resolve(WAYPOINT)).equals(waypoint)
                && Files.readString(source.resolve("options.txt")).equals(keys)
                && Files.readString(source.resolve(JEI + "lookupHistory.json")).equals(history)
                && Files.readString(source.resolve(JEI + "bookmarks.json")).equals(bookmark),
                "Source was modified");
        require(new Migration(target).upgradeSource().isEmpty(), "Completed import should not run again");
        System.out.println(marker + ": waypoints, JEI, key, save, unchanged source and restart passed");
    }

    private static void verifyInPlace(String version) throws Exception {
        Path target = Files.createTempDirectory("release-in-place-");
        put(target, CONFIG + "previous-version.txt", version + "\n");
        require(new Migration(target).upgradeSource().filter(target::equals).isPresent(),
                "Explicit official " + version + " should resolve an in-place instance");
        System.out.println(version + ": in-place marker passed");
    }

    private static void verifyRejected(String marker) throws Exception {
        Path target = Files.createTempDirectory("release-unrecognized-");
        put(target, CONFIG + "previous-version.txt", marker + "\n");
        require(new Migration(target).upgradeSource().isEmpty(), "Unexpected source version accepted: " + marker);
        System.out.println(marker + ": rejected as expected");
    }

    private static void put(Path root, String name, String contents) throws Exception {
        Path path = root.resolve(name);
        Files.createDirectories(path.getParent());
        Files.writeString(path, contents);
    }

    private static void require(boolean condition, String message) {
        if (!condition) throw new AssertionError(message);
    }
}
