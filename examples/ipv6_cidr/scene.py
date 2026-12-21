from manim import *
from manim_teacher.scene import TeachingScene

C, G, Y, D = "#65D9FF", "#70E6B1", "#FFD375", "#A3AFC5"

def t(s, y, c=WHITE, n=30, x=0, code=False):
    a = Text(s, font="Consolas" if code else "Microsoft YaHei", font_size=n, color=c)
    if a.width > 12.8:
        a.scale_to_fit_width(12.8)
    return a.move_to([x,y,0])

def row(parts,y,n=37):
    a=VGroup(*(t(s,0,c,n,code=True) for s,c in parts)).arrange(RIGHT,buff=.055)
    if a.width>12.8: a.scale_to_fit_width(12.8)
    return a.move_to([0,y,0])

def ring(a):
    return SurroundingRectangle(a,buff=.12,color=Y,stroke_width=2,corner_radius=.06)

class IPv6Prefix(TeachingScene):
    def construct(self):
        self.camera.background_color=BLACK
        def show(*a):
            self.play(FadeIn(*a,shift=UP*.12),run_time=.48)
        def page(s):
            if self.mobjects: self.play(FadeOut(*self.mobjects),run_time=.4)
            show(t(s,3.22,C,34),Line([-6.25,2.73,0],[6.25,2.73,0],color=D,stroke_width=1))
        short="2001:db8:0:ab7d::42"
        with self.narrate("hook"):
            page("IPv6 地址里的双冒号与斜杠")
            show(row([("2001:db8:0:ab7d",WHITE),("::",Y),("42",WHITE),("/56",C)],1.46,45))
            show(t("双冒号省了几组零？",.1,Y),t("斜杠后面的 56 从哪里数起？",-1,C))
        full="2001 0db8 0000 ab7d 0000 0000 0000 0042".split()
        cells=VGroup(*(t(v,1.6,WHITE,30,(i-3.5)*1.59,True) for i,v in enumerate(full)))
        sep=VGroup(*(t(":",1.6,D,28,(i-3)*1.59,True) for i in range(7)))
        with self.narrate("eight") as q:
            page("01    把 128 位分成 8 组")
            show(cells,sep)
            q.wait_until("each")
            show(*(t(str(i+1),2.21,D,18,a.get_x(),True) for i,a in enumerate(cells)))
            show(ring(cells[3]),t("8 组 × 16 位 = 128 位",.6,C))
        with self.narrate("hex") as q:
            show(t("十六进制     0 – 9   和   a – f",-.21,D,25))
            show(*(t(ch,-.94,Y,33,x,True) for x,ch in zip([-3,-1,1,3],"ab7d")))
            q.wait_until("bits")
            show(*(t(ch,-1.66,G,30,x,True) for x,ch in zip([-3,-1,1,3],["1010","1011","0111","1101"])))
        reduced=row([("2001:db8:0:ab7d:",WHITE),("0:0:0",Y),(":42",WHITE)],.44)
        with self.narrate("trim") as q:
            page("02    同一个地址，怎样写得更短？")
            show(row([(":".join(full),D)],1.96,29))
            show(t("0db8 → db8          0000 → 0          0042 → 42",1.21,G,25))
            q.wait_until("keep")
            show(reduced)
        with self.narrate("compress") as q:
            show(ring(reduced[1]))
            q.wait_until("merge")
            show(row([("2001:db8:0:ab7d",WHITE),("::",Y),("42",WHITE)],-.66,40))
            show(t("规范写法    压缩最长的连续零组，等长取左，单组保留 0",-1.69,D,23))
        with self.narrate("why"):
            page("03    为什么双冒号最多出现一次？")
            show(row([("2001",WHITE),("::",Y),("1",WHITE),("::",Y),("42",WHITE)],2,42))
            show(t("错误写法     还差 5 组零",1.11,RED_B,27))
        with self.narrate("split"):
            for y,l,r in [(.18,1,4),(-.61,2,3)]:
                show(row([("2001:",WHITE),(":".join(["0"]*l),Y),(":1:",WHITE),(":".join(["0"]*r),C),(":42",WHITE)],y,31))
            show(t("两种补法得到不同的地址",-1.59,Y,27))
        with self.narrate("restore") as q:
            page("04    还原时，先数写出来的组")
            show(row([("2001:db8:0:ab7d",C),("::",Y),("42",G)],1.96,42))
            show(t("左边 4 组                     右边 1 组",1.08,D,26))
            q.wait_until("fill")
            show(t("8 − 4 − 1 = 3 组",.08,Y,34))
            show(row([("2001:0db8:0000:ab7d:",C),("0000:0000:0000",Y),(":0042",G)],-1.13,29))
        with self.narrate("prefix"):
            page("05    CIDR  前缀长度")
            show(row([(short,WHITE),("/64",Y)],1.97,39))
            show(t("地址 / n       从左起固定 n 个二进制位       0 ≤ n ≤ 128",1.09,D,26))
        with self.narrate("half") as q:
            show(row([("2001:0db8:0000:ab7d",C),(":",D),("0000:0000:0000:0042",G)],.28,29))
            show(t("前 64 位固定",-.4,C,24,-3.1),t("后 64 位可变",-.4,G,24,3.1))
            q.wait_until("zero")
            show(row([("2001:db8:0:ab7d",C),("::",G),("/64",Y)],-1.47))
        with self.narrate("ask"):
            page("06    换成 /56，边界在哪儿？")
            show(row([(short,WHITE),("/56",Y)],2,39))
            show(t("前三组共 48 位       第四组还要保留几位？",1.1,D,26))
        with self.narrate("cut") as q:
            show(t("56 − 3 × 16 = 8 位 = 2 个十六进制数字",.24,Y,28))
            show(row([("2001:0db8:0000:ab",C),("7d:0000:0000:0000:0042",G)],-.59,29))
            q.wait_until("change")
            show(row([("2001:db8:0:ab",C),("00::",G),("/56",Y)],-1.61,39))
        with self.narrate("count") as q:
            page("07    一个 /56 能分出多少个 /64？")
            show(row([("2001:db8:0:ab",C),("00",Y),("::/56",WHITE)],2))
            show(t("第四组",1.18,D,24))
            show(row([("ab",C),("00",Y),("   ...   ".strip(),D),("ab",C),("ff",Y)],.48,40))
            q.wait_until("number")
            show(t("64 − 56 = 8 位        2⁸ = 256 个子网",-.46,Y,30))
            show(t("2001:db8:0:ab00::/64    至    2001:db8:0:abff::/64",-1.48,G,25))
        with self.narrate("test"):
            page("08    轮到你了")
            show(row([(short,WHITE),("/60",Y)],2,40))
            show(t("写出网络前缀，第四组应当是什么？",1.06,D,27))
            show(t("A    ab00                B    ab70                C    ab7d",.18,WHITE,28))
        with self.narrate("answer") as q:
            show(t("60 − 48 = 12 位       保留 ab7，最后一位十六进制数置零",-.66,G,24))
            q.wait_until("result")
            show(row([("B    2001:db8:0:ab7",C),("0::",G),("/60",Y)],-1.61))
