package dev.emotewheel;

import org.joml.Matrix3x2fStack;
import org.lwjgl.glfw.GLFW;

import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.client.input.KeyEvent;
import net.minecraft.client.input.MouseButtonEvent;
import net.minecraft.client.renderer.RenderPipelines;
import net.minecraft.client.resources.sounds.SimpleSoundInstance;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.sounds.SoundEvents;

/**
 * Fortnite-style emote wheel: 6 rounded segments around a hollow centre.
 * HOLD the key, point at an emote, let go to play it (or click). Scroll for the next page.
 */
public class EmoteWheelScreen extends Screen {
	private static final Identifier SEGMENT = tex("segment");
	private static final Identifier SEGMENT_HOVER = tex("segment_hover");
	private static final Identifier CENTER = tex("center");
	private static final Identifier GLOW = tex("glow");
	private static final Identifier POINTER = tex("pointer");
	private static final int TEX = 256;          // segment textures are 256x256, wheel outer radius 126 px
	private static final float TEX_OUTER = 126f;
	private static final float TEX_INNER = 58f;  // inner radius in the texture
	private static final int SLOTS = Emotes.PER_PAGE;

	private static int page = 0; // remembered between openings

	private final long openedAt = System.nanoTime();
	private long lastFrame = System.nanoTime();
	private int hovered = -1;
	private final float[] pop = new float[SLOTS];
	private float pageAnim = 0f; // -1..1, slides in after a page change
	private boolean done = false;

	public EmoteWheelScreen() {
		super(Component.translatable("screen.emotewheel.title"));
	}

	private static Identifier tex(String name) {
		return Identifier.fromNamespaceAndPath(EmoteWheelClient.MOD_ID, "textures/gui/" + name + ".png");
	}

	@Override
	public boolean isPauseScreen() {
		return false;
	}

	private float radius() {
		return Math.max(60f, Math.min(118f, Math.min(this.width, this.height) / 2f - 26f));
	}

	private float openProgress() {
		return openProgress(0f);
	}

	/** delayMs lets each segment pop in a little after the previous one. Ease-out-back for a bouncy pop. */
	private float openProgress(float delayMs) {
		float t = ((System.nanoTime() - openedAt) / 1e6f - delayMs) / 190f;
		t = Math.max(0f, Math.min(1f, t));
		float c1 = 1.70158f, c3 = c1 + 1f;
		float u = t - 1f;
		return 1f + c3 * u * u * u + c1 * u * u;
	}

	private int slotAt(double mx, double my) {
		float r = radius();
		double dx = mx - this.width / 2.0;
		double dy = my - this.height / 2.0;
		double dist = Math.sqrt(dx * dx + dy * dy);
		if (dist < r * (TEX_INNER / TEX_OUTER) * 0.75) return -1; // middle = "stop / cancel"
		double ang = Math.toDegrees(Math.atan2(dx, -dy));
		if (ang < 0) ang += 360;
		int slot = (int) (ang / (360.0 / SLOTS)) % SLOTS;
		return Emotes.get(page, slot) == null ? -1 : slot;
	}

	@Override
	public void renderBackground(GuiGraphics graphics, int mouseX, int mouseY, float partialTick) {
		// light tint only, so you can still see the world (no blur)
		graphics.fillGradient(0, 0, this.width, this.height, 0x30000000, 0x50000000);
	}

