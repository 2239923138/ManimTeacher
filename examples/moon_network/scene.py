"""Two ReLU units detecting opposite horizontal brightness changes."""
import numpy as np
from PIL.Image import Resampling
from manim import *
from manim_teacher.scene import TeachingScene

BLUE_IN, GOLD, MINT = "#77CFFF", "#FFCB68", "#65EFBD"
SOFT, WIRE, RED_ERR = "#B0BFD3", "#556880", "#FF887B"
X, H, O = -3.32, .52, 4.68
Y, TOP, BOT = 1.08, 2.12, .04
PX = -5.64


def p(x, y):
    return np.array([x, y, 0.])


def txt(s, x, y, size=29, color=WHITE):
    return Text(s, font="Microsoft YaHei", font_size=size, color=color).move_to(p(x, y))


def num(s, x, y, color=WHITE, size=44):
    return MathTex(str(s), font_size=size, color=color).move_to(p(x, y))


def box(obj, color=GOLD, pad=.14):
    return SurroundingRectangle(obj, buff=pad, corner_radius=.09, color=color, stroke_width=2.6)


def moonlight():
    # A 0..10 grayscale landscape, with a moon against the night sky.
    r, c = np.indices((32, 64))
    a = np.full(r.shape, 2)
    for x, y in [(3,6),(9,2),(15,8),(18,4),(25,6),(49,10),(53,3),(59,8),(62,2)]:
        a[y,x] = 5
    a[(c-35.5)**2+(r-11.5)**2 <= 8.1**2] = 8
    for x, y, rad in [(32,9,1.7),(33,14,1.1),(38,6,1.3),(30,12,.9)]:
        a[(c-x)**2+(r-y)**2 < rad**2] = 7
    def ridge(vertices, shade):
        h = np.interp(c, *zip(*vertices))
        a[r >= np.round(h)] = shade
    ridge([(0,14),(6,17),(16,11),(26,18),(30,17),(35,20),(42,18),
           (46,19),(55,13),(63,17)], 4)
    ridge([(0,12),(9,17),(13,16),(21,20),(27,19),(36,23),(51,18),(59,20),(63,17)], 1)
    a[23:] = 2
    for j, left, right in [(23,30,43),(24,33,40),(25,29,37),(25,39,42),
                           (27,34,43),(29,30,36),(30,34,41)]:
        a[j,left:right] = 6 if j < 26 else 4
    ridge([(0,20),(12,24),(16,27),(23,28),(30,32),(44,34),(56,26),(63,24)],0)
    for x,y,h in [(2,22,11),(6,23,15),(10,25,10),(14,26,7),(19,28,5),
                  (52,30,7),(57,27,11),(61,26,14)]:
        for k in range(h):
            span = int((k/h)*h*.25) if k < h-1 else 0
            a[y-h+k,max(0,x-span):x+span+1] = 0
    assert tuple(a[11,43:45]) == (8,2)
    return a


def picture(a, width, x, y, mint=False):
    tint = np.array([101,239,189] if mint else [255]*3)
    rgb = np.rint(a[:,:,None] * tint / 10).astype(np.uint8)
    img = ImageMobject(rgb).set_resampling_algorithm(Resampling.NEAREST)
    img.width = width
    return img.move_to(p(x,y))


def square(v, x, y, size):
    shade = round(v*255/10)
    return Square(side_length=size, fill_opacity=1, fill_color="#"+f"{shade:02x}"*3,
                  stroke_width=1.8, color=SOFT).move_to(p(x,y))


def node(x,y,col,r=.43):
    return Circle(radius=r, color=col, stroke_width=3.2,
                  fill_color=col, fill_opacity=.10).move_to(p(x,y))


def wire(a,b):
    d = b.get_center()-a.get_center()
    u = d/np.linalg.norm(d)
    return Line(a.get_center()+u*a.width/2,b.get_center()-u*b.width/2,
                color=WIRE, stroke_width=2.6).set_z_index(-3)


def stream(*lines, color=GOLD):
    return AnimationGroup(*[
        ShowPassingFlash(l.copy().set_color(color).set_stroke(width=6).set_z_index(-2),
                         time_width=.42) for l in lines], lag_ratio=.08)


