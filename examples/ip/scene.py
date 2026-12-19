"""First-hop lesson, ordinary IPv4 over Ethernet, remote destination."""

from manim import *
from manim_teacher.scene import TeachingScene


def label(s, x, y, color=WHITE, size=31):
    return Text(s, font="Microsoft YaHei", font_size=size, color=color).move_to(
        [x, y, 0]
    )


def address(kind, number, x, y):
    return MathTex(
        r"\mathrm{" + kind + "}_{" + str(number) + "}",
        color=GREEN_B if kind == "IP" else BLUE_B,
        font_size=40,
    ).move_to([x, y, 0])


class FirstHop(TeachingScene):
    def construct(self):
        self.camera.background_color = BLACK
        a, r, b = [label(t, x, 2.95) for t, x in [("甲", -5), ("路由器", 0), ("乙", 5)]]
        ports = [
            Dot([x, 2.24, 0], radius=0.105, color=BLUE_B) for x in (-5, -0.82, 0.82, 5)
        ]
        box = RoundedRectangle(
            width=1.64, height=0.59, corner_radius=0.12, color=GREY_B, stroke_width=2
        ).move_to([0, 2.24, 0])
        lines = [
            Line(ports[i], ports[i + 1], color=GREY_B, stroke_width=3) for i in (0, 2)
        ]
        origin, gateway, target = [
            address("MAC", n, x, 1.53) for n, x in [(1, -5), (3, -0.82), (2, 5)]
        ]
        with self.narrate("intro") as cue:
            self.play(FadeIn(a, ports[0]), run_time=0.4)
            cue.wait_until("b")
            self.play(FadeIn(b, ports[3]), run_time=0.4)
        with self.narrate("router") as cue:
            cue.wait_until("r")
            self.play(
                FadeIn(r, box, ports[1], ports[2]),
                Create(lines[0]),
                Create(lines[1]),
                run_time=0.65,
            )
        outer = RoundedRectangle(
            width=8.9, height=2.95, corner_radius=0.18, stroke_width=3, color=BLUE_B
        ).move_to([0, -0.59, 0])
        frame_label = label("以太网帧", -3.26, 0.25, BLUE_B, 26)
        src = address("MAC", 1, -1, 0.25)
        dst = address("MAC", 3, 2.36, 0.25)
        arrow = Arrow(
            [-0.1, 0.25, 0], [1.39, 0.25, 0], buff=0.1, color=BLUE_B, stroke_width=3
        )
        question = MathTex("?", font_size=54, color=YELLOW).move_to(dst)
        with self.narrate("ask"):
            self.play(FadeIn(origin, gateway, target), run_time=0.52)
            self.play(Create(outer), FadeIn(frame_label), run_time=0.56)
            self.play(
                TransformFromCopy(origin, src),
                GrowArrow(arrow),
                FadeIn(question),
                run_time=0.7,
            )
        with self.narrate("choice") as cue:
            self.play(Indicate(target), run_time=0.78)
            cue.wait_until("left")
            self.play(Indicate(gateway), run_time=0.85)
        inside = RoundedRectangle(
            width=8.28, height=1.27, corner_radius=0.12, stroke_width=3, color=GREEN_B
        ).move_to([0, -1.08, 0])
        title = label("IP 数据报", -3.14, -1.08, GREEN_B, 26)
        ips = address("IP", 1, -1, -1.08)
        ipd = address("IP", 2, 2.36, -1.08)
        route = arrow.copy().set_color(GREEN_B).shift(DOWN * 1.33)
        with self.narrate("ip"):
            self.play(Create(inside), FadeIn(title), run_time=0.8)
            self.play(FadeIn(ips), GrowArrow(route), run_time=0.6)
        with self.narrate("end") as cue:
            cue.wait_until("host")
            self.play(Indicate(b), run_time=0.6)
            cue.wait_until("dest")
            self.play(TransformFromCopy(b, ipd), run_time=0.65)
        with self.narrate("lan") as cue:
            self.play(lines[1].animate.set_color(YELLOW), run_time=0.45)
            cue.wait_until("a")
            self.play(
                lines[1].animate.set_color(GREY_B),
                lines[0].animate.set_color(YELLOW),
                Indicate(a),
                run_time=0.65,
            )
        ring = SurroundingRectangle(
            gateway, color=YELLOW, buff=0.11, corner_radius=0.08
        )
        with self.narrate("first") as cue:
            cue.wait_until("gateway")
            self.add(ring)
            self.play(Indicate(ports[1], scale_factor=1.9), run_time=0.53)
        with self.narrate("copy") as cue:
            cue.wait_until("mac")
            self.play(
                FadeOut(question),
                TransformFromCopy(gateway, dst, path_arc=PI / 5),
                run_time=0.8,
            )
        packet = RoundedRectangle(
            width=0.54,
            height=0.34,
            corner_radius=0.05,
            color=BLUE_B,
            fill_color=GREEN_D,
            fill_opacity=1,
        ).move_to(ports[0])
        with self.narrate("send") as cue:
            cue.wait_until("move")
            self.play(packet.animate.move_to(ports[1]), run_time=1.05, rate_func=linear)
            self.play(
                FadeOut(packet),
                FadeOut(ring),
                lines[0].animate.set_color(GREY_B),
                run_time=0.3,
            )
        with self.narrate("recap") as cue:
            self.play(Indicate(ipd), Indicate(b), run_time=1)
            cue.wait_until("hop")
            self.play(Indicate(dst), Indicate(gateway), run_time=1.1)