	@Override
	public void render(GuiGraphics graphics, int mouseX, int mouseY, float partialTick) {
		super.render(graphics, mouseX, mouseY, partialTick);

		long now = System.nanoTime();
		float dt = Math.min(0.1f, (now - lastFrame) / 1e9f);
		lastFrame = now;

		int newHover = slotAt(mouseX, mouseY);
		hovered = newHover;
		for (int i = 0; i < SLOTS; i++) {
			float target = i == hovered ? 1f : 0f;
			pop[i] += (target - pop[i]) * Math.min(1f, dt * 18f);
		}
		pageAnim += (0f - pageAnim) * Math.min(1f, dt * 14f);

		float cx = this.width / 2f;
		float cy = this.height / 2f;
		float r = radius();
		float open = openProgress();

		Matrix3x2fStack pose = graphics.pose();

		// segments (glow first so it sits behind)
		for (int i = 0; i < SLOTS; i++) {
			float segOpen = openProgress(i * 28f);
			if (segOpen <= 0f) continue;
			Emotes.Emote emote = Emotes.get(page, i);
			float angle = (float) Math.toRadians(i * (360.0 / SLOTS) + pageAnim * 25f);
			float grow = (0.6f + 0.4f * segOpen) * (1f + 0.07f * pop[i]);
			pose.pushMatrix();
			pose.translate(cx, cy);
			pose.rotate(angle);
			pose.scale(r / TEX_OUTER * grow);
			if (pop[i] > 0.05f && emote != null) {
				graphics.blit(RenderPipelines.GUI_TEXTURED, GLOW, -TEX / 2, -TEX / 2, 0f, 0f, TEX, TEX, TEX, TEX);
			}
			Identifier t = (i == hovered && emote != null) ? SEGMENT_HOVER : SEGMENT;
			graphics.blit(RenderPipelines.GUI_TEXTURED, t, -TEX / 2, -TEX / 2, 0f, 0f, TEX, TEX, TEX, TEX);
			pose.popMatrix();
		}

		// labels
		float labelR = r * ((TEX_INNER + TEX_OUTER) / 2f / TEX_OUTER);
		for (int i = 0; i < SLOTS; i++) {
			Emotes.Emote emote = Emotes.get(page, i);
			if (emote == null) continue;
			float segOpen = openProgress(i * 28f + 60f);
			if (segOpen <= 0.05f) continue;
			double a = Math.toRadians((i + 0.5) * (360.0 / SLOTS) + pageAnim * 25f);
			float grow = (0.6f + 0.4f * segOpen) * (1f + 0.07f * pop[i]);
			float lx = cx + (float) Math.sin(a) * labelR * grow;
			float ly = cy - (float) Math.cos(a) * labelR * grow;
			int color = i == hovered ? 0xFFFFFFFF : 0xFFD0D6E0;

			pose.pushMatrix();
			pose.translate(lx, ly);
			pose.scale(2.4f + 0.4f * pop[i]);
			graphics.drawCenteredString(this.font, emote.icon(), 0, -8, i == hovered ? 0xFFFFE066 : 0xFFAFC4E0);
			pose.popMatrix();

			Component name = Favorites.is(emote.id())
					? Component.literal("\u2605 ").append(Component.translatable(emote.translationKey()))
					: Component.translatable(emote.translationKey());
			float s = this.font.width(name) > r * 0.62f ? 0.75f : 1f;
			pose.pushMatrix();
			pose.translate(lx, ly + 7);
			pose.scale(s);
			graphics.drawCenteredString(this.font, name, 0, 0, color);
			pose.popMatrix();
		}

		// centre disc
		float centerR = r * open * (TEX_INNER / TEX_OUTER) * 0.86f;
		pose.pushMatrix();
		pose.translate(cx, cy);
		pose.scale(centerR / 64f);
		graphics.blit(RenderPipelines.GUI_TEXTURED, CENTER, -64, -64, 0f, 0f, 128, 128, 128, 128);
		pose.popMatrix();

		// pointer on the centre rim, aiming at the mouse
		double mdx = mouseX - cx, mdy = mouseY - cy;
		if (mdx * mdx + mdy * mdy > 36) {
			float ang = (float) Math.atan2(mdx, -mdy);
			pose.pushMatrix();
			pose.translate(cx, cy);
			pose.rotate(ang);
			pose.translate(0f, -centerR - 1f);
			pose.scale(0.38f * open);
			graphics.blit(RenderPipelines.GUI_TEXTURED, POINTER, -16, -28, 0f, 0f, 32, 32, 32, 32);
			pose.popMatrix();
		}

		Emotes.Emote focus = hovered >= 0 ? Emotes.get(page, hovered) : null;
		int cyText = (int) cy;
		if (focus != null) {
			Component fname = Component.translatable(focus.translationKey());
			float fs = Math.min(1.5f, centerR * 1.7f / Math.max(1, this.font.width(fname)));
			pose.pushMatrix();
			pose.translate(cx, cy - 9);
			pose.scale(fs);
			graphics.drawCenteredString(this.font, fname, 0, -4, 0xFFFFFFFF);
			pose.popMatrix();
			graphics.drawCenteredString(this.font, Component.translatable("screen.emotewheel.release"), (int) cx, cyText + 6, 0xFF9AA4B2);
			graphics.drawCenteredString(this.font, Component.translatable(Favorites.is(focus.id())
					? "screen.emotewheel.unfav" : "screen.emotewheel.fav"), (int) cx, cyText + 17, 0xFFE8C860);
		} else if (EmotePlayer.localEmote() != null) {
			graphics.drawCenteredString(this.font, Component.translatable("screen.emotewheel.stop"), (int) cx, cyText - 4, 0xFFFF8080);
		} else {
			graphics.drawCenteredString(this.font, Component.translatable("screen.emotewheel.pick"), (int) cx, cyText - 4, 0xFFD0D6E0);
		}

		// page dots + hint
		int pages = Emotes.pages();
		if (pages > 1) {
			int dotsY = (int) (cy + r + 12);
			int total = pages * 10 - 4;
			int x0 = (int) cx - total / 2;
			for (int p = 0; p < pages; p++) {
				int x = x0 + p * 10;
				graphics.fill(x, dotsY, x + 6, dotsY + 6, p == page ? 0xFFFFFFFF : 0x80FFFFFF);
			}
			graphics.drawCenteredString(this.font, "\u25C0", x0 - 12, dotsY - 1, 0xFFB8C2D0);
			graphics.drawCenteredString(this.font, "\u25B6", x0 + total + 11, dotsY - 1, 0xFFB8C2D0);
			graphics.drawCenteredString(this.font, Component.translatable("screen.emotewheel.scroll", page + 1, pages),
					(int) cx, dotsY + 11, 0xFFB8C2D0);
		}
	}