def tag(s,x,y,col=GOLD):
    t = num(s,x,y,col,35)
    bg = Rectangle(width=t.width+.15, height=.4, color=BLACK, stroke_width=0,
                   fill_opacity=1).move_to(t)
    return VGroup(bg,t)


def formula(words,colors):
    return VGroup(*[num(w,0,0,col,46) for w,col in zip(words,colors)]).arrange(
        RIGHT,buff=.17).move_to(p(0,-1.46))


class MoonNetwork(TeachingScene):
    def construct(self):
        self.camera.background_color = BLACK
        data = moonlight()
        landscape = picture(data,9.6,0,.54)
        title = txt("神经网络怎样找到月亮的边缘？",0,3.38,34)
        sample = p(12*.15,.54+4.5*.15)
        frame = Rectangle(width=.36,height=.21,stroke_width=3,color=GOLD).move_to(sample)
        halo = Circle(radius=.47,color=GOLD,stroke_width=2).move_to(sample)
        with self.narrate("moon"):
            self.play(FadeIn(landscape),Write(title),run_time=1.05)
            self.play(Create(halo),Create(frame),run_time=.68)

        tiles = [square(v,sample[0]+s*.075,sample[1],.15) for v,s in [(8,-1),(2,1)]]
        ink = [BLACK,WHITE]
        vals = [num(v,s*1.16,Y,ink[i],80) for i,(v,s) in enumerate([(8,-1),(2,1)])]
        names = [txt(w,s*1.16,-.56,29,SOFT) for w,s in [("左",-1),("右",1)]]
        scale = txt("亮度范围  0 – 10",0,3.16,26,SOFT)
        with self.narrate("pixels") as cue:
            self.add(*tiles)
            self.play(FadeOut(landscape,frame,halo,title),FadeIn(scale),
                      *[t.animate.scale(2.32/.15).move_to(p(s*1.16,Y))
                        for s,t in zip([-1,1],tiles)],run_time=1.22)
            cue.wait_until("values")
            self.play(LaggedStart(*[FadeIn(v,n,shift=UP*.1) for v,n in zip(vals,names)],
                                  lag_ratio=.85),run_time=1.2)
        seam = Line(p(0,Y-1.16),p(0,Y+1.16),color=GOLD,stroke_width=5)
        aim = txt("预测两个像素的亮度差",0,-1.58,29,GOLD)
        with self.narrate("task"):
            self.play(Create(seam),run_time=.55)
            self.play(FadeIn(aim,shift=UP*.12),run_time=.56)

        inodes = [node(X,y,BLUE_IN) for y in (TOP,BOT)]
        hidden = [node(H,y,GOLD) for y in (TOP,BOT)]
        out = node(O,Y,MINT,.58)
        headings = [txt(s,x,3.25,29,col) for s,x,col in [
            ("输入层",X,BLUE_IN),("隐藏层",H,GOLD),("输出层",O,MINT)]]
        iv = [num(v,X,y,BLUE_IN) for v,y in [(8,TOP),(2,BOT)]]
        paths = [wire(i,h) for h in hidden for i in inodes]
        ends = [wire(h,out) for h in hidden]
        q = num("?",O,Y,MINT,50)
        with self.narrate("network") as cue:
            self.play(FadeOut(scale,seam,aim,*vals),
                      *[t.animate.scale(.96/2.32).move_to(p(PX+s*.48,Y))
                        for s,t in zip([-1,1],tiles)],
                      *[n.animate.scale(.8).move_to(p(PX+s*.48,-.16))
                        for s,n in zip([-1,1],names)],
                      FadeIn(headings[0],*inodes),run_time=.78)
            self.play(*[TransformFromCopy(t,v) for t,v in zip(tiles,iv)],run_time=.56)
            cue.wait_until("middle")
            self.play(FadeIn(headings[1],*hidden),*[Create(l) for l in paths],run_time=.86)
            cue.wait_until("last")
            self.play(FadeIn(headings[2],out,q),*[Create(l) for l in ends],run_time=.92)

        ring = Circle(radius=.55,color=GOLD,stroke_width=2.8).move_to(hidden[0])
        ws = [tag(s,-2.23,y) for s,y in [("+1",TOP),("-1",.63),("-1",1.53),("+1",BOT)]]
        with self.narrate("weights") as cue:
            self.play(Create(ring), *[l.animate.set_color(GOLD) for l in paths[:2]],
                      run_time=.8)
            cue.wait_until("w")
            self.play(LaggedStart(*[FadeIn(w) for w in ws[:2]],lag_ratio=.33),run_time=.72)

        colors = [BLUE_IN,WHITE,GOLD,WHITE,BLUE_IN,WHITE,GOLD,WHITE,GOLD]
        plus = formula(["8",r"\times","1","+","2",r"\times","(-1)","=","6"],colors)
        minus = formula(["8",r"\times","(-1)","+","2",r"\times","1","=","-6"],colors)
        hv = [num(6,H,TOP,GOLD),num(0,H,BOT,SOFT)]
        neg = num("-6",H,BOT,RED_ERR,39)
        with self.narrate("sum") as cue:
            self.play(FadeIn(plus[1],plus[3],plus[5]),
                      TransformFromCopy(iv[0],plus[0]),TransformFromCopy(iv[1],plus[4]),
                      run_time=.87)
            self.play(TransformFromCopy(ws[0][1],plus[2]),TransformFromCopy(ws[1][1],plus[6]),
                      run_time=.87)
            cue.wait_until("total")
            self.play(stream(*paths[:2]),FadeIn(plus[7],plus[8]),run_time=.75)
            self.play(TransformFromCopy(plus[8],hv[0]),run_time=.55)
        with self.narrate("negative") as cue:
            self.play(ring.animate.move_to(hidden[1]),FadeOut(plus),
                      *[l.animate.set_color(WIRE) for l in paths[:2]],
                      *[l.animate.set_color(GOLD) for l in paths[2:]],
                      FadeIn(*ws[2:]),run_time=.7)
            self.play(FadeIn(*[minus[i] for i in [0,1,3,4,5]]),
                      TransformFromCopy(ws[2][1],minus[2]),
                      TransformFromCopy(ws[3][1],minus[6]),run_time=.88)
            cue.wait_until("neg")
            self.play(stream(*paths[2:]),FadeIn(minus[7],minus[8]),run_time=.64)
            self.play(TransformFromCopy(minus[8],neg),run_time=.53)

        relu = MathTex(r"\mathrm{ReLU}(z)=\max(0,z)",font_size=42).move_to(p(-2.45,-1.46))
        posrule = num(r"6\mapsto 6",1.56,-1.46,GOLD,42)
        negrule = num(r"-6\mapsto 0",4.65,-1.46,SOFT,42)
        with self.narrate("relu") as cue:
            self.play(FadeOut(minus,ring),*[l.animate.set_color(WIRE) for l in paths[2:]],
                      run_time=.4)
            self.play(Write(relu),run_time=1.22)
            cue.wait_until("pos")
            self.play(FadeIn(posrule),Indicate(hv[0],color=GOLD),run_time=.74)
            cue.wait_until("zero")
            self.play(FadeIn(negrule),ReplacementTransform(neg,hv[1]),
                      hidden[1].animate.set_color(WIRE),run_time=.86)

        roles = [txt(w,1.92,y,24,SOFT) for w,y in [("左边更亮",2.53),("右边更亮",-.37)]]
        with self.narrate("features") as cue:
            self.play(FadeOut(relu,posrule,negrule),FadeIn(roles[0]),
                      hidden[0].animate.set_fill(GOLD,.23),run_time=.65)
            cue.wait_until("right")
            self.play(FadeIn(roles[1]),Create(ring),run_time=.63)

        w1 = tag("0.5",2.51,1.62,MINT)
        w2 = tag("1",2.51,.54,MINT)
        expr = formula(["6",r"\times","0.5","+","0",r"\times","1","=","?"],
                       [GOLD,WHITE,MINT,WHITE,SOFT,WHITE,MINT,WHITE,MINT])
        with self.narrate("readout") as cue:
            self.play(FadeOut(ring,*ws),FadeIn(w1,w2),ends[0].animate.set_color(MINT),
                      run_time=.64)
            self.play(TransformFromCopy(hv[0],expr[0]),TransformFromCopy(hv[1],expr[4]),
                      TransformFromCopy(w1[1],expr[2]),TransformFromCopy(w2[1],expr[6]),
                      FadeIn(*[expr[i] for i in [1,3,5]]),run_time=.95)
            cue.wait_until("predict")
            self.play(FadeIn(expr[7],expr[8]),run_time=.45)
        result = num(3,O,Y,MINT,53)
        answer = num(3,0,0,MINT,46).move_to(expr[-1])
        truth = VGroup(txt("目标",0,0,27,WHITE),num("8-2=6",0,0,WHITE,41)).arrange(
            RIGHT,buff=.25).move_to(p(2.96,-1.46))
        with self.narrate("miss") as cue:
            self.play(stream(ends[0],color=MINT),ReplacementTransform(expr[-1],answer),
                      run_time=.7)
            self.play(FadeOut(q),TransformFromCopy(answer,result),run_time=.54)
            cue.wait_until("truth")
            work = VGroup(*expr[:-1],answer)
            self.play(work.animate.shift(LEFT*2.8),run_time=.53)
            self.play(FadeIn(truth),run_time=.5)

        base, dest, level = -3.9,3.9,-1.54
        axis = Line(p(base,level),p(dest,level),color=WIRE,stroke_width=4)
        ticks = VGroup(*[Line(p(x,level-.1),p(x,level+.1),stroke_width=2,color=SOFT)
                         for x in np.linspace(base,dest,7)])
        marker = Line(p(dest,level-.25),p(dest,level+.25),color=WHITE,stroke_width=3)
        goal = VGroup(txt("目标",0,0,25),num("6",0,0,WHITE,38)).arrange(
            RIGHT,buff=.14).move_to(p(4.96,level))
        pred = txt("预测",base-1,level,25,MINT)
        bar = Line(p(base,level),p(0,level),stroke_width=7,color=MINT)
        err = Line(p(0,level),p(dest,level),stroke_width=6,color=RED_ERR)
        gap = txt("误差  3",1.95,-1.05,24,RED_ERR)
        knob = Dot(p(0,level),color=MINT,radius=.105)
        focus = box(w1,MINT,.12)
        with self.narrate("learn") as cue:
            self.play(FadeOut(work,truth),run_time=.37)
            self.play(FadeIn(pred,axis,ticks,marker,goal),Create(bar),run_time=.72)
            self.play(FadeIn(knob,gap),Create(err),run_time=.65)
            cue.wait_until("one")
            self.play(Create(focus),run_time=.65)

        # Vary only the first output coefficient. The gap and readout use the same scalar.
        t = ValueTracker(.5)
        def live(n,places,x,y,size):
            return DecimalNumber(n,num_decimal_places=places,font_size=size,
                                 color=MINT,edge_to_fix=ORIGIN).move_to(p(x,y))
        wnum = live(.5,2,2.51,1.62,35)
        onum = live(3,1,O,Y,43)
        back = Rectangle(width=1.03,height=.43,fill_color=BLACK,fill_opacity=1,
                         stroke_width=0).move_to(wnum)
        def redraw(mob):
            val = t.get_value()
            x = base+(dest-base)*val
            wnum.set_value(val).move_to(p(2.51,1.62))
            onum.set_value(6*val).move_to(p(O,Y))
            bar.put_start_and_end_on(p(base,level),p(x,level))
            knob.move_to(p(x,level))
            err.put_start_and_end_on(p(min(x,dest-.001),level),p(dest,level))
            err.set_opacity(min(1,(dest-x)*4))
            ends[0].set_stroke(width=2.6+5*(val-.5))
        fit_group = VGroup(ends[0],bar,err,knob,back,wnum,onum)
        with self.narrate("fit"):
            self.play(FadeOut(w1,result,gap),FadeIn(back,wnum,onum),
                      Transform(focus,box(back,MINT,.09)),run_time=.51)
            self.play(t.animate.set_value(1),UpdateFromFunc(fit_group,redraw),
                      run_time=3.38,rate_func=smooth)
            redraw(fit_group)
            self.remove(fit_group)
            self.add(ends[0],bar,err,knob,back,wnum,onum)
            self.play(goal.animate.set_color(MINT),FadeOut(focus),run_time=.54)

        w_final = tag("1",2.51,1.62,MINT)
        with self.narrate("reverse"):
            self.play(FadeOut(axis,ticks,marker,goal,pred,bar,knob,err,back,wnum,onum,*hv),
                      FadeIn(w_final,q),ends[0].animate.set_stroke(color=WIRE,width=2.6),
                      hidden[0].animate.set_fill(GOLD,.1),
                      hidden[1].animate.set_color(GOLD),run_time=.55)
            self.play(Swap(*tiles,path_arc=PI),Swap(*iv,path_arc=-PI/3),run_time=1.17)
        eq = formula(["0","+","6","=","6"],[SOFT,WHITE,GOLD,WHITE,MINT])
        with self.narrate("other") as cue:
            hv[0].move_to(hidden[1])
            hv[1].move_to(hidden[0])
            self.play(stream(*paths),run_time=.77)
            self.play(FadeIn(*hv),hidden[0].animate.set_color(WIRE),
                      hidden[1].animate.set_fill(GOLD,.23),run_time=.55)
            self.play(TransformFromCopy(hv[1],eq[0]),TransformFromCopy(hv[0],eq[2]),
                      FadeIn(eq[1]),run_time=.62)
            cue.wait_until("same")
            self.play(stream(ends[1],color=MINT),ends[1].animate.set_stroke(color=MINT,width=5.1),
                      FadeOut(q),FadeIn(eq[3],eq[4],num(6,O,Y,MINT,53)),run_time=.92)

        # Use the learned output weights (1,1) on all horizontal pairs.
        d = data[:,:-1]-data[:,1:]
        response = np.zeros_like(data)
        response[:,:-1] = np.maximum(d,0)+np.maximum(-d,0)
        width,mid,cy = 6.16,3.42,.9
        original = picture(data,width,-mid,cy)
        field = picture(response,width,mid,cy,True)
        captions = [txt("原图",-mid,3.01,30,BLUE_IN),txt("左右亮度差",mid,3.01,30,MINT)]
        borders = [Rectangle(width=width,height=width/2,color=WIRE,stroke_width=1.7
                             ).move_to(p(cx,cy)) for cx in [-mid,mid]]
        arrow = Arrow(p(-.25,cy),p(.25,cy),buff=0,stroke_width=3,color=SOFT,
                      max_tip_length_to_length_ratio=.32)
        mask = Rectangle(width=width,height=width/2,color=BLACK,fill_opacity=1,
                         stroke_width=0).move_to(field)
        scan = VGroup(*[Line(p(cx-width/2,cy+width/4),p(cx-width/2,cy-width/4),
                             color=col,stroke_width=3) for cx,col in [(-mid,GOLD),(mid,MINT)]])
        def sweep(m,a):
            span = width*(1-a)
            m.stretch_to_fit_width(max(.001,span)).move_to(p(mid+width/2-span/2,cy))
        with self.narrate("scan"):
            self.play(*[FadeOut(m) for m in list(self.mobjects)],run_time=.43)
            self.add(field,mask)
            self.play(FadeIn(original,*borders,*captions,arrow),run_time=.62)
            self.play(UpdateFromAlphaFunc(mask,sweep),scan.animate.shift(RIGHT*width),
                      run_time=3.02,rate_func=smooth)
            self.remove(mask,scan)
        legend = VGroup(txt("亮度差小",0,0,24,SOFT),
                        *[Square(side_length=.27,stroke_width=0,fill_opacity=1,
                                 fill_color=interpolate_color(BLACK,ManimColor(MINT),i/10))
                          for i in range(1,11)],txt("亮度差大",0,0,24,MINT)
                       ).arrange(RIGHT,buff=.09).move_to(p(0,-1.49))
        markers = [Circle(radius=.87,color=GOLD,stroke_width=2.5).move_to(
            p(cx+4*width/64,cy+4*width/64)) for cx in [-mid,mid]]
        with self.narrate("edge") as cue:
            self.play(FadeIn(legend),run_time=.65)
            cue.wait_until("moon")
            self.play(*[Create(m) for m in markers],run_time=.85)
