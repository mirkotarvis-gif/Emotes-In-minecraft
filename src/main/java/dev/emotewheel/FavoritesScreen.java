package dev.emotewheel;

import java.util.List;

import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.components.Button;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.network.chat.Component;

/**
 * Settings screen (opened from Mod Menu): click an emote to star / unstar it.
 * Starred emotes go to the first page of the wheel.
 */
public class FavoritesScreen extends Screen {
	private static final int COLS = 3;
	private static final int BTN_W = 120;
	private static final int BTN_H = 20;
	private static final int GAP = 4;

	private final Screen parent;
	private int page = 0;

	public FavoritesScreen(Screen parent) {
		super(Component.translatable("screen.emotewheel.favorites"));
		this.parent = parent;
	}

	private int rows() {
		return Math.max(1, (this.height - 100) / (BTN_H + GAP));
	}

	private int perPage() {
		return rows() * COLS;
	}

	private int pages() {
		return Math.max(1, (Emotes.ALL.size() + perPage() - 1) / perPage());
	}

	private static Component label(Emotes.Emote e) {
		Component name = Component.translatable(e.translationKey());
		return Favorites.is(e.id())
				? Component.literal("§6★ ").append(name)
				: Component.literal("§8☆ §r").append(name);
	}

	@Override
	protected void init() {
		page = Math.min(page, pages() - 1);
		List<Emotes.Emote> all = Emotes.ALL;
		int totalW = COLS * BTN_W + (COLS - 1) * GAP;
		int x0 = (this.width - totalW) / 2;
		int y0 = 40;
		int start = page * perPage();
		int end = Math.min(all.size(), start + perPage());
		for (int i = start; i < end; i++) {
			Emotes.Emote e = all.get(i);
			int idx = i - start;
			int x = x0 + (idx % COLS) * (BTN_W + GAP);
			int y = y0 + (idx / COLS) * (BTN_H + GAP);
			this.addRenderableWidget(Button.builder(label(e), b -> {
				Favorites.toggle(e.id());
				b.setMessage(label(e));
			}).bounds(x, y, BTN_W, BTN_H).build());
		}

		int by = this.height - 32;
		if (pages() > 1) {
			this.addRenderableWidget(Button.builder(Component.literal("<"), b -> {
				page = Math.floorMod(page - 1, pages());
				this.rebuildWidgets();
			}).bounds(this.width / 2 - 154, by, 40, BTN_H).build());
			this.addRenderableWidget(Button.builder(Component.literal(">"), b -> {
				page = Math.floorMod(page + 1, pages());
				this.rebuildWidgets();
			}).bounds(this.width / 2 + 114, by, 40, BTN_H).build());
		}
		this.addRenderableWidget(Button.builder(Component.translatable("gui.done"), b -> this.onClose())
				.bounds(this.width / 2 - 100, by, 200, BTN_H).build());
	}

	@Override
	public void render(GuiGraphics graphics, int mouseX, int mouseY, float partialTick) {
		super.render(graphics, mouseX, mouseY, partialTick);
		graphics.drawCenteredString(this.font, this.title, this.width / 2, 12, 0xFFFFFFFF);
		graphics.drawCenteredString(this.font, Component.translatable("screen.emotewheel.favorites.hint"),
				this.width / 2, 24, 0xFFA0A8B4);
		if (pages() > 1) {
			graphics.drawCenteredString(this.font, (page + 1) + " / " + pages(), this.width / 2, this.height - 44, 0xFFA0A8B4);
		}
	}

	@Override
	public void onClose() {
		if (this.minecraft != null) this.minecraft.setScreen(this.parent);
	}
}
