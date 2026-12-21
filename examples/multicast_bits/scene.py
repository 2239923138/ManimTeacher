from manim import *
from manim_teacher.scene import TeachingScene, lesson_text
C="#5ADCF5"
G="#68EDB1"
Y="#FFD16B"
R="#FF837B"
B="#9CB4CE"
D="#425873"
def pos(x,y): return np.array([x,y,0.])
def t(s,x,y,c=WHITE,n=30,w=12.9):
    a=lesson_text(s,font_size=n,color=c)
    if a.width>w: a.scale_to_fit_width(w)
    return a.move_to(pos(x,y))
def box(x,y,w,h,c=D,f="#0E1B2A"):
    return RoundedRectangle(width=w,height=h,corner_radius=min(.11,h*.2),stroke_color=c,stroke_width=2,fill_color=f,fill_opacity=1).move_to(pos(x,y))
def wire(a,b,c=D):
    return Line(a,b,color=c,stroke_width=3).set_z_index(-2)
def router(p):
    body=VGroup(Ellipse(width=.94,height=.38,color=C,fill_color="#124362",fill_opacity=1,stroke_width=2).shift(.13*DOWN),
                Rectangle(width=.94,height=.26,stroke_width=0,fill_color="#124362",fill_opacity=1),
                Ellipse(width=.94,height=.39,color=C,fill_color="#175A79",fill_opacity=1,stroke_width=2).shift(.13*UP))
    for i in (-1,1):
        for j in (-1,1):
            body.add(Arrow(pos(.045*i,.13+.02*j),pos(.32*i,.13+.127*j),buff=0,color=WHITE,stroke_width=2,max_tip_length_to_length_ratio=.32))
    return body.move_to(p)
def rack(x,y):
    return VGroup(*[VGroup(box(x,j,.98,.32,B),Dot(pos(x-.31,j),.05,color=G),wire(pos(x-.09,j),pos(x+.32,j),B).set_z_index(1)) for j in [y+.39,y,y-.39]])
def packet(p,c):
    return VGroup(box(0,0,.34,.24,c,c),Polygon(pos(-.055,.075),pos(.075,0),pos(-.055,-.075),fill_color=BLACK,fill_opacity=1,stroke_width=0)).move_to(p).set_z_index(6)
def field(s,x,y,w,c):
    return VGroup(box(x,y,w,.78,c),t(s,x,y,c,29,w-.18))
