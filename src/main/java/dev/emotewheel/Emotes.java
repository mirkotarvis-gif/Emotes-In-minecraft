package dev.emotewheel;

import java.util.List;

/** Every emote on the wheel, in wheel order. 6 per page; scroll to see the next page. */
public final class Emotes {
	public static final int PER_PAGE = 6;

	public record Emote(String id, String icon) {
		public String translationKey() {
			return "emote.emotewheel." + id;
		}
	}

	public static final List<Emote> ALL = List.of(
			new Emote("side_bounce", "\u266B"),
			new Emote("floss", "\u21C4"),
			new Emote("hype_punch", "\u2191"),
			new Emote("loser_l", "L"),
			new Emote("side_swing", "\u223F"),
			new Emote("squat_shuffle", "\u2195"),
			new Emote("cloud_walk", "\u2601"),
			new Emote("freestyle", "\u2605"),
			new Emote("scuba", "\u2248"),
			new Emote("default_dance", "\u266A"),
			new Emote("dab", "\u2197"),
			new Emote("cheer", "\u2728"),
			new Emote("heart_hands", "\u2764"),
			new Emote("disco", "\u2726"),
			new Emote("robot", "\u2699"),
			new Emote("air_guitar", "\u266C"),
			new Emote("headbang", "\u26A1"),
			new Emote("raise_the_roof", "\u2302"),
			new Emote("jumping_jacks", "\u2731"),
			new Emote("chicken", "\u00A7"),
			new Emote("zombie", "\u2620"),
			new Emote("laugh", "\u263A"),
			new Emote("cry", "\u2602"),
			new Emote("shrug", "?"),
			new Emote("facepalm", "\u2639"),
			new Emote("thumbs_up", "\u2714"),
			new Emote("point", "\u261B"),
			new Emote("salute", "\u2691"),
			new Emote("bow", "\u2193"),
			new Emote("wave", "\u270B"),
			new Emote("clap", "\u2726"),
			new Emote("t_pose", "T"),
			new Emote("sleepy", "z"),
			new Emote("sit", "\u2302")
	);

	private Emotes() {
	}

	public static int pages() {
		return (ALL.size() + PER_PAGE - 1) / PER_PAGE;
	}

	/** Wheel order: favourites first, so they fill the first page(s). */
	public static Emote get(int page, int slot) {
		List<Emote> order = Favorites.ordered();
		int i = page * PER_PAGE + slot;
		return i >= 0 && i < order.size() ? order.get(i) : null;
	}

	public static boolean exists(String id) {
		for (Emote e : ALL) {
			if (e.id().equals(id)) return true;
		}
		return false;
	}
}
