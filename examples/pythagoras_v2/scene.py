"""Two arrangements of the same four triangles, with a carpet as the opening problem."""

from manim import *
from manim_teacher.scene import TeachingScene


LONG, SHORT, DIAG = "#67C7FF", "#68E3B5", "#FFD477"
INK = "#243344"
O = 5.32 * LEFT + 1.05 * DOWN
A, B = 2.56, 1.92
L = A + B
CENTER = O + L * (RIGHT + UP) / 2
SHIFT = 6.16 * RIGHT
NE = (B * RIGHT + A * UP) / np.hypot(A, B)
NW = (A * LEFT + B * UP) / np.hypot(A, B)


def tex(value, color, center, size=47):
    return MathTex(value, color=color, font_size=size).move_to(center)


def corner(p, u, v, r=0.22):
    return VMobject(stroke_width=2.6).set_points_as_corners(
        [p + r * u, p + r * (u + v), p + r * v]
    )


def triangle(p, a, b):
    q, r = p + a * RIGHT, p + b * UP
    return VGroup(
        Polygon(p, q, r, stroke_width=0, fill_color=INK, fill_opacity=1),
        Line(p, q, color=LONG, stroke_width=4),
        Line(p, r, color=SHORT, stroke_width=4),
        Line(q, r, color=DIAG, stroke_width=4),
        corner(p, RIGHT, UP),
    )


def names(p, a, b, values):
    return VGroup(
        tex(values[0], LONG, p + a / 2 * RIGHT + 0.45 * DOWN),
        tex(values[1], SHORT, p + b / 2 * UP + 0.48 * LEFT),
        tex(values[2], DIAG, p + a / 2 * RIGHT + b / 2 * UP + 0.43 * NE),
    )


def angle_pair(p, a, b, shared=False):
    # A single arc and a double arc distinguish the two acute angles.
    x, y = p + a * RIGHT, p + b * UP
    theta = np.arctan2(b, a)
    first = Arc(0.52, PI - theta, theta, arc_center=x, stroke_width=3)
    second = VGroup(*[
        Arc(rad, 0 if shared else -PI / 2, PI / 2 - theta,
            arc_center=x if shared else y, stroke_width=2.5)
        for rad in (0.38, 0.49)
    ])
    return VGroup(first, second)


def area(center, side, color, angle=0):
    return Square(side, stroke_width=3, color=color, fill_opacity=0.22).rotate(
        angle
    ).move_to(center)