	// ------------------------------------------------------------------ input

	private void choose(int slot) {
		if (done) return;
		done = true;
		Emotes.Emote emote = slot >= 0 ? Emotes.get(page, slot) : null;
		this.onClose();
		if (emote != null) {
			EmotePlayer.playLocal(emote.id());
			click(1.0f);
		} else if (EmotePlayer.localEmote() != null) {
			EmotePlayer.stopLocal();
			click(0.8f);
		}
	}

	private void click(float pitch) {
		if (this.minecraft != null) {
			this.minecraft.getSoundManager().play(SimpleSoundInstance.forUI(SoundEvents.UI_BUTTON_CLICK, pitch));
		}
	}

	@Override
	public boolean mouseClicked(MouseButtonEvent event, boolean doubleClick) {
		if (event.button() == GLFW.GLFW_MOUSE_BUTTON_LEFT) {
			choose(slotAt(event.x(), event.y()));
			return true;
		}
		if (event.button() == GLFW.GLFW_MOUSE_BUTTON_RIGHT) {
			int slot = slotAt(event.x(), event.y());
			Emotes.Emote e = slot >= 0 ? Emotes.get(page, slot) : null;
			if (e != null) {
				boolean fav = Favorites.toggle(e.id());
				click(fav ? 1.8f : 0.7f);
			} else {
				this.onClose();
			}
			return true;
		}
		return super.mouseClicked(event, doubleClick);
	}

	@Override
	public boolean mouseScrolled(double mouseX, double mouseY, double scrollX, double scrollY) {
		int pages = Emotes.pages();
		if (pages > 1 && scrollY != 0) {
			int dir = scrollY < 0 ? 1 : -1;
			page = Math.floorMod(page + dir, pages);
			pageAnim = -dir;
			click(1.4f);
			return true;
		}
		return super.mouseScrolled(mouseX, mouseY, scrollX, scrollY);
	}

	@Override
	public boolean keyPressed(KeyEvent event) {
		int key = event.key();
		if (key >= GLFW.GLFW_KEY_1 && key <= GLFW.GLFW_KEY_6) {
			int slot = key - GLFW.GLFW_KEY_1;
			if (Emotes.get(page, slot) != null) choose(slot);
			return true;
		}
		return super.keyPressed(event);
	}

	@Override
	public boolean keyReleased(KeyEvent event) {
		if (EmoteWheelClient.openWheel.matches(event)) {
			// Hold B, point at an emote, let go. Letting go on nothing just closes the wheel.
			if (hovered >= 0) {
				choose(hovered);
			} else {
				this.onClose();
			}
			return true;
		}
		return super.keyReleased(event);
	}
}
