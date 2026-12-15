package dev.emotewheel;

import java.util.HashMap;
import java.util.Iterator;
import java.util.Map;
import java.util.UUID;

import com.zigythebird.playeranim.animation.PlayerAnimResources;
import com.zigythebird.playeranim.animation.PlayerAnimationController;
import com.zigythebird.playeranim.api.PlayerAnimationAccess;
import com.zigythebird.playeranimcore.animation.Animation;
import com.zigythebird.playeranimcore.animation.layered.modifier.AbstractFadeModifier;
import com.zigythebird.playeranimcore.easing.EasingType;

import net.fabricmc.fabric.api.client.networking.v1.ClientPlayNetworking;

import net.minecraft.client.CameraType;
import net.minecraft.client.Minecraft;
import net.minecraft.client.Options;
import net.minecraft.client.player.AbstractClientPlayer;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.resources.Identifier;

import dev.emotewheel.net.PlayEmotePayload;

/**
 * Plays emotes on players (yourself and others) and keeps them playing while the player is in view.
 */
public final class EmotePlayer {
	private static final int FADE_IN = 5;
	private static final int FADE_OUT = 7;

	/** Who should be emoting what. Includes the local player. */
	private static final Map<UUID, String> WANTED = new HashMap<>();
	/** Which controller we last started an emote on, so we notice when a player is re-created (left/re-entered view). */
	private static final Map<UUID, PlayerAnimationController> STARTED_ON = new HashMap<>();
	/** Ticks each player has been emoting, for particle timing. */
	private static final Map<UUID, Integer> AGE = new HashMap<>();

	// local player state
	private static String localEmote = null;
	private static double startX, startY, startZ;
	private static CameraType cameraBefore = null;
	private static int graceTicks = 0;

	private EmotePlayer() {
	}

	public static String localEmote() {
		return localEmote;
	}

	// ------------------------------------------------------------------ local player

	public static void playLocal(String emoteId) {
		Minecraft mc = Minecraft.getInstance();
		LocalPlayer player = mc.player;
		if (player == null || !Emotes.exists(emoteId)) return;

		localEmote = emoteId;
		startX = player.getX();
		startY = player.getY();
		startZ = player.getZ();
		graceTicks = 6;
		WANTED.put(player.getUUID(), emoteId);
		STARTED_ON.remove(player.getUUID());
		AGE.remove(player.getUUID());
		start(player, emoteId);

		// Swing the camera round so you can watch yourself dance (like Lunar / Essential)
		if (cameraBefore == null) cameraBefore = mc.options.getCameraType();
		mc.options.setCameraType(CameraType.THIRD_PERSON_FRONT);

		send(emoteId);
	}

	public static void stopLocal() {
		Minecraft mc = Minecraft.getInstance();
		if (localEmote == null) return;
		localEmote = null;
		if (mc.player != null) {
			WANTED.remove(mc.player.getUUID());
			STARTED_ON.remove(mc.player.getUUID());
			fadeOut(mc.player);
		}
		if (cameraBefore != null) {
			mc.options.setCameraType(cameraBefore);
			cameraBefore = null;
		}
		send("");
	}

	private static void send(String emote) {
		// Always try: on a server without the plugin the packet is simply ignored.
		if (Minecraft.getInstance().getConnection() != null) {
			ClientPlayNetworking.send(new PlayEmotePayload(emote));
		}
	}

	// ------------------------------------------------------------------ other players

	public static void onRemoteEmote(UUID uuid, String emote) {
		Minecraft mc = Minecraft.getInstance();
		if (mc.player != null && mc.player.getUUID().equals(uuid)) return; // our own echo
		if (emote == null || emote.isEmpty()) {
			WANTED.remove(uuid);
			STARTED_ON.remove(uuid);
			AbstractClientPlayer p = find(uuid);
			if (p != null) fadeOut(p);
		} else if (Emotes.exists(emote)) {
			WANTED.put(uuid, emote);
			STARTED_ON.remove(uuid);
			AGE.remove(uuid);
		}
	}

