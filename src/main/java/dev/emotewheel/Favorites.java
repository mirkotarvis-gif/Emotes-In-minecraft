package dev.emotewheel;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Set;

import net.fabricmc.loader.api.FabricLoader;

/** Favourite emotes, saved to .minecraft/config/emotewheel-favorites.txt (one emote id per line). */
public final class Favorites {
	private static final Set<String> FAVS = new LinkedHashSet<>();
	private static boolean loaded = false;

	private Favorites() {
	}

	private static Path file() {
		return FabricLoader.getInstance().getConfigDir().resolve("emotewheel-favorites.txt");
	}

	private static void load() {
		if (loaded) return;
		loaded = true;
		try {
			Path f = file();
			if (Files.exists(f)) {
				for (String line : Files.readAllLines(f, StandardCharsets.UTF_8)) {
					String id = line.trim();
					if (Emotes.exists(id)) FAVS.add(id);
				}
			}
		} catch (IOException e) {
			EmoteWheelClient.LOGGER.warn("Could not read favourites: {}", e.toString());
		}
	}

	private static void save() {
		try {
			Files.createDirectories(file().getParent());
			Files.write(file(), new ArrayList<>(FAVS), StandardCharsets.UTF_8);
		} catch (IOException e) {
			EmoteWheelClient.LOGGER.warn("Could not save favourites: {}", e.toString());
		}
	}

	public static boolean is(String id) {
		load();
		return FAVS.contains(id);
	}

	/** @return the new state */
	public static boolean toggle(String id) {
		load();
		boolean now;
		if (FAVS.remove(id)) {
			now = false;
		} else {
			FAVS.add(id);
			now = true;
		}
		save();
		return now;
	}

	/** Every emote, favourites first (in the order you starred them), then the rest. */
	public static List<Emotes.Emote> ordered() {
		load();
		List<Emotes.Emote> out = new ArrayList<>();
		for (String id : FAVS) {
			for (Emotes.Emote e : Emotes.ALL) {
				if (e.id().equals(id)) out.add(e);
			}
		}
		for (Emotes.Emote e : Emotes.ALL) {
			if (!FAVS.contains(e.id())) out.add(e);
		}
		return out;
	}
}
