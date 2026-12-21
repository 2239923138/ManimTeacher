from manim import *
from manim_teacher.scene import TeachingScene


A, B, C = "#59CAFF", "#60E2AE", "#FFCF5A"


def pos(x, y):
    return x * RIGHT + y * UP


def title(s):
    return Text(s, font="Microsoft YaHei", font_size=32).move_to(3.35 * UP)


def math(s, x, y, color=WHITE, size=48):
    return MathTex(s, color=color, font_size=size).move_to(pos(x, y))


def equation(terms, x, y):
    row = MathTex(*terms, font_size=53).move_to(pos(x, y))
    for i, color in zip((0, 2, 4), (A, B, C)):
        row[i].set_color(color)
    return row


class Pythagoras(TeachingScene):
    def construct(self):
        head = title("勾股定理   /   抄近路能走多远？")
        p, q, r = pos(-5.4, -1.3), pos(-.6, -1.3), pos(-.6, 2.3)
        base, side, hyp = [Line(u, v, color=k, stroke_width=6)
                           for u, v, k in [(p,q,A), (q,r,B), (p,r,C)]]
        corner = Elbow(width=.3, angle=PI/2).shift(q)
        nums = VGroup(math("4",-3,-1.8,A), math("3",-.13,.5,B), math("?",-3.3,.96,C))
        with self.narrate("walk") as cue:
            self.play(FadeIn(head), Create(base), FadeIn(nums[0]), run_time=1)
            cue.wait_until("turn")
            self.play(Create(side), FadeIn(nums[1], corner), run_time=.85)
        detour = math("4+3=7",3.3,1)
        with self.narrate("shortcut"):
            self.play(Create(hyp), FadeIn(nums[2]), run_time=1)
            self.play(FadeIn(detour), run_time=.5)
        letters = VGroup(*[math(s, *n.get_center()[:2], k)
                           for n,s,k in zip(nums,"abc",(A,B,C))])
        with self.narrate("legs"):
            self.play(FadeOut(detour), Indicate(corner), run_time=.7)
            self.play(*[ReplacementTransform(nums[i], letters[i]) for i in (0,1)])
        formula = equation(["a^2","+","b^2","=","c^2"],3.35,.45)
        with self.narrate("hyp"):
            self.play(ReplacementTransform(nums[2],letters[2]), Flash(hyp.get_center(), color=C))
        with self.narrate("rule"):
            self.play(Write(formula), run_time=1.3)
        with self.narrate("why"):
            self.play(Circumscribe(formula, color=C))

        # Coordinates in a square of side a+b, with a=4 and b=3 for the drawing.
        def pt(x,y):
            return pos(-5.4 + .6*x, -1.55 + .6*y)

        def tile(points, color=GREY_B, opacity=.27):
            return Polygon(*(pt(*v) for v in points), color=color, stroke_width=2.5,
                           fill_opacity=opacity)

        pieces = VGroup(*[tile(t) for t in [
            [(0,0),(4,0),(0,3)], [(7,0),(7,4),(4,0)],
            [(7,7),(3,7),(7,4)], [(0,7),(0,3),(3,7)]]])
        frame = Square(4.2, stroke_width=2).move_to(pt(3.5,3.5))
        edge = VGroup(math("a",-4.2,-1.94,A,40), math("b",-2.1,-1.94,B,40))
        with self.narrate("pack"):
            self.play(FadeOut(*self.mobjects), run_time=.45)
            self.play(FadeIn(title("同样的四块拼图，空白面积会变吗？")),
                      Create(frame), FadeIn(edge))
            self.play(LaggedStart(*[FadeIn(t,scale=.85) for t in pieces],lag_ratio=.32),
                      run_time=1.6)
        diamond = tile([(4,0),(7,4),(3,7),(0,3)],C,.16)
        cs = VGroup(*[math("c", *pt(x,y)[:2],C,38)
                      for x,y in [(2.3,1.95),(5.05,2.3),(4.7,5.05),(1.95,4.7)]])
        with self.narrate("equal"):
            self.play(Create(diamond), FadeIn(cs))
        apex = pt(4,0)
        theta = np.arctan2(4,3)
        angles = VGroup(Arc(theta+PI/2,PI/2-theta,.48,arc_center=apex,color=A),
                        Arc(0,theta,.48,arc_center=apex,color=B))
        angle_sum = MathTex(r"\alpha", "+", r"\beta", "=", r"90^\circ").move_to(pos(3.3,1))
        angle_sum[0].set_color(A)
        angle_sum[2].set_color(B)
        tags = VGroup(math(r"\alpha",-3.54,-1.1,A,30),math(r"\beta",-1.98,-.96,B,30))
        with self.narrate("angles"):
            self.play(Create(angles),FadeIn(tags,angle_sum))
        right = Elbow(width=.27,angle=theta).shift(apex)
        area = math("c^2",-3.3,.55,C,60)
        difference = math(r"180^\circ-90^\circ=90^\circ",3.3,0,size=42)
        with self.narrate("square"):
            self.play(Create(right),Write(difference))
            self.play(FadeIn(area))
        shift = RIGHT*6.6
        other = pieces.copy().shift(shift)
        with self.narrate("copy"):
            self.play(FadeOut(angles,tags,right,cs,angle_sum,difference))
            self.play(TransformFromCopy(frame,frame.copy().shift(shift)),
                      TransformFromCopy(pieces,other),run_time=1.25)
        with self.narrate("move"):
            self.play(Rotate(other[0],PI/2,about_point=pt(0,4)+shift),
                      Rotate(other[2],PI/2,about_point=pt(7,4)+shift),run_time=2)
        sa = tile([(0,0),(4,0),(4,4),(0,4)],A,.18).shift(shift)
        sb = tile([(4,4),(7,4),(7,7),(4,7)],B,.18).shift(shift)
        with self.narrate("gaps") as cue:
            self.play(FadeIn(sa,math("a^2",2.4,-.35,A,56),math("a",2.4,-1.94,A,40)))
            cue.wait_until("small")
            self.play(FadeIn(sb,math("b^2",4.5,1.75,B),math("b",5.79,1.75,B,40)))
        with self.narrate("same"):
            self.play(*[t.animate.set_fill(opacity=.62) for t in [*pieces,*other]])
            self.play(*[t.animate.set_fill(opacity=.12) for t in [*pieces,*other]])
        with self.narrate("proof"):
            self.play(FadeIn(math("=",0,.55,size=62)), *[t.animate.set_fill(opacity=.38)
                      for t in (sa,sb,diamond)])
        with self.narrate("apply"):
            self.play(FadeOut(*self.mobjects),run_time=.5)
            self.play(FadeIn(title("勾股定理   /   回到原来的路线"),base,side,hyp,corner,nums,formula.shift(UP*1.45)))
            self.play(Write(equation(["4^2","+","3^2","=","c^2"],3.35,.72)))
        with self.narrate("compute"):
            self.play(Write(math("16+9=25",3.35,-.39)))
        with self.narrate("answer"):
            self.play(Write(math(r"c=\sqrt{25}=5",3.35,-1.55,C)),
                      ReplacementTransform(nums[2],math("5",-3.3,.96,C)))
        with self.narrate("finish"):
            self.play(Indicate(corner),run_time=.7)
            self.play(Circumscribe(formula,color=C))