class MulticastBits(TeachingScene):
 def construct(self):
    play=self.play
    def erase():
        play(*[FadeOut(a) for a in list(self.mobjects)],run_time=.55)
        self.clear()
    def send(paths,color,count=1,duration=1.7):
        def trip(a,b):
            q=packet(a,color)
            return Succession(FadeIn(q,run_time=.12),MoveAlongPath(q,Line(a,b),rate_func=linear,run_time=1),FadeOut(q,run_time=.12))
        play(*[LaggedStart(*[trip(a,b) for _ in range(count)],lag_ratio=.29) for a,b in paths],run_time=duration)
    src=pos(-5.85,.55)
    hub=pos(-2.35,.55)
    ys=[2.4,.55,-1.3]
    branches=[pos(.97,y) for y in ys]
    switches=[pos(3.31,y) for y in ys]
    server=rack(*src[:2])
    hosts=[];lan=[];links=[];rs=[]
    for i,(y,p,q) in enumerate(zip(ys,branches,switches)):
        rs.append(VGroup(router(p),t('R'+str(i+2),.97,y+.58,C,25)))
        links.append(wire(hub,p))
        lan.append(VGroup(wire(p,q),box(3.31,y,.78,.45,B),*[Dot(pos(3.09+.15*j,y),.036,color=B) for j in range(4)],wire(q,pos(4.18,y))))
        hosts.append(VGroup(*[RoundedRectangle(width=.192,height=.218,corner_radius=.035,color=B,stroke_width=1.45,fill_color=D,fill_opacity=.48).move_to(pos(4.26+.254*j,y+.29*k)) for k in [1,0,-1] for j in range(10)]))
    main=VGroup(server,t('视频源 M',-5.85,1.56,WHITE,27),wire(src,hub),router(hub),t('R1',-2.35,1.16,C,26))
    title=t('同一段视频，发几份？',-3.48,3.26,WHITE,35,6.6)
    total=t('3 × 30 = 90 台',5.38,3.35,WHITE,29)
    uni=t('单播    Unicast',-4.85,3.26,Y,34)
    multi=t('IP 多播    Multicast',-4.58,3.26,G,33)
    def numbers(s,c):
        return VGroup(t(s[0],-4.13,1.01,c,29),*[t(s[1],2.19,y+.34,c,25) for y in ys],
            *[t(s[1],-1.02 if i!=1 else -.69, [1.86,.91,-.78][i],c,25) for i in range(3)])
    nums=numbers(('90','30'),Y)
    one=numbers(('1','1'),G)
    self.check_layout(title=title,total=total,source=main[1],counter=nums[0])
    trunk=[(pos(-5.31,.55),pos(-2.82,.55))]
    fork=[(hub+(p-hub)*.14,p-(p-hub)*.14) for p in branches]
    last=[(p+.5*RIGHT,q-.39*RIGHT) for p,q in zip(branches,switches)]
    note=t('每个亮格代表一台主机',-4.17,-1.67,B,24)
    with self.narrate("intro") as cue:
        play(Write(title),FadeIn(main),run_time=1.25)
        play(LaggedStart(*[AnimationGroup(Create(l),FadeIn(r,a,h)) for l,r,a,h in zip(links,rs,lan,hosts)],lag_ratio=.24),run_time=1.65)
        play(Write(total),FadeIn(note),run_time=.85)
    with self.narrate("ask") as cue:
        play(FadeIn(packet(src+RIGHT*.81,Y)),run_time=.5)
        play(FadeOut(self.mobjects[-1]),run_time=.4)
    with self.narrate("uni") as cue:
        play(ReplacementTransform(title,uni),Write(nums[0]),run_time=.9)
        send(trunk,Y,7,2.7)
    with self.narrate("split") as cue:
        play(*[Write(a) for a in nums[4:]],run_time=.62)
        send(fork,Y,4,1.8)
        play(*[Write(a) for a in nums[1:4]],run_time=.5)
        send(last,Y,3,1.3)
    with self.narrate("load") as cue:
        play(*[LaggedStart(*[h.animate.set_fill(Y,1).set_stroke(Y) for h in row],lag_ratio=.09) for row in hosts],run_time=1.65)
        play(Create(SurroundingRectangle(nums[0],color=Y,buff=.1)),run_time=.6)
    group=t('目的地址：多播组 G',-4.34,-.76,G,27)
    with self.narrate("group") as cue:
        mark=self.mobjects[-1]
        play(FadeOut(mark,note,*nums),ReplacementTransform(uni,multi),*[row.animate.set_fill(D,.48).set_stroke(G) for row in hosts],run_time=1.25)
        play(Write(group),run_time=1.05)
    with self.narrate("single") as cue:
        play(TransformFromCopy(group,one[0]),run_time=.85)
        send(trunk,G,1,1.8)
    with self.narrate("rep") as cue:
        play(Indicate(main[3],color=G),run_time=.9)
        send(fork,G,1,2)
        play(*[Write(a) for a in one[4:]],run_time=.7)
    with self.narrate("lan") as cue:
        send(last,G)
        play(*[Write(a) for a in one[1:4]],run_time=.65)
    with self.narrate("local") as cue:
        play(*[LaggedStart(*[h.animate.set_fill(G,1) for h in row],lag_ratio=.085) for row in hosts],run_time=2.05)
    saving=t('源链路    90  →  1',-4.36,-1.63,G,31)
    with self.narrate("save") as cue:
        play(TransformFromCopy(one[0],saving),run_time=1.3)
    with self.narrate("route") as cue:
        play(LaggedStart(*[Indicate(a,color=C) for a in [main[3],*rs]],lag_ratio=.37),run_time=2.1)
    with self.narrate("history") as cue:
        play(FadeOut(group,saving),run_time=.45)
        play(Write(t('1992    MBONE',-4.3,-1.22,C,32)),run_time=1)
    erase()
    head=t('多播数据报的地址怎么填？',0,3.38,WHITE,35)
    xs=[-4.16,0,4.16]
    labels=VGroup(*[t(s,x,2.38,B,27) for s,x in zip(['源 IP','目的 IP','协议字段'],xs)])
    source=field('192.0.2.8',-4.16,1.57,3.86,WHITE)
    dest=field('239.129.2.3',0,1.57,3.86,G)
    proto=field('?',4.16,1.57,3.86,Y)
    scope=t('D 类    224.0.0.0  ～  239.255.255.255',0,-.14,G,34)
    prefix=t('1110',-3.35,-1.36,C,36)
    rest=t('xxxx    .    xxxxxxxx    .    xxxxxxxx    .    xxxxxxxx',1.47,-1.36,B,27,8.5)
    self.check_layout(head=head,labels=labels,source=source,dest=dest,proto=proto,scope=scope,prefix=prefix,rest=rest)
    with self.narrate("addr") as cue:
        play(Write(head),FadeIn(labels),run_time=1.1)
        play(DrawBorderThenFill(source),run_time=.85)
        play(DrawBorderThenFill(dest),FadeIn(proto),run_time=.95)
    with self.narrate("range") as cue:
        play(Write(scope),run_time=1.6)
    with self.narrate("prefix") as cue:
        play(Write(prefix),FadeIn(rest),run_time=1.3)
    with self.narrate("question") as cue:
        play(Indicate(proto,color=Y),run_time=1)
    ctrl=field('2    IGMP',4.16,1.57,3.86,Y)
    udp=field('17    UDP',4.16,1.57,3.86,G)
    host=rack(-4,-.65)
    rt=router(pos(4,-.65))
    line=wire(pos(-4,-.65),pos(4,-.65))
    management=t('成员报告（IGMPv2）',0,.1,Y,28)
    data=t('视频数据（UDP 示例）',0,.1,G,28)
    with self.narrate("igmp") as cue:
        play(FadeOut(scope,prefix,rest),ReplacementTransform(proto,ctrl),run_time=.8)
        play(FadeIn(host,rt,line,management,t('接收主机',-4,-1.72,B,26),t('本地路由器',4,-1.72,B,26)),run_time=.8)
        send([(pos(-3.45,-.65),pos(3.45,-.65))],Y,1,1.9)
    with self.narrate("udp") as cue:
        play(ReplacementTransform(ctrl,udp),ReplacementTransform(management,data),run_time=1)
        send([(pos(3.45,-.65),pos(-3.45,-.65))],G,3,2.45)
    loss=Cross(Square(side_length=.39),stroke_color=R,stroke_width=5).move_to(pos(0,-.65))
    with self.narrate("loss") as cue:
        send([(pos(3.45,-.65),pos(0,-.65))],G,1,1.25)
        play(Create(loss),ReplacementTransform(data,t('尽最大努力交付',0,.1,R,29)),run_time=.85)
    with self.narrate("icmp") as cue:
        play(ReplacementTransform(head,t('多播目的地址    →    不回 ICMP 差错',0,3.38,R,32)),run_time=1.4)
    with self.narrate("ping") as cue:
        play(FadeOut(*list(self.mobjects)),run_time=.6)
        play(Write(t('ping    ·    ICMP 回显请求',0,3,WHITE,36)),run_time=1)
        play(FadeIn(router(pos(-3,.6))),Create(wire(pos(-3,.6),pos(2,1.55))),Create(wire(pos(-3,.6),pos(2,-.35))),FadeIn(t('忽略请求',3.32,1.55,B),t('回显应答',3.32,-.35,G)),run_time=.75)
        send([(pos(2,-.35),pos(-2.55,.51))],G,1,1.35)
    erase()
    title=t('从 IPv4 组地址到以太网目的 MAC',0,3.5,WHITE,32)
    step=.267
    def xx(i): return (i-23.5)*step
    def bits(s,start,y):
        a=VGroup()
        for k,v in enumerate(s):
            i=start+k
            c=(C if i<20 else R if i<25 else G) if start else (Y if i<25 else G)
            a.add(VGroup(Rectangle(width=step-.009,height=.55,stroke_width=1.15,stroke_color=c,fill_color=c,fill_opacity=.13),t(v,0,0,c,22)).move_to(pos(xx(i),y)))
        return a
    addr=[239,129,2,3]
    mac=[1,0,94,1,2,3]
    binary=lambda ar: ''.join(format(b,'08b') for b in ar)
    ip=bits(binary(addr),16,1.81)
    eth=bits(binary(mac),0,-.48)
    dec=VGroup(*[t(str(v),xx(19.5+i*8),2.47,WHITE,29) for i,v in enumerate(addr)])
    hx=VGroup(*[t(f'{v:02X}',xx(3.5+i*8),-1.13,WHITE,29) for i,v in enumerate(mac)])
    name=t('IPv4    32 位',-4.6,1.81,C,29)
    label=t('MAC    48 位',-4.6,.42,Y,27)
    first=t('固定 25 位',-1.76,.42,Y,24)
    low=t('复制低 23 位',3.38,.66,G,26)
    bounds=t('01-00-5E-00-00-00    ～    01-00-5E-7F-FF-FF',0,-1.96,Y,28)
    self.check_layout(title=title,name=name,dec=dec,ip=ip,eth=eth,hx=hx,label=label,first=first,low=low,bounds=bounds)
    with self.narrate("bits") as cue:
        play(Write(title),FadeIn(name,dec),run_time=1.45)
        play(LaggedStart(*[TransformFromCopy(dec[i],ip[8*i:8*i+8]) for i in range(4)],lag_ratio=.32),run_time=1.95)
    with self.narrate("fixed") as cue:
        play(Write(label),FadeIn(eth[:24]),run_time=1.65)
        play(Write(hx[:3]),run_time=.86)
    with self.narrate("flag") as cue:
        flag=SurroundingRectangle(eth[7],color=WHITE,buff=.045)
        play(Create(flag),run_time=.6)
    with self.narrate("zero") as cue:
        play(ReplacementTransform(flag,SurroundingRectangle(eth[24],color=WHITE,buff=.045)),FadeIn(eth[24]),Write(first),run_time=1.35)
        play(FadeOut(next(a for a in self.mobjects if isinstance(a,SurroundingRectangle))),run_time=.35)
    with self.narrate("low") as cue:
        play(Write(low),Create(Line(pos(xx(47)+.14,1.44),pos(xx(47)+.14,-.12),color=G)),run_time=.9)
        play(Create(Line(pos(xx(47)+.14,1.43),pos(xx(25)-.135,1.43),color=G)),run_time=1.65)
    with self.narrate("copy") as cue:
        play(TransformFromCopy(ip[16:],eth[32:]),run_time=1.55)
        play(TransformFromCopy(ip[9:16],eth[25:32]),run_time=1.55)
        play(Write(hx[3:]),run_time=.8)
    with self.narrate("convert") as cue:
        frame=SurroundingRectangle(VGroup(dec[1],ip[8:16]),color=WHITE,buff=.05)
        play(Create(frame),run_time=.6)
        play(ReplacementTransform(frame,SurroundingRectangle(VGroup(eth[24:32],hx[3]),color=WHITE,buff=.05)),run_time=1.35)
    with self.narrate("limits") as cue:
        play(FadeOut(self.mobjects[-1]),Write(bounds),run_time=1.6)
    erase()
    title=t('同一个 MAC，能确定是哪个组吗？',0,3.43,WHITE,34)
    a=field('239.129.2.3',-3.28,2.24,4.22,G)
    b=field('239.1.2.3',3.28,2.24,4.22,C)
    out=field('01-00-5E-01-02-03',0,-.42,5.35,Y)
    arrows=[Arrow(pos(j*3.28,1.8),pos(j*1.43,.05),buff=.06,color=B,stroke_width=3) for j in [-1,1]]
    with self.narrate("test") as cue:
        play(Write(title),FadeIn(a),run_time=1.25)
        play(TransformFromCopy(a,b),run_time=1)
    with self.narrate("same") as cue:
        play(Write(t('10000001',-4.46,1.15,G)),Write(t('00000001',4.46,1.15,C)),run_time=.92)
        play(*[GrowArrow(x) for x in arrows],run_time=.8)
        play(DrawBorderThenFill(out),run_time=1)
    with self.narrate("five") as cue:
        erase()
        play(FadeIn(ip),Write(t('固定 4 位',-4.56,1.81,C,27)),GrowArrow(Arrow(pos(-3.35,1.81),pos(-2.23,1.81),buff=.05,color=C)),run_time=1.3)
        play(Create(SurroundingRectangle(ip[4:9],buff=.05,color=R)),Write(t('舍去 5 位',-.4,2.74,R,28)),Write(t('保留 23 位',3.57,2.74,G,28)),run_time=1)
    with self.narrate("count") as cue:
        for val in [0,1,2,3,15,31]:
            target=bits('1110'+format(val,'05b'),16,1.81)[4:9]
            play(Transform(ip[4:9],target),run_time=.48)
    with self.narrate("answer") as cue:
        play(Write(t('2 × 2 × 2 × 2 × 2  =  32',-.55,.65,R,34)),run_time=1.5)
        play(FadeIn(out),Write(t('32  :  1',0,-1.62,Y,40)),run_time=1)
    erase()
    gate=field('网卡    01-00-5E-01-02-03',0,.9,5.9,Y)
    sub=t('本机只加入了 239.129.2.3',0,3.44,WHITE,32)
    with self.narrate("filter") as cue:
        play(Write(sub),FadeIn(a,b),run_time=1.4)
        play(FadeIn(gate),run_time=.7)
        play(*[GrowArrow(Arrow(pos(j*3.25,1.83),pos(j*2,1.33),buff=.04,color=Y)) for j in [-1,1]],run_time=.75)
    with self.narrate("ipcheck") as cue:
        play(TransformFromCopy(a,field('239.129.2.3',-3.28,-.48,4.22,G)),TransformFromCopy(b,field('239.1.2.3',3.28,-.48,4.22,C)),Write(t('IP 层',0,-.48,B,27)),run_time=1.85)
    with self.narrate("end") as cue:
        play(Write(t('匹配，向上交付',-3.28,-1.63,G,30)),run_time=1)
        self.wait(.88)
        play(Write(t('未加入，丢弃',3.28,-1.63,R,30)),run_time=1)


