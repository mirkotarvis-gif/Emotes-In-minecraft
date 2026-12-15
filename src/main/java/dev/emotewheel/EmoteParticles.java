package dev.emotewheel;

import java.util.HashMap;
import java.util.Map;

import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.client.player.AbstractClientPlayer;
import net.minecraft.core.particles.ParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.util.RandomSource;

/** Particles that some emotes give off (client-side, shown on every player doing that emote). */
public final class EmoteParticles {
	/** Where on the body the particles come from. */
	private enum Spot { HEAD, ABOVE_HEAD, FACE, HANDS, FEET, AROUND }

	private record Fx(ParticleOptions type, Spot spot, int every, int count, double speed, double rise) {
	}

	private static final Map<String, Fx> FX = new HashMap<>();

	static {
		// music notes for the dances
		Fx notes = new Fx(ParticleTypes.NOTE, Spot.ABOVE_HEAD, 10, 1, 0, 0);
		for (String d : new String[]{"side_bounce", "floss", "hype_punch", "side_swing", "squat_shuffle",
				"freestyle", "default_dance", "disco", "air_guitar", "robot"}) {
			FX.put(d, notes);
		}
		FX.put("cloud_walk", new Fx(ParticleTypes.CLOUD, Spot.FEET, 3, 2, 0.02, 0.01));       // Goosebumps clouds
		FX.put("scuba", new Fx(ParticleTypes.BUBBLE_POP, Spot.FACE, 3, 2, 0.03, 0.04));      // bubbles
		FX.put("heart_hands", new Fx(ParticleTypes.HEART, Spot.HANDS, 8, 1, 0, 0.05));
		FX.put("cheer", new Fx(ParticleTypes.TOTEM_OF_UNDYING, Spot.AROUND, 2, 3, 0.25, 0.25));
		FX.put("cry", new Fx(ParticleTypes.FALLING_WATER, Spot.FACE, 2, 2, 0.0, 0));
		FX.put("laugh", new Fx(ParticleTypes.HAPPY_VILLAGER, Spot.HEAD, 4, 2, 0.02, 0.02));
		FX.put("dab", new Fx(ParticleTypes.CRIT, Spot.HANDS, 3, 3, 0.15, 0.05));
		FX.put("headbang", new Fx(ParticleTypes.ELECTRIC_SPARK, Spot.HEAD, 2, 3, 0.15, 0.05));
		FX.put("raise_the_roof", new Fx(ParticleTypes.FIREWORK, Spot.ABOVE_HEAD, 4, 2, 0.05, 0.05));
		FX.put("jumping_jacks", new Fx(ParticleTypes.CLOUD, Spot.FEET, 6, 3, 0.04, 0.0));
		FX.put("sleepy", new Fx(ParticleTypes.CLOUD, Spot.ABOVE_HEAD, 14, 1, 0.0, 0.02));
		FX.put("zombie", new Fx(ParticleTypes.SMOKE, Spot.AROUND, 4, 1, 0.01, 0.02));
		FX.put("facepalm", new Fx(ParticleTypes.ANGRY_VILLAGER, Spot.ABOVE_HEAD, 25, 1, 0, 0));
		FX.put("chicken", new Fx(ParticleTypes.POOF, Spot.FEET, 6, 1, 0.02, 0.0));
	}

	private EmoteParticles() {
	}

	public static void tick(AbstractClientPlayer player, String emote, int age) {
		Fx fx = FX.get(emote);
		if (fx == null || age % fx.every() != 0) return;
		if (!(player.level() instanceof ClientLevel level)) return;
		if (player.isInvisible()) return;

		RandomSource rnd = player.getRandom();
		double yaw = Math.toRadians(player.yBodyRot);
		double fwdX = -Math.sin(yaw), fwdZ = Math.cos(yaw);   // facing direction
		double rightX = -fwdZ, rightZ = fwdX;                  // player's right
		double x = player.getX(), y = player.getY(), z = player.getZ();

		for (int i = 0; i < fx.count(); i++) {
			double px = x, py = y, pz = z;
			switch (fx.spot()) {
				case HEAD -> py += 1.7 + rnd.nextDouble() * 0.3;
				case ABOVE_HEAD -> {
					py += 2.2;
					px += (rnd.nextDouble() - 0.5) * 0.6;
					pz += (rnd.nextDouble() - 0.5) * 0.6;
				}
				case FACE -> {
					py += 1.55;
					px += fwdX * 0.3 + (rnd.nextDouble() - 0.5) * 0.15;
					pz += fwdZ * 0.3 + (rnd.nextDouble() - 0.5) * 0.15;
				}
				case HANDS -> {
					double side = rnd.nextBoolean() ? 0.35 : -0.35;
					py += 1.3 + rnd.nextDouble() * 0.4;
					px += fwdX * 0.35 + rightX * side;
					pz += fwdZ * 0.35 + rightZ * side;
				}
				case FEET -> {
					py += 0.05;
					px += (rnd.nextDouble() - 0.5) * 0.7;
					pz += (rnd.nextDouble() - 0.5) * 0.7;
				}
				case AROUND -> {
					py += 0.3 + rnd.nextDouble() * 1.6;
					px += (rnd.nextDouble() - 0.5) * 1.0;
					pz += (rnd.nextDouble() - 0.5) * 1.0;
				}
			}
			double s = fx.speed();
			double vx = (rnd.nextDouble() - 0.5) * 2 * s;
			double vy = fx.rise() + (rnd.nextDouble() - 0.5) * s;
			double vz = (rnd.nextDouble() - 0.5) * 2 * s;
			if (fx.type() == ParticleTypes.NOTE) {
				vx = rnd.nextInt(25) / 24.0; // note colour
				vy = 0;
				vz = 0;
			}
			level.addParticle(fx.type(), px, py, pz, vx, vy, vz);
		}
	}
}