	// ------------------------------------------------------------------ tick

	public static void tick(Minecraft mc) {
		if (mc.level == null || mc.player == null) return;

		if (localEmote != null) {
			if (shouldCancel(mc)) {
				stopLocal();
			}
		}

		// (re)start emotes for players that just came into view
		Iterator<Map.Entry<UUID, String>> it = WANTED.entrySet().iterator();
		while (it.hasNext()) {
			Map.Entry<UUID, String> e = it.next();
			AbstractClientPlayer p = find(e.getKey());
			if (p == null) continue;
			PlayerAnimationController c = controller(p);
			if (c == null) continue;
			if (STARTED_ON.get(e.getKey()) != c || !c.isActive()) {
				start(p, e.getValue());
			}
			int age = AGE.merge(e.getKey(), 1, Integer::sum);
			EmoteParticles.tick(p, e.getValue(), age);
		}
	}

	private static boolean shouldCancel(Minecraft mc) {
		LocalPlayer p = mc.player;
		if (p == null || !p.isAlive()) return true;
		if (graceTicks > 0) {
			graceTicks--;
			return false;
		}
		if (mc.screen == null) {
			Options o = mc.options;
			if (o.keyUp.isDown() || o.keyDown.isDown() || o.keyLeft.isDown() || o.keyRight.isDown()
					|| o.keyJump.isDown() || o.keyShift.isDown() || o.keyAttack.isDown() || o.keyUse.isDown()) {
				return true;
			}
		}
		if (p.hurtTime > 0 || p.isPassenger() || p.isSwimming() || p.isFallFlying()) return true;
		double dx = p.getX() - startX, dy = p.getY() - startY, dz = p.getZ() - startZ;
		return dx * dx + dz * dz > 0.6 * 0.6 || Math.abs(dy) > 1.5;
	}

	public static void reset() {
		WANTED.clear();
		STARTED_ON.clear();
		AGE.clear();
		localEmote = null;
		if (cameraBefore != null) {
			Minecraft.getInstance().options.setCameraType(cameraBefore);
			cameraBefore = null;
		}
	}

	// ------------------------------------------------------------------ animation helpers

	private static void start(AbstractClientPlayer player, String emoteId) {
		PlayerAnimationController c = controller(player);
		if (c == null) return;
		Animation anim = PlayerAnimResources.getAnimation(id(emoteId));
		if (anim == null) {
			EmoteWheelClient.LOGGER.warn("Emote animation {} is missing", emoteId);
			return;
		}
		c.replaceAnimationWithFade(AbstractFadeModifier.standardFadeIn(FADE_IN, EasingType.EASE_IN_OUT_SINE), anim, true);
		STARTED_ON.put(player.getUUID(), c);
	}

	private static void fadeOut(AbstractClientPlayer player) {
		PlayerAnimationController c = controller(player);
		if (c == null || !c.isActive()) return;
		Animation stop = PlayerAnimResources.getAnimation(id("stop"));
		if (stop != null) {
			c.replaceAnimationWithFade(AbstractFadeModifier.standardFadeIn(FADE_OUT, EasingType.EASE_IN_OUT_SINE), stop, false);
		} else {
			c.stop();
		}
	}

	private static PlayerAnimationController controller(AbstractClientPlayer player) {
		try {
			return (PlayerAnimationController) PlayerAnimationAccess.getPlayerAnimationLayer(player, EmoteWheelClient.LAYER);
		} catch (RuntimeException e) {
			return null;
		}
	}

	private static AbstractClientPlayer find(UUID uuid) {
		Minecraft mc = Minecraft.getInstance();
		if (mc.level == null) return null;
		for (AbstractClientPlayer p : mc.level.players()) {
			if (p.getUUID().equals(uuid)) return p;
		}
		return null;
	}

	private static Identifier id(String path) {
		return Identifier.fromNamespaceAndPath(EmoteWheelClient.MOD_ID, path);
	}
}