class CarpetDiagonal(TeachingScene):
    def construct(self):
        self.camera.background_color = BLACK
        p = 2.56 * LEFT + 0.91 * DOWN
        carpet = triangle(p, 2 * A, 2 * B)
        rim = VMobject(color=GREY_B, stroke_width=3).set_points_as_corners(
            [p + 2 * B * UP, p + 2 * (A * RIGHT + B * UP), p + 2 * A * RIGHT]
        )
        meters = names(p, 2 * A, 2 * B, (r"4\,\mathrm{m}", r"3\,\mathrm{m}", "?"))
        with self.narrate("carpet") as cue:
            self.play(Create(rim), Create(carpet[1]), Create(carpet[2]), run_time=1)
            cue.wait_until("size")
            self.play(Write(meters[0]), Write(meters[1]), run_time=0.9)
        with self.narrate("across"):
            self.play(Create(carpet[3]), run_time=1.2)
            self.play(FadeIn(meters[2]), run_time=0.4)

        letters = names(p, 2 * A, 2 * B, ("a", "b", "c"))
        with self.narrate("legs") as cue:
            self.play(FadeOut(rim), FadeIn(carpet[0]), Create(carpet[4]), run_time=0.8)
            self.add(carpet)
            cue.wait_until("legs")
            self.play(*[ReplacementTransform(meters[i], letters[i]) for i in (0, 1)],
                      run_time=0.8)
        with self.narrate("opposite"):
            self.play(ReplacementTransform(meters[2], letters[2]),
                      carpet[3].animate.set_stroke(width=7), run_time=0.8)

        ref = 1.55 * RIGHT + 0.23 * UP
        ref_t = triangle(ref, 1.5 * A, 1.5 * B)
        ref_names = names(ref, 1.5 * A, 1.5 * B, ("a", "b", "c"))
        pieces = [triangle(O, A, B).rotate(i * PI / 2, about_point=CENTER)
                  for i in range(4)]
        frame = Square(L, stroke_width=2, color=WHITE).move_to(CENTER)
        with self.narrate("copies") as cue:
            self.play(ReplacementTransform(carpet, ref_t),
                      ReplacementTransform(letters, ref_names), run_time=1.15)
            cue.wait_until("four")
            self.play(TransformFromCopy(ref_t, pieces[0]), run_time=1.1)
            self.play(LaggedStart(*[FadeIn(t) for t in pieces[1:]], lag_ratio=0.45),
                      run_time=1.2)
        edges = VGroup(
            tex("a", LONG, O + 0.5 * A * RIGHT + 0.42 * DOWN),
            tex("b", SHORT, O + (A + 0.5 * B) * RIGHT + 0.42 * DOWN),
        )
        with self.narrate("frame") as cue:
            self.play(Write(edges), run_time=1.1)
            cue.wait_until("border")
            self.play(Create(frame), run_time=1.15)
        diamond = area(CENTER, np.hypot(A, B), DIAG, np.arctan2(A, B))
        outline = diamond.copy().set_fill(opacity=0).set_stroke(width=6)
        with self.narrate("sides"):
            self.play(Create(outline), run_time=1.65)
        foot = O + A * RIGHT
        focus = Circle(radius=0.69, color=WHITE, stroke_width=2).move_to(foot)
        with self.narrate("why"):
            self.play(FadeOut(edges), FadeOut(outline), Create(focus), run_time=0.8)

        acute = angle_pair(ref, 1.5 * A, 1.5 * B)
        together = angle_pair(O, A, B, shared=True)
        calc = tex(r"180^\circ-90^\circ=90^\circ", WHITE, [3.5, -1.28, 0], 42)
        with self.narrate("acute") as cue:
            self.play(Create(acute[0]), Create(acute[1]), run_time=0.85)
            cue.wait_until("pair")
            self.play(FadeOut(focus), TransformFromCopy(acute[0], together[0]),
                      TransformFromCopy(acute[1], together[1]), run_time=1.45)
        marks = VGroup(*[corner(foot, NE, NW, 0.26).rotate(i * PI / 2, about_point=CENTER)
                         for i in range(4)])
        with self.narrate("straight") as cue:
            self.play(Write(calc), run_time=1.25)
            cue.wait_until("square")
            self.play(Create(marks[0]), run_time=0.6)
            self.play(LaggedStart(*[Create(m) for m in marks[1:]], lag_ratio=0.3),
                      run_time=1.1)
        c2 = tex("c^2", DIAG, CENTER, 58)
        with self.narrate("area") as cue:
            self.play(FadeOut(together, acute, calc, marks), FadeIn(diamond), run_time=0.66)
            cue.wait_until("power")
            self.play(TransformFromCopy(ref_names[2], c2), run_time=1.05)

        moving = [t.copy().shift(SHIFT) for t in pieces]
        frame_r = frame.copy().shift(SHIFT)
        with self.narrate("twin"):
            self.play(FadeOut(ref_t, ref_names), run_time=0.5)
            self.play(TransformFromCopy(VGroup(*pieces, frame), VGroup(*moving, frame_r)),
                      run_time=1.45)
        with self.narrate("predict"):
            self.play(frame_r.animate.set_stroke(width=4), run_time=0.75)

        # The far corner slides perpendicular to its hypotenuse. The other
        # two triangles then slide along the outer edges into a second pair.
        with self.narrate("slide") as cue:
            self.play(moving[2].animate.shift(B * LEFT + A * DOWN), run_time=1.9)
            cue.wait_until("rest")
            self.play(moving[1].animate.shift(B * UP),
                      moving[3].animate.shift(A * RIGHT), run_time=1.65)
        with self.narrate("invariant") as cue:
            cue.wait_until("same")
            self.play(frame.animate.set_stroke(width=4), run_time=0.55)

        base = O + SHIFT
        ca = base + A / 2 * RIGHT + (B + A / 2) * UP
        cb = base + (A + B / 2) * RIGHT + B / 2 * UP
        sq_a, sq_b = area(ca, A, LONG), area(cb, B, SHORT)
        a2, b2 = tex("a^2", LONG, ca, 55), tex("b^2", SHORT, cb, 53)
        edge_a = tex("a", LONG, ca + (A / 2 + 0.32) * LEFT, 41)
        edge_b = tex("b", SHORT, cb + (B / 2 + 0.32) * RIGHT, 41)
        with self.narrate("two") as cue:
            self.play(FadeIn(sq_a), Write(edge_a), run_time=0.7)
            self.play(TransformFromCopy(edge_a, a2), run_time=0.8)
            cue.wait_until("bluegreen")
            self.play(FadeIn(sq_b), Write(edge_b), run_time=0.7)
            self.play(TransformFromCopy(edge_b, b2), run_time=0.8)

        formula = MathTex("c^2", "=", "a^2", "+", "b^2", font_size=54).move_to(
            1.77 * DOWN
        )
        for i, col in ((0, DIAG), (2, LONG), (4, SHORT)):
            formula[i].set_color(col)
        with self.narrate("equal") as cue:
            self.play(TransformFromCopy(c2, formula[0]), run_time=1)
            cue.wait_until("sum")
            self.play(Write(formula[1]), TransformFromCopy(a2, formula[2]),
                      Write(formula[3]), TransformFromCopy(b2, formula[4]), run_time=1.3)
        theorem = Text("勾股定理", font="Microsoft YaHei", font_size=34).move_to([3, 3.05, 0])
        with self.narrate("theorem") as cue:
            self.play(FadeOut(*pieces, frame, c2, diamond, *moving, frame_r,
                              sq_a, sq_b, a2, b2, edge_a, edge_b), run_time=0.55)
            self.play(FadeIn(theorem), run_time=0.6)
            cue.wait_until("rule")
            self.play(formula.animate.move_to([3, 1.98, 0]), run_time=1.1)

        start = 5.17 * LEFT + 0.54 * DOWN
        tri = triangle(start, 4.48, 3.36)
        rim2 = VMobject(color=GREY_B, stroke_width=3).set_points_as_corners(
            [start + 3.36 * UP, start + 3.36 * UP + 4.48 * RIGHT, start + 4.48 * RIGHT]
        )
        given = names(start, 4.48, 3.36, ("4", "3", "?"))
        unit = Text("单位为米", font="Microsoft YaHei", color=GREY_B, font_size=23)
        unit.move_to([-2.93, -1.68, 0])
        sub = MathTex("c^2", "=", "4^2", "+", "3^2", font_size=50).move_to([3, 0.85, 0])
        for i, col in ((0, DIAG), (2, LONG), (4, SHORT)):
            sub[i].set_color(col)
        with self.narrate("back") as cue:
            self.play(FadeIn(tri, rim2, given, unit), run_time=0.85)
            cue.wait_until("insert")
            self.play(TransformFromCopy(formula[0:2], sub[0:2]),
                      TransformFromCopy(formula[3], sub[3]),
                      TransformFromCopy(given[0], sub[2]),
                      TransformFromCopy(given[1], sub[4], path_arc=-0.28), run_time=1.45)
        total = MathTex("c^2", "=", "16", "+", "9", "=", "25", font_size=48)
        total.move_to([3, -0.19, 0])
        for i, col in ((0, DIAG), (2, LONG), (4, SHORT), (6, DIAG)):
            total[i].set_color(col)
        with self.narrate("squared") as cue:
            self.play(TransformFromCopy(sub, total[:5]), run_time=0.9)
            self.play(Write(total[5:]), run_time=0.65)
            cue.wait_until("power")
            box = SurroundingRectangle(total[0], color=DIAG, buff=0.1)
            self.play(Create(box), run_time=0.6)
        answer = MathTex("c", "=", "?", color=DIAG, font_size=54).move_to([3, -1.5, 0])
        with self.narrate("root"):
            self.play(FadeOut(box), Write(answer), run_time=0.8)
        five = tex("5", DIAG, answer[2], 54)
        with self.narrate("five") as cue:
            self.play(ReplacementTransform(answer[2], five), run_time=0.75)
            cue.wait_until("return")
            self.play(FadeOut(given[2]), TransformFromCopy(five, tex("5", DIAG, given[2])),
                      tri[3].animate.set_stroke(width=7), run_time=1.2)
