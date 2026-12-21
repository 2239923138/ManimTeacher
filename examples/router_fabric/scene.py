from manim import *
from manim_teacher.scene import TeachingScene

A,B,C,D,W,R = "#52E4CE","#FFBC62","#A99BFF","#597187","#DCE9F6","#FF707B"
def p(x,y): return RIGHT*x+UP*y
def t(s,x,y,c=W,n=29):
    return Text(s,font="Microsoft YaHei",font_size=n,color=c).move_to(p(x,y))
def box(x,y,w,h,c=D):
    return RoundedRectangle(width=w,height=h,corner_radius=min(.12,h/5),color=c,stroke_width=2.4,fill_color=c,fill_opacity=.115).move_to(p(x,y))
def line(x,y,u,v,c=D,w=4):
    return Line(p(x,y),p(u,v),color=c,stroke_width=w)
def arr(x,y,u,v,c=W):
    return Arrow(p(x,y),p(u,v),buff=0,color=c,stroke_width=4,max_tip_length_to_length_ratio=.22,tip_length=.18)
def pack(x,y,c=A,s="A"):
    return VGroup(box(0,0,.78,.5,c).set_fill("#0C1B26",1),line(-.22,-.22,-.22,.22,c,2),t(s,.07,0,c,23)).move_to(p(x,y)).set_z_index(5)
def rail(pts,c):
    return VMobject(color=c,stroke_width=6).set_points_as_corners([p(*q) for q in pts])
