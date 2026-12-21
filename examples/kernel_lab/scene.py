import numpy as np
from scipy.ndimage import convolve
from PIL.Image import Resampling
from manim import *
from manim_teacher.scene import TeachingScene

# A 20 x 20 grayscale sprite, with an uninterrupted vertical edge at row 8.
img = np.full((20,20), 48., dtype=float)
for y, margin in enumerate([4,3,2,2,2,2,2,3,4,5,6,7,8,9], 3):
    img[y,margin:20-margin] = 192
img[3,8:12] = 48
img[4,9:11] = 48
img[5,5:8] = 248
img[6:8,5:7] = 248
img[11,13:16] = 136
img[12,12:15] = 136
img[13,11:14] = 136
img[14,10:13] = 136
weights = np.array([[[1,2,1],[2,4,2],[1,2,1]],
                    [[0,-1,0],[-1,5,-1],[0,-1,0]],
                    [[0,-1,0],[-1,4,-1],[0,-1,0]]])
kernels = [weights[0]/16, weights[1], weights[2]]
raw = [convolve(img, K, mode="nearest") for K in kernels]
outputs = [np.clip(np.abs(a) if i==2 else a,0,255).round().astype(np.uint8)
           for i,a in enumerate(raw)]
assert [list(a[8,:4]) for a in outputs] == [[48,84,156,192],[48,0,255,192],[0,144,144,0]]

L,R,Y,S = -4.45,4.45,1.,.22
gold, aqua, rose = "#FFCF60","#66DFD4","#FF8495"

def txt(s,x,y,size=29,c=WHITE,font="Microsoft YaHei"):
    return Text(s,font=font,font_size=size,color=c).move_to([x,y,0])

def picture(a,x):
    m = ImageMobject(np.repeat(a.astype(np.uint8)[:,:,None],3,axis=2))
    m.set_resampling_algorithm(Resampling.NEAREST)
    m.width=20*S
    return m.move_to([x,Y,0])

def pos(x,row,col):
    return np.array([x+(col-9.5)*S,Y+(9.5-row)*S,0])

def mark(x,row,col,w,h,color=gold):
    return Rectangle(width=w*S,height=h*S,color=color,stroke_width=3).move_to(pos(x,row,col))

# All 20 rows run left to right. Reserve a short gap for the handoff
# between the right end of each row and the left end of the next one.
SCAN_TIME = 6.2
FADE_TIME = .2
PITCH = 22
LAST = 19*PITCH+19
rows, cols = np.indices(img.shape)

def travel(u):
    return LAST * u**3 * (10 + u*(-15 + 6*u))

clock = np.linspace(0.,1.,16385)
visits = np.interp(rows*PITCH+cols, travel(clock), SCAN_TIME*clock)

def scan_state(seconds):
    d = travel(np.clip(seconds/SCAN_TIME,0.,1.))
    row, along = divmod(d,PITCH)
    col = min(along,19.)
    mix = np.clip((along-19)/3,0.,1.)
    mix = mix*mix*(3-2*mix)
    t = np.clip((seconds-visits)/FADE_TIME,0.,1.)
    opacity = np.rint(255*t*t*(3-2*t)).astype(np.uint8)
    return row,col,mix,opacity

