package dev.emotewheel.net;

import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.Identifier;

/**
 * Client -> server: "I started emote X" (empty string = I stopped).
 * Wire format (what the Paper plugin reads): VarInt length + UTF-8 bytes.
 */
public record PlayEmotePayload(String emote) implements CustomPacketPayload {
	public static final Type<PlayEmotePayload> TYPE = new Type<>(Identifier.fromNamespaceAndPath("emotewheel", "play"));
	public static final StreamCodec<FriendlyByteBuf, PlayEmotePayload> CODEC = CustomPacketPayload.codec(PlayEmotePayload::write, PlayEmotePayload::new);

	public PlayEmotePayload(FriendlyByteBuf buf) {
		this(buf.readUtf(64));
	}

	public void write(FriendlyByteBuf buf) {
		buf.writeUtf(this.emote, 64);
	}

	@Override
	public Type<? extends CustomPacketPayload> type() {
		return TYPE;
	}
}