def rim(m,c=B): return SurroundingRectangle(m,color=c,buff=.13,corner_radius=.07,stroke_width=3)
class RouterLab(TeachingScene):
    def construct(self):
        self.camera.background_color=BLACK
        def go(*a,d=1): self.play(*a,run_time=d)
        def clearboard(): go(FadeOut(*self.mobjects),d=.48)
        def write(m): return Write(m,stroke_width=1.1)
        def heading(s): return t(s,0,3.32,WHITE,36)
        def run(q,path,d):
            go(Create(path,rate_func=linear),MoveAlongPath(q,path,rate_func=linear),d=d)
        ys=[.25,-.77,-1.79]
        def banks(rows):
            g=VGroup()
            for i,y in enumerate(rows):
                g.add(t("I"+str(i+1),-6.12,y),line(-5.62,y,5.62,y),t("O"+str(i+1),6.13,y))
                for x in [-4.92,-3.94,3.94,4.92]: g.add(box(x,y,.92,.67).set_fill(BLACK,1))
            return g
        io=banks(ys)
        inner=box(0,-.77,5.7,2.95,D).set_fill("#08121E",1)
        q=pack(-4.92,.25)
        ask=heading("分组 A 从 I1 进入，走哪个出口？")
        dest=t("目的 IP   10.2.0.8",-5.27,1.35,A,22)
        with self.narrate("enter") as cue:
            go(write(ask),FadeIn(io),DrawBorderThenFill(inner),d=1.6)
            go(FadeIn(q,shift=RIGHT*.5),write(dest))
        with self.narrate("guess") as cue:
            go(q.animate.shift(.98*RIGHT),d=.7)
            unknown=t("？",0,-.77,B,54)
            go(FadeIn(unknown))
        proc=t("路由选择处理机",-4.52,3.18,C,28)
        net=t("10.2.0.0/24",-.66,3.18,W,27)
        hop=t("192.0.2.2",3.68,3.18,C,27)
        route=VGroup(net,arr(1,3.18,2.18,3.18,C),hop)
        fib=VGroup(t("10.2.0.0/24",-.66,1.55,W,27),arr(1,1.55,2.18,1.55,A),t("O2",2.86,1.55,A),t("下一跳 MAC",4.96,1.55,A,24))
        with self.narrate("control") as cue:
            go(FadeOut(ask),FadeOut(unknown),write(proc),FadeIn(t("控制平面 · 软件",-4.52,2.47,C,22)),d=1.25)
            go(Create(DashedLine(p(-6.6,2.06),p(6.6,2.06),color=D,stroke_width=2)),write(t("路由表",-2.85,3.18,C,23)))
        with self.narrate("route") as cue:
            go(write(net),GrowArrow(route[1]),d=1.3)
            go(write(hop))
        with self.narrate("derive") as cue:
            go(write(t("转发表",-2.85,1.55,A,23)),TransformFromCopy(net,fib[0]),GrowArrow(fib[1]))
            go(TransformFromCopy(hop,VGroup(fib[2],fib[3])),d=1.45)
            go(FadeIn(t("数据平面 · 硬件",0,-1.77,A,22)))
        match=rim(fib[0])
        with self.narrate("lookup") as cue:
            go(Create(rim(dest)),Create(match))
            go(Transform(match,rim(fib[2])))
        road=rail([(-3.94,.25),(-2.5,.25),(-.62,.25),(.62,-.77),(3.94,-.77)],A)
        with self.narrate("forward") as cue:
            go(write(t("交换结构",-1.3,-.88,W,23)),d=.7)
            run(q,road,min(2.6,cue.remaining(pad=.7)))
        with self.narrate("scope") as cue:
            go(Indicate(route,color=C,scale_factor=1.05))
            go(q.animate.shift(RIGHT*.98),Indicate(fib[2],color=A))
            self.check_layout(network=net,next_hop=hop,entry=fib,addr=dest)
        clearboard()
        title=heading("输入端口   ·   从比特到 IP 分组")
        xs=[-4.65,0,4.65]
        stages=VGroup(*[t(s,x,2.27,W,28) for x,s in zip(xs,["①  物理层","②  数据链路层","③  网络层"])])
        bits=VGroup(*[line(-6+i*.29,.45,-6+i*.29,.45+h,A,5) for i,h in enumerate([.72,.25,.72,.72,.25,.25,.72,.25,.72,.72])])
        frame=VGroup(*[VGroup(box(x,.81,w,1,c),t(s,x,.81,c,22)) for x,w,s,c in [(-1.45,.97,"帧首",B),(0,1.88,"IP 分组",A),(1.45,.97,"帧尾",B)]])
        with self.narrate("bits") as cue:
            go(write(title),write(stages[0]),d=1.45)
            go(LaggedStart(*[Create(k) for k in bits],lag_ratio=.15),d=1.4)
        with self.narrate("strip") as cue:
            go(write(stages[1]),TransformFromCopy(bits,frame),d=1.45)
            go(*[FadeOut(frame[i],shift=DOWN*.85) for i in [0,2]],d=1.15)
        data=frame[1]
        lookup=t("查转发表 → O2",4.65,-.37,A,26)
        with self.narrate("data") as cue:
            go(write(stages[2]),data.animate.shift(4.65*RIGHT),d=1.6)
            go(write(lookup))
        ctrl=VGroup(box(0,-1.48,2.45,.76,C),t("路由信息",0,-1.48,C,25))
        with self.narrate("special") as cue:
            go(FadeIn(ctrl),d=.65)
            go(GrowArrow(arr(1.35,-1.48,2.76,-1.48,C)),write(t("路由选择处理机",4.65,-1.48,C,26)),d=1.55)
        clearboard()
        head=heading("输出端口   ·   一次只能发一个")
        slots=VGroup(*[box(-1.05-i*1.04,1.02,.98,.74) for i in range(3)])
        pipe=arr(-.44,1.02,6.3,1.02)
        lab=t("输出队列",-2.09,1.96,W,27)
        a,b,c,e,f=[pack(x,1.02,col,s) for x,col,s in [(-1.05,A,"A"),(-5.8,C,"B"),(-5.8,C,"C"),(-5.8,C,"D"),(-5.8,R,"E")]]
        with self.narrate("output") as cue:
            go(write(head),FadeIn(slots,lab),GrowArrow(pipe),d=1.25)
            go(FadeIn(a,shift=RIGHT*2))
        new=VGroup(box(1.5,1.02,.61,.54,B),box(2.98,1.02,.61,.54,B)).set_fill("#513619",1)
        with self.narrate("wrap") as cue:
            go(a.animate.move_to(p(2.24,1.02)))
            go(FadeIn(new,shift=DOWN*.42),write(t("新链路帧",2.24,1.96,B,26)))
            go(FadeIn(bits.move_to(p(5,1.82))),d=.8)
        with self.narrate("queue") as cue:
            for pkt,slot in zip([b,c,e],slots):
                self.add(pkt)
                go(pkt.animate.move_to(slot),d=.82)
            go(write(t("到达速率  >  发送速率",0,-.42,B,30)))
        with self.narrate("full") as cue:
            self.add(f)
            go(f.animate.move_to(p(-4.26,1.02)),Create(rim(slots)),d=1.2)
        with self.narrate("drop") as cue:
            go(f.animate.shift(DOWN*2.45),d=.95)
            go(Create(Cross(f,stroke_width=5)),write(t("丢弃",-3,-1.43,R,25)))
        with self.narrate("drain") as cue:
            go(FadeOut(a,new,shift=RIGHT*3),FadeOut(bits))
            go(b.animate.move_to(p(2.24,1.02)),c.animate.shift(RIGHT*1.04),e.animate.shift(RIGHT*1.04),d=1.4)
        clearboard()
        rows=[2,1,.0]
        io=banks(rows)
        mem=VGroup(box(0,1,3.1,2.85,C).set_fill("#171532",1),t("存储器",0,2,C,28),*[box(0,y,2.3,.55,C) for y in [1.12,.38]])
        a=pack(-3.94,2)
        mhead=heading("①  通过存储器交换")
        with self.narrate("mem") as cue:
            go(write(mhead),FadeIn(io,a),DrawBorderThenFill(mem),d=1.8)
        cpu=t("处理机",-5.03,-1.36,C,27)
        with self.narrate("interrupt") as cue:
            go(write(cpu),FadeIn(t("中断",-5.04,-.6,B,23)))
            run(a,rail([(-3.94,2),(-2.46,2),(-1.34,1.12),(0,1.12)],A),1.65)
            w=t("写  1 次",-1.88,-1.36,A,28)
            go(write(w),d=.75)
        with self.narrate("read") as cue:
            go(ReplacementTransform(cpu,t("查表 → O2",-5.03,-1.36,C,25)))
            run(a,rail([(0,1.12),(1.33,1.12),(2,1),(3.94,1)],A),1.65)
            r=t("读  1 次",.54,-1.36,A,28)
            go(write(r),write(t("+",-.68,-1.36)),d=.75)
        with self.narrate("two") as cue:
            total=t("2 次访问",3.45,-1.36,B,30)
            go(write(t("=",1.87,-1.36)),TransformFromCopy(VGroup(w,r),total))
        clearboard()
        cap=heading("每秒能读或写 8 次，能搬几个分组？")
        blocks=VGroup(*[box((i-3.5)*1.38,1.79,1.24,.94) for i in range(8)])
        with self.narrate("budget") as cue:
            go(write(cap),LaggedStart(*map(Create,blocks),lag_ratio=.12),d=1.9)
        pairs=VGroup()
        with self.narrate("pairs") as cue:
            for i in range(4):
                x=(i-1.5)*2.76
                pair=VGroup(t("写",x-.69,1.79,A),t("读",x+.69,1.79,C),line(x-1.2,1.1,x+1.2,1.1,B),t("分组 "+str(i+1),x,.64,B,25))
                pairs.add(pair)
                go(FadeIn(pair,shift=UP*.16),d=1.2 if i==0 else .65)
        with self.narrate("limit") as cue:
            eq=t("8 ÷ 2 = 4",0,-.47,W,34)
            go(TransformFromCopy(pairs,eq))
            go(ReplacementTransform(eq,t("理想上限   M / 2   个分组每秒",0,-.47,W,30)))
        with self.narrate("overhead") as cue:
            go(write(t("实际交换速率  <  M / 2",0,-1.62,B,32)),d=1.55)
        clearboard()
        io=banks(rows)
        bus=VGroup(box(0,1,.67,3.49,C).set_fill("#211844",1),*[Dot(p(0,y),radius=.102,color=C) for y in rows])
        a,b=pack(-3.94,2),pack(-3.94,1,B,"B")
        want=t("A → O2",-3.85,-1.16,A)
        wantb=t("B → O3",3.85,-1.16,B)
        with self.narrate("bus") as cue:
            go(write(heading("②  共享总线")),FadeIn(io),DrawBorderThenFill(bus),d=1.6)
            go(FadeIn(a,b),write(want),write(wantb))
        with self.narrate("busask") as cue:
            go(Create(rim(bus,C)),d=.85)
        wait=t("B 等待",-4.47,.49,B,21)
        road=rail([(-3.94,2),(0,2),(0,1),(3.94,1)],A)
        with self.narrate("busy") as cue:
            go(write(wait),d=.7)
            run(a,road,2.9)
        with self.narrate("free") as cue:
            go(FadeOut(wait,road),d=.5)
            run(b,rail([(-3.94,1),(0,1),(0,0),(3.94,0)],B),2.6)
            go(write(t("串行",0,-1.16,C)))
        clearboard()
        X=[-2.6,-.55,1.5]
        Y=[2.08,.88,-.32]
        h=VGroup(*[line(-5.53,y,2.03,y) for y in Y])
        v=VGroup(*[line(x,2.53,x,-1.46) for x in X])
        pins=VGroup(*[Dot(p(x,y),radius=.091,color=D,stroke_color=W,stroke_width=1.3) for x in X for y in Y])
        ins=VGroup(*[t("I"+str(i+1),-5.99,y) for i,y in enumerate(Y)])
        outs=VGroup(*[t("O"+str(i+1),x,-1.86) for i,x in enumerate(X)])
        a,b,c=pack(-4.68,Y[0]),pack(-4.68,Y[1],B,"B"),pack(-4.68,Y[2],C,"C")
        title=heading("③  纵横交换结构   Crossbar")
        count=t("3 横 + 3 纵",4.6,1.55,W,28)
        with self.narrate("grid") as cue:
            go(write(title),FadeIn(ins),Create(h),d=1.55)
            go(Create(v),FadeIn(outs),write(count),d=1.6)
        with self.narrate("nodes") as cue:
            go(LaggedStart(*map(FadeIn,pins),lag_ratio=.09),d=1.4)
            formula=t("2N 条线",4.6,.57,A)
            nodes=t("N² 个交叉点",4.6,-.36,C)
            go(write(formula),write(nodes))
            self.check_layout(title=title,inputs=ins,outputs=outs,count=count)
        note1=t("A → O2",4.6,1.95,A,32)
        note2=t("B → O3",4.6,.9,B,32)
        note3=t("C → O2",4.6,-.15,C,32)
        def switch(i,j,col):
            return Circle(radius=.18,stroke_width=4,color=col,fill_color=col,fill_opacity=.5).move_to(p(X[j],Y[i])).set_z_index(3)
        sa,sb,sc=switch(0,1,A),switch(1,2,B),switch(2,1,C)
        pa=rail([(-4.68,Y[0]),(X[1],Y[0]),(X[1],-1.32)],A)
        pb=rail([(-4.68,Y[1]),(X[2],Y[1]),(X[2],-1.32)],B)
        pc=rail([(-4.68,Y[2]),(X[1],Y[2]),(X[1],-1.32)],C)
        with self.narrate("select") as cue:
            go(FadeOut(count,formula,nodes),FadeIn(a),write(note1))
            go(Create(pa),DrawBorderThenFill(sa),d=1.8)
        with self.narrate("second") as cue:
            go(FadeIn(b),write(note2))
            go(Create(pb),DrawBorderThenFill(sb),d=1.5)
        ring=Circle(radius=.28,color=WHITE).move_to(p(X[1],Y[1]))
        with self.narrate("cross") as cue:
            openlabel=t("交叉但未接通",4.6,-.81,W,26)
            go(Create(ring),write(openlabel))
        with self.narrate("parallel") as cue:
            go(FadeOut(ring,openlabel),d=.5)
            go(MoveAlongPath(a,pa),MoveAlongPath(b,pb),d=3.1)
        with self.narrate("third") as cue:
            go(FadeIn(c),write(note3),Create(rim(outs[1],C)))
        blocked=t("输入端等待",4.6,-1.18,B,26)
        with self.narrate("conflict") as cue:
            hold=rim(c,C)
            go(Create(hold),write(blocked))
        with self.narrate("release") as cue:
            go(FadeOut(a,b,pa,pb,sa,sb,note1,note2,blocked,hold),d=.9)
            go(Create(pc),DrawBorderThenFill(sc),d=1)
            go(MoveAlongPath(c,pc),d=2.2)
        with self.narrate("nonblock") as cue:
            go(write(t("无阻塞",4.6,1.38,A,33)))
        clearboard()
        summary=heading("同样是排队，究竟在等什么？")
        labels=["存储器","共享总线","纵横交换","输出队列"]
        reasons=["每包一写一读","等总线空闲","等目标出口空闲","等线路发完上一帧"]
        ylist=[2.04,.87,-.3,-1.47]
        def sketch(i):
            if i==0: return VGroup(arr(-2,0,-.68,0,A),box(0,0,1,.68,C),arr(.68,0,2,0,A))
            if i==1: return VGroup(line(0,.45,0,-.45,C,8),arr(-2,.29,0,.29,A),arr(0,-.29,2,-.29,A),pack(-1.52,-.29,B,"B").scale(.83))
            if i==2: return VGroup(rail([(-2,.32),(0,.32),(0,-.43)],A),rail([(-2,-.19),(1.55,-.19),(1.55,-.43)],B),switch(0,1,A).move_to(p(0,.32)).scale(.6))
            return VGroup(*[pack(x,0,A,s) for x,s in zip([-.1,-1.04,-1.98],"ABC")],arr(.5,0,2,0))
        def recap(i):
            y=ylist[i]
            go(write(t(labels[i],-5,y)),FadeIn(sketch(i).move_to(p(-1.38,y))),write(t(reasons[i],3.57,y,A if i!=3 else B,28)),d=1.4)
        with self.narrate("review") as cue:
            go(write(summary),d=1.25)
        with self.narrate("answers") as cue:
            recap(0)
            cue.wait_until("bus")
            recap(1)
        with self.narrate("finish") as cue:
            recap(2)
            cue.wait_until("out")
            recap(3)

