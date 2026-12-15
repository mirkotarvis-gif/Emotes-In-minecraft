import math, cairocffi as cairo, sys
OUT = sys.argv[1]
S, C = 256, 128.0
RO, RI, GAP, RC = 126.0, 58.0, 2.6, 9.0

def segment(path, top, bottom, border, glow=False):
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, S, S)
    ctx = cairo.Context(surf)
    a0, a1 = math.radians(-90), math.radians(-30)
    d = GAP + RC
    ro, ri = RO - RC, RI + RC
    def pt(r, a): return C + r * math.cos(a), C + r * math.sin(a)
    ctx.new_path()
    ctx.arc(C, C, ro, a0 + math.asin(d / ro), a1 - math.asin(d / ro))
    ctx.line_to(*pt(ri, a1 - math.asin(d / ri)))
    ctx.arc_negative(C, C, ri, a1 - math.asin(d / ri), a0 + math.asin(d / ri))
    ctx.close_path()
    grad = cairo.RadialGradient(C, C, RI, C, C, RO)
    grad.add_color_stop_rgba(0, *bottom)
    grad.add_color_stop_rgba(1, *top)
    ctx.set_source(grad)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.set_line_width(2 * RC)
    ctx.fill_preserve(); ctx.stroke_preserve()
    # thin border just inside the rounded edge
    ctx.set_line_width(2 * RC - 2.4)
    ctx.set_operator(cairo.OPERATOR_ATOP)
    ctx.set_source_rgba(*border)
    ctx.set_line_width(2 * RC + 0.1)
    ctx.stroke()
    ctx.set_operator(cairo.OPERATOR_OVER)
    # re-fill interior to leave only a ~1.2px border ring
    ctx.new_path()
    ctx.arc(C, C, ro, a0 + math.asin(d / ro), a1 - math.asin(d / ro))
    ctx.line_to(*pt(ri, a1 - math.asin(d / ri)))
    ctx.arc_negative(C, C, ri, a1 - math.asin(d / ri), a0 + math.asin(d / ri))
    ctx.close_path()
    ctx.set_source(grad)
    ctx.set_line_width(2 * RC - 2.4)
    ctx.fill_preserve(); ctx.stroke()
    surf.write_to_png(path)

segment(OUT + "/segment.png", (0.22, 0.24, 0.30, 0.88), (0.12, 0.13, 0.17, 0.84), (1, 1, 1, 0.22))
segment(OUT + "/segment_hover.png", (0.38, 0.70, 1.00, 0.97), (0.13, 0.36, 0.85, 0.95), (0.92, 0.97, 1, 1.0))

surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, 128, 128)
ctx = cairo.Context(surf)
ctx.arc(64, 64, 62, 0, 2 * math.pi)
g = cairo.RadialGradient(64, 54, 4, 64, 64, 62)
g.add_color_stop_rgba(0, 0.17, 0.19, 0.24, 0.90); g.add_color_stop_rgba(1, 0.09, 0.10, 0.13, 0.90)
ctx.set_source(g); ctx.fill_preserve()
ctx.set_source_rgba(1, 1, 1, 0.18); ctx.set_line_width(1.6); ctx.stroke()
surf.write_to_png(OUT + "/center.png")

# mod icon
surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, 128, 128)
ctx = cairo.Context(surf)
ctx.rectangle(0, 0, 128, 128); ctx.set_source_rgb(0.08, 0.10, 0.14); ctx.fill()
for i in range(6):
    a0 = math.radians(-90 + i * 60 + 4); a1 = math.radians(-90 + (i + 1) * 60 - 4)
    ctx.new_path(); ctx.arc(64, 64, 56, a0, a1); ctx.arc_negative(64, 64, 26, a1, a0); ctx.close_path()
    ctx.set_source_rgba(*((0.3, 0.62, 1.0, 1) if i == 1 else (0.32, 0.35, 0.42, 1))); ctx.fill()
surf.write_to_png(OUT + "/../../icon.png")

# hover glow (soft halo behind the hovered segment)
surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, S, S)
ctx = cairo.Context(surf)
a0, a1 = math.radians(-90 + 3), math.radians(-30 - 3)
for k in range(14, 0, -1):
    ctx.new_path()
    ctx.arc(C, C, RO + k * 0.6, a0, a1)
    ctx.arc_negative(C, C, max(RI - k * 0.6, 1), a1, a0)
    ctx.close_path()
    ctx.set_source_rgba(0.35, 0.65, 1.0, 0.035)
    ctx.set_line_width(k * 1.6)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.stroke()
surf.write_to_png(OUT + "/glow.png")

# pointer: small rounded triangle pointing up (towards the mouse), drawn on the centre rim
surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, 32, 32)
ctx = cairo.Context(surf)
ctx.move_to(16, 4); ctx.line_to(27, 24); ctx.line_to(5, 24); ctx.close_path()
ctx.set_line_join(cairo.LINE_JOIN_ROUND); ctx.set_line_width(4)
ctx.set_source_rgba(0.55, 0.78, 1.0, 1.0); ctx.fill_preserve(); ctx.stroke()
surf.write_to_png(OUT + "/pointer.png")