def grid(i):
    g=VGroup()
    for j,n in enumerate(weights[i].flat):
        c=aqua if n>0 else rose if n<0 else GREY_B
        tile=Square(.78,stroke_width=1.4,stroke_color=c,fill_color=c,
                    fill_opacity=.035+.065*abs(int(n)))
        g.add(VGroup(tile,txt(str(n).replace("-","−"),0,0,34,c)).move_to(
            [(.86)*(j%3-1),1.15+.86*(1-j//3),0]))
    return g

def strip(a,x):
    g=VGroup()
    for j,n in enumerate(a[8,:4]):
        v=int(n)
        tile=Rectangle(width=1.07,height=.61,color=GREY_B,stroke_width=1.2,
                       fill_color="#%02x%02x%02x"%(v,v,v),fill_opacity=1)
        g.add(VGroup(tile,txt(str(v),0,0,25,BLACK if v>=140 else WHITE)).move_to(
            [x+(j-1.5)*1.1,-1.82,0]))
    return g

class KernelLab(TeachingScene):
    def construct(self):
        self.camera.background_color=BLACK
        src=picture(img,L)
        title=txt("原图   20 × 20",L,3.6)
        frame=Square(4.4,color=GREY_B,stroke_width=1.5).move_to([R,Y,0])
        target=txt("输出",R,3.6)
        K=grid(0)
        name=txt("3 × 3 卷积核",0,3.22,30,aqua)
        divisor=txt("整体 ÷ 16",0,-.59,27,aqua)
        box=mark(L,8,2,3,3)
        dotbox=mark(R,8,2,1,1)
        with self.narrate("intro"):
            self.play(FadeIn(src,title),Create(frame),FadeIn(target),run_time=.7)
        with self.narrate("mask"):
            self.play(Create(box),FadeIn(name),run_time=.6)
            self.play(FadeIn(K),run_time=.7)
        with self.narrate("weight"):
            center=SurroundingRectangle(K[4],color=gold,buff=.025)
            self.play(Create(center),FadeIn(divisor),run_time=.6)
        patch=VGroup()
        for j,v in enumerate(img[7:10,1:4].flat):
            tile=Square(.79,stroke_width=1,color=GREY_B,fill_opacity=1,
                        fill_color="#303030" if v==48 else "#c0c0c0")
            patch.add(VGroup(tile,txt(str(int(v)),0,0,23,WHITE if v==48 else BLACK))
                      .move_to(K[j].get_center()+RIGHT*R))
        with self.narrate("sample"):
            self.play(FadeOut(center,frame,target),run_time=.35)
            small=patch.copy().scale(.26).move_to(box)
            self.play(Transform(small,patch),run_time=.9)
        groups=VGroup(*[SurroundingRectangle(VGroup(*[obj[j] for j in (0,3,6)]),
                     color=gold,buff=.04) for obj in (K,small)])
        formula=txt("(48 × 4 + 192 × 12) ÷ 16",0,-1.78,32)
        with self.narrate("dark"):
            self.play(Create(groups),run_time=.65)
        with self.narrate("bright"):
            rest=VGroup(*[SurroundingRectangle(VGroup(*[obj[j] for j in (1,2,4,5,7,8)]),
                     color=gold,buff=.04) for obj in (K,small)])
            self.play(Transform(groups,rest),FadeIn(formula),run_time=.75)
        answer=txt("= 156",3.53,-1.78,32,gold).next_to(formula,RIGHT,buff=.22)
        first=Square(S,stroke_width=0,fill_color="#9c9c9c",fill_opacity=1).move_to(dotbox)
        with self.narrate("one"):
            self.play(FadeIn(answer),FadeOut(groups),run_time=.4)
            self.play(FadeOut(small),FadeIn(frame,target,first),Create(dotbox),run_time=.7)
        result=picture(outputs[0],R)
        result.pixel_array[:,:,3]=0
        code=txt('out = convolve(img, K, mode="nearest")',0,-1.84,26,aqua,"Consolas")
        # An uncaptioned visual interlude between the two spoken examples.
        self.play(FadeOut(first,formula,answer),box.animate.move_to(pos(L,0,0)),
                  dotbox.animate.move_to(pos(R,0,0)),FadeIn(code),run_time=.53)
        incoming=VGroup(box.copy(),dotbox.copy()).set_stroke(opacity=0)
        moving=Group(result,frame,box,dotbox,incoming)
        self.remove(frame,box,dotbox)
        self.add(moving)

        def update(group,alpha):
            row,col,mix,opacity=scan_state(alpha*(SCAN_TIME+FADE_TIME))
            result.pixel_array[:,:,3]=opacity
            for x,current,nxt in zip((L,R),(box,dotbox),incoming):
                current.move_to(pos(x,row,col)).set_stroke(opacity=1-mix)
                nxt.move_to(pos(x,min(row+1,19),0)).set_stroke(opacity=mix)

        self.play(UpdateFromAlphaFunc(moving,update),
                  run_time=SCAN_TIME+FADE_TIME,rate_func=linear)
        self.remove(moving)
        self.add(result,frame,box,dotbox)
        labels=[txt(s,R,3.6,30,aqua) for s in ("高斯模糊","锐化","边缘检测")]
        bars=[strip(a,R) for a in outputs]
        orig=strip(img,L)
        marks=VGroup(*[mark(x,8,1.5,4,1) for x in (L,R)])
        with self.narrate("blur"):
            self.play(FadeOut(code,box,dotbox,target),FadeIn(labels[0]),Create(marks),run_time=.55)
            self.play(*[TransformFromCopy(m,b) for m,b in zip(marks,[orig,bars[0]])],run_time=.75)
        gap=txt("灰度差   144 → 72",0,-1.8,26,gold)
        with self.narrate("gap"):
            self.play(FadeIn(gap),run_time=.45)
        sharp=grid(1)
        sum1=txt("权重和 = 1",0,-.59,27,aqua)
        with self.narrate("change"):
            self.play(FadeOut(gap,divisor),ReplacementTransform(K,sharp),FadeIn(sum1),run_time=.8)
        clip=txt("限制在 0 ～ 255",0,-1.8,24,gold)
        with self.narrate("sharp"):
            self.play(Transform(result,picture(outputs[1],R)),FadeOut(labels[0],bars[0]),
                      FadeIn(labels[1],bars[1],clip),run_time=.85)
        with self.narrate("contrast"):
            focus=SurroundingRectangle(VGroup(bars[1][1],bars[1][2]),color=gold,buff=.035)
            self.play(Create(focus),run_time=.6)
        edge=grid(2)
        sum0=txt("权重和 = 0",0,-.59,27,aqua)
        with self.narrate("ask"):
            self.play(FadeOut(focus,clip,sum1),ReplacementTransform(sharp,edge),
                      FadeIn(sum0),run_time=.7)
            ring=SurroundingRectangle(edge[4],color=gold,buff=.025)
            self.play(Create(ring),run_time=.5)
        absolute=txt("取绝对值后限幅",0,-1.8,24,gold)
        with self.narrate("flat"):
            self.play(FadeOut(ring,labels[1],bars[1]),Transform(result,picture(outputs[2],R)),
                      FadeIn(labels[2],bars[2],absolute),run_time=.85)
        with self.narrate("outline"):
            self.play(Create(SurroundingRectangle(VGroup(bars[2][1],bars[2][2]),
                      color=gold,buff=.035)),run_time=.6)
        with self.narrate("compare"):
            self.play(*[FadeOut(o) for o in self.mobjects],run_time=.4)
            for j,(a,s,t) in enumerate(zip([img]+outputs,
                    ["原图","高斯模糊","锐化","边缘检测"],
                    ["灰度差 144","灰度差 72","灰度差 255","突出轮廓"])):
                x=(j-1.5)*3.48
                p=picture(a,x).scale(.75)
                self.play(FadeIn(p,SurroundingRectangle(p,color=GREY_B,buff=0,stroke_width=1),
                         txt(s,x,3.12,29,WHITE if j==0 else aqua),txt(t,x,-1.18,24,gold)),run_time=.4)
            self.play(FadeIn(txt("灰度差取自爱心左侧边界的相邻两格",0,-2,22,GREY_B)),run_time=.35)


