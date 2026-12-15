package dev.emotewheel.net;

import java.util.UUID;

import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.Identifier;

/**
 * Server -> client: "player P is now doing emote X" (empty string = stopped).
 * Wire format (what the Paper plugin writes): UUID as two longs, then VarInt length + UTF-8 bytes.
 */
public record EmoteSyncPayload(UUID player, String emote) implements CustomPacketPayload {
	public static final Type<EmoteSyncPayload> TYPE = new Type<>(Identifier.fromNamespaceAndPath("emotewheel", "sync"));
	public static final StreamCodec<FriendlyByteBuf, EmoteSyncPayload> CODEC = CustomPacketPayload.codec(EmoteSyncPayload::write, EmoteSyncPayload::new);

	public EmoteSyncPayload(FriendlyByteBuf buf) {
		this(buf.readUUID(), buf.readUtf(64));
	}

	public void write(FriendlyByteBuf buf) {
		buf.writeUUID(this.player);
		buf.writeUtf(this.emote, 64);
	}

	@Override
	public Type<? extends CustomPacketPayload> type() {
		return TYPE;
	}
}
