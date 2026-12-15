package dev.emotewheel;

import org.lwjgl.glfw.GLFW;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

import com.mojang.blaze3d.platform.InputConstants;
import com.zigythebird.playeranim.animation.PlayerAnimationController;
import com.zigythebird.playeranim.api.PlayerAnimationFactory;
import com.zigythebird.playeranimcore.enums.PlayState;

import net.fabricmc.api.ClientModInitializer;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.fabricmc.fabric.api.client.keybinding.v1.KeyBindingHelper;
import net.fabricmc.fabric.api.client.networking.v1.ClientPlayConnectionEvents;
import net.fabricmc.fabric.api.client.networking.v1.ClientPlayNetworking;
import net.fabricmc.fabric.api.networking.v1.PayloadTypeRegistry;

import net.minecraft.client.KeyMapping;
import net.minecraft.client.Minecraft;
import net.minecraft.resources.Identifier;

import dev.emotewheel.net.EmoteSyncPayload;
import dev.emotewheel.net.PlayEmotePayload;

public class EmoteWheelClient implements ClientModInitializer {
	public static final String MOD_ID = "emotewheel";
	public static final Logger LOGGER = LoggerFactory.getLogger("EmoteWheel");
	/** Our own animation layer on every player. Priority above most other animation mods. */
	public static final Identifier LAYER = Identifier.fromNamespaceAndPath(MOD_ID, "emote");

	public static final KeyMapping.Category CATEGORY = KeyMapping.Category.register(Identifier.fromNamespaceAndPath(MOD_ID, "emotes"));
	/** Default B, can be changed in Options > Controls > Key Binds. */
	public static KeyMapping openWheel;

	@Override
	public void onInitializeClient() {
		// networking (same channel names the Paper plugin uses)
		PayloadTypeRegistry.playC2S().register(PlayEmotePayload.TYPE, PlayEmotePayload.CODEC);
		PayloadTypeRegistry.playS2C().register(EmoteSyncPayload.TYPE, EmoteSyncPayload.CODEC);
		ClientPlayNetworking.registerGlobalReceiver(EmoteSyncPayload.TYPE,
				(payload, context) -> EmotePlayer.onRemoteEmote(payload.player(), payload.emote()));

		// animation layer for every player (you + everyone you can see)
		PlayerAnimationFactory.ANIMATION_DATA_FACTORY.registerFactory(LAYER, 1500,
				avatar -> new PlayerAnimationController(avatar, (controller, state, animSetter) -> PlayState.STOP));

		openWheel = KeyBindingHelper.registerKeyBinding(new KeyMapping(
				"key.emotewheel.open", InputConstants.Type.KEYSYM, GLFW.GLFW_KEY_B, CATEGORY));

		ClientTickEvents.END_CLIENT_TICK.register(client -> {
			while (openWheel.consumeClick()) {
				if (client.player != null && client.screen == null) {
					client.setScreen(new EmoteWheelScreen());
				}
			}
			EmotePlayer.tick(client);
		});

		ClientPlayConnectionEvents.DISCONNECT.register((handler, client) -> EmotePlayer.reset());
		ClientPlayConnectionEvents.JOIN.register((handler, sender, client) -> EmotePlayer.reset());

		LOGGER.info("Emote Wheel loaded - press B in game");
	}

	public static Minecraft mc() {
		return Minecraft.getInstance();
	}
}
