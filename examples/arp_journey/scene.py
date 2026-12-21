from manim import *
from manim_teacher.scene import TeachingScene

IP,MAC,REQ,REP,SOFT,EDGE,BG="#66CAFF","#FFBB72","#FFDB61","#59E4B9","#B1C2D5","#30455E","#0B1623"
def p(x,y): return np.array([x,y,0.])
def txt(s,x,y,c=WHITE,n=25,w=12.5,mono=False):
    a=Text(s,font="Consolas" if mono else "Microsoft YaHei",font_size=n,color=c)
    if a.width>w:a.scale_to_fit_width(w)
    return a.move_to(p(x,y))
def box(x,y,w,h,c=EDGE,fill=BG,r=.11):
    return RoundedRectangle(width=w,height=h,corner_radius=r,stroke_width=2,color=c,fill_color=fill,fill_opacity=1).move_to(p(x,y))
def badge(s,x,y,w,c,n=24,h=.62):
    return VGroup(box(x,y,w,h,c),txt(s,x,y,c,n,w-.18))
def wire(a,b,c=EDGE,k=4):return Line(a,b,color=c,stroke_width=k)
def pc(x,y,name,addr="",c=IP):
    return VGroup(box(x,y,.99,.66,c),wire(p(x-.36,y-.17),p(x+.36,y-.17),c,2),
        wire(p(x,y-.33),p(x,y-.51),c),wire(p(x-.32,y-.52),p(x+.32,y-.52),c),
        txt(name,x,y+.045,c,24,.8,True),
        txt(addr or "主机 "+name,x,y-.89,WHITE,23,2.65))
def router(x,y,name="R"):
    g=VGroup(Circle(radius=.49,color=MAC,fill_color=BG,fill_opacity=1,stroke_width=3).move_to(p(x,y)))
    for d in (UR,DL,UL,DR):
        g.add(Arrow(p(x,y)+d*.04,p(x,y)+d*.295,buff=0,color=MAC,stroke_width=2,max_tip_length_to_length_ratio=.36))
    g.add(txt(name,x,y+.81,MAC,24))
    return g
def switch(x,y):
    return VGroup(box(x,y,1.4,.54,SOFT),*(box(x+i*.235,y,.14,.17,REP,EDGE,.02) for i in range(-2,3)),txt("交换机",x,y+.65,SOFT,22))
def pkt(s,c):
    return VGroup(box(0,0,1.04,.49,c,c,.08),txt(s,0,0,BLACK,20,.92,True))
def focus(a,c=REQ):
    return SurroundingRectangle(a,buff=.085,color=c,stroke_width=3,corner_radius=.1)
def layer(y,label,l,r,c):
    return VGroup(badge(label,-4.89,y,2.35,c),txt(l,-1.66,y,WHITE,26,3.7),Arrow(p(.54,y),p(1.64,y),buff=0,color=c,stroke_width=3),txt(r,3.93,y,c,26,4.28))
def frame(y,dest,src,typ,data,c):
    return VGroup(*(badge(s,x,y,w,k,23,.79) for s,x,w,k in [(dest,-4.61,3.32,MAC),(src,-1.5,2.77,MAC),(typ,1.12,2.34,SOFT),(data,4.32,3.9,c)]))
def tableline(y,cols,clr=WHITE):
    return VGroup(*(txt(s,x,y,clr,23,w) for s,x,w in zip(cols,[-4.73,-1.72,1.58,4.87],[2.85,2.94,3.28,3.04])))
class ArpJourney(TeachingScene):
    def construct(self):
        self.camera.background_color=BLACK
        def show(*a):self.play(FadeIn(*a,shift=UP*.09),run_time=.42)
        def hide(*a):self.play(FadeOut(*a),run_time=.32)
        def page(i,title):
            if self.mobjects:hide(*self.mobjects)
            show(badge(f"{i:02}",-5.95,3.37,.88,REP,22,.54),txt(title,-.59,3.37,WHITE,31,9.15),txt("ARP   /   IPv4",5.37,3.37,SOFT,20,2.16,True),
                 *(wire(p(-6.38+j*1.28,2.85),p(-5.19+j*1.28,2.85),REP if j<i else EDGE,3) for j in range(10)))
        def fly(a,b,s,c,d=.93):
            m=pkt(s,c).move_to(a)
            self.add(m)
            self.play(m.animate.move_to(b),run_time=d,rate_func=linear)
            self.remove(m)
        def flash(a,c=REQ):self.play(ShowPassingFlash(focus(a,c),time_width=.7),run_time=.95)
        def change(a,b):self.play(ReplacementTransform(a,b),run_time=.54)
        a,b,r=p(-5,1.43),p(5,1.43),p(0,1.43)
        def network():
            return VGroup(wire(a,r),wire(r,b),txt("209.0.0.0/24",-2.75,2.21,IP,21),txt("219.1.0.0/24",2.75,2.21,REP,21),
                pc(*a[:2],"A","209.0.0.5"),pc(*b[:2],"B","219.1.0.6",REP),router(*r[:2],"R1"),
                txt("209.0.0.1",-1.54,.89,MAC,21),txt("219.1.0.1",1.54,.89,MAC,21),
                Dot(r+LEFT*.51,.075,color=MAC),Dot(r+RIGHT*.51,.075,color=MAC))
        with self.narrate("start"):
            page(1,"地址解析协议   ·   第一帧交给谁？")
            show(network())
            inner=layer(-.36,"IP 数据报","A","B",IP)
            show(inner)
            outer=layer(-1.34,"以太网帧","A","B  还是  R1 左接口？",MAC)
            show(outer)
        with self.narrate("roles") as q:
            flash(inner,IP)
            q.wait_until("go")
            flash(outer,MAC)
        with self.narrate("route"):
            page(2,"先选下一跳，再查地址")
            show(txt("A    209.0.0.5 /24",0,2.22,IP,29))
            show(badge("目的地址",0,1.37,2.6,SOFT))
            for x in [-3.18,3.18]:
                show(wire(p(0,1.04),p(x,.53)),badge("直连网段内" if x<0 else "经默认网关",x,.18,4.92,IP if x<0 else MAC))
        with self.narrate("direct"):
            show(txt("发给 209.0.0.6",-3.18,-.59,WHITE,24))
            show(badge("查  209.0.0.6",-3.18,-1.46,4.92,IP))
        with self.narrate("via"):
            show(txt("发给 219.1.0.6",3.18,-.59,WHITE,24))
            show(badge("查  209.0.0.1",3.18,-1.46,4.92,MAC))
        with self.narrate("cache"):
            page(3,"同网段   ·   先查 A 的 ARP 高速缓存")
            show(pc(-5,1.81,"A","209.0.0.5"),pc(5,1.81,"B","209.0.0.6",REP))
            show(badge("查询键    209.0.0.6",0,1.63,5.7,REQ))
            show(tableline(.29,["IPv4 地址","MAC 地址","已缓存时间","类型"],SOFT),
                 wire(p(-6.1,-.1),p(6.1,-.1)),tableline(-.55,["209.0.0.1","R1 左接口","32 秒","动态"]))
        with self.narrate("miss"):
            show(badge("未命中     暂存数据报，发起 ARP 请求",0,-1.51,9.8,REQ))
        with self.narrate("request"):
            page(4,"拆开一个 ARP 请求")
            show(*(txt(s,x,2.38,SOFT,21) for s,x in zip(["目的 MAC","源 MAC","类型","帧的数据部分"],[-4.61,-1.5,1.12,4.32])))
            fr=frame(1.62,"FF:FF:FF:FF:FF:FF","A 的 MAC","0x0806","ARP 请求",REQ)
            show(fr)
            flash(fr[2])
        with self.narrate("sender"):
            show(wire(p(4.32,1.21),p(4.32,.81),REQ),box(0,-.48,12.5,2.54,REQ))
            show(txt("操作码  1    ·    请求",0,.38,REQ,22),txt("发送方",-4.92,-.41,SOFT),
                 txt("209.0.0.5",-1.68,-.41,IP),txt("00:00:C0:15:AD:18",3.16,-.41,MAC,26,5,True))
        with self.narrate("target"):
            unknown=txt("00:00:00:00:00:00",3.16,-1.18,REQ,26,5,True)
            show(txt("目标方",-4.92,-1.18,SOFT),txt("209.0.0.6",-1.68,-1.18,IP),unknown)
            flash(unknown)
        with self.narrate("difference") as q:
            flash(fr[0],MAC)
            q.wait_until("go")
            flash(unknown)
        L,S,T,X,R=p(-5.36,1.08),p(-1.85,.88),p(2.12,2.18),p(2.12,.02),p(5.29,.89)
        def lan():
            return VGroup(*(wire(S,v) for v in [L,T,X,R]),pc(*L[:2],"A","209.0.0.5"),switch(*S[:2]),pc(*T[:2],"B","209.0.0.6",REP),pc(*X[:2],"X","209.0.0.8",SOFT),router(*R[:2],"R1"),txt(".1",5.29,.28,MAC,22))
        with self.narrate("broadcast"):
            page(5,"广播请求   ·   谁是 209.0.0.6？")
            show(lan())
            msg=badge("请求     谁是 .6 ？请告诉 .5",0,-1.65,8.7,REQ)
            show(msg)
            fly(L,S,"REQ",REQ)
            copies=[pkt("REQ",REQ).move_to(S) for _ in range(3)]
            self.play(*(o.animate.move_to(v) for o,v in zip(copies,[T,X,R])),run_time=1.3)
            hide(*copies)
        with self.narrate("match"):
            show(txt("匹配",3.47,2.18,REP,21),txt("忽略",3.47,-.12,SOFT,21),txt("不转发",5.29,-.35,MAC,21))
            self.play(Flash(T,color=REP,flash_radius=.65))
        with self.narrate("learn"):
            learned=badge("B 记录    209.0.0.5  →  A 的 MAC",0,-1.65,9.75,REP)
            change(msg,learned)
        with self.narrate("reply"):
            ans=badge("单播应答    .6 的 MAC 是 08:00:2B:00:EE:0A",0,-1.65,11.4,REP)
            change(learned,ans)
            fly(T,S,"REP",REP)
            fly(S,L,"REP",REP)
            self.play(Flash(L,color=REP,flash_radius=.65))
        with self.narrate("switch"):
            page(6,"两个设备，各自学到了什么？")
            show(txt("交换机从收到的帧中学习源 MAC",0,2.23,SOFT,25))
            show(layer(1.45,"交换机表","A 的 MAC","连接 A 的端口",MAC))
            show(txt("A 从 ARP 应答中读取发送方信息",0,.49,SOFT,25))
            show(layer(-.29,"A 的缓存","209.0.0.6","08:00:2B:00:EE:0A",REP))
        with self.narrate("hit"):
            show(badge("再次发往 .6     缓存命中，直接封装",0,-1.47,10,REP))
        with self.narrate("payload"):
            page(6,"解析完成   ·   数据报终于出发")
            show(lan())
            data=frame(-1.63,"B 的 MAC","A 的 MAC","0x0800","IPv4 数据报",IP)
            show(data)
            fly(L,S,"IPv4",IP)
            fly(S,T,"IPv4",IP)
        with self.narrate("age"):
            note=badge("动态表项会老化     必要时重新解析",0,-1.63,10.2,REQ)
            change(data,note)
        with self.narrate("remote"):
            page(7,"跨网段   ·   B 换到了右侧网络")
            show(network())
            ipline=layer(-.36,"IP 地址","209.0.0.5","219.1.0.6",IP)
            show(ipline)
            question=layer(-1.4,"第一跳","A 的 MAC","查哪个 IP？",MAC)
            show(question)
        with self.narrate("gateway"):
            first=layer(-1.4,"第一跳","A 的 MAC","R1 左接口的 MAC",MAC)
            change(question,first)
            show(txt("查 209.0.0.1",-2.91,.92,REQ,18,1.8).shift(LEFT*.29+UP*.89))
            fly(a,r,"REQ",REQ,1.15)
            fly(r,a,"REP",REP,1.15)
        with self.narrate("first"):
            fly(a,r,"IPv4",IP,1.48)
            hide(first)
            flash(ipline,IP)
        with self.narrate("next"):
            last=layer(-1.4,"第二跳","R1 右接口的 MAC","B 的 MAC",MAC)
            show(txt("查 219.1.0.6",3.14,1.81,REQ,18,1.8))
            fly(r,b,"REQ",REQ,1.13)
            fly(b,r,"REP",REP,1.13)
            show(last)
        with self.narrate("second"):
            fly(r,b,"IPv4",IP,1.55)
            flash(last,MAC)
        pts=[p(x,1.78) for x in (-5.44,-1.87,1.87,5.44)]
        def chain():
            return VGroup(wire(pts[0],pts[3]),pc(-5.44,1.78,"H1","源主机"),router(-1.87,1.78,"R1"),router(1.87,1.78,"R2"),pc(5.44,1.78,"H2","目的主机",REP),
                *(txt(l,x,1.12,MAC,19) for l,x in zip(["左","右","左","右"],[-2.38,-1.36,1.36,2.38])))
        with self.narrate("multi"):
            page(8,"经过两台路由器，哪些地址会变？")
            show(chain())
            show(tableline(.31,["链路","源 IP → 目的 IP","源 MAC","目的 MAC"],SOFT),wire(p(-6.3,-.04),p(6.3,-.04)))
        rows=[]
        for i,(key,hop,src,dst) in enumerate([("one","H1 → R1","H1","R1 左接口"),("two","R1 → R2","R1 右接口","R2 左接口"),("three","R2 → H2","R2 右接口","H2")]):
            with self.narrate(key):
                g=tableline(-.42-i*.66,[hop,"H1 → H2",src,dst])
                g[1].set_color(IP)
                g[2:].set_color(MAC)
                rows.append(g)
                show(g)
                fly(pts[i],pts[i+1],"IPv4",IP,1.37)
        with self.narrate("constant") as q:
            flash(VGroup(*(g[1] for g in rows)),IP)
            q.wait_until("go")
            flash(VGroup(*(g[2:] for g in rows)),MAC)
        with self.narrate("matrix"):
            page(9,"四种情形，只问两个问题")
            show(txt("谁在发送？",-4.89,2.11,SOFT,24),txt("目的主机在直连网段",-.9,2.11,IP,24),txt("还要经过路由器",3.93,2.11,MAC,24))
            for y,name in [(1.05,"主机"),(-.19,"路由器")]:
                show(badge(name,-4.89,y,2.64,SOFT,25,.86))
        with self.narrate("localCases"):
            show(*(badge("查目的主机",-.9,y,4.48,IP,25,.86) for y in (1.05,-.19)))
        with self.narrate("farCases"):
            show(badge("查下一跳网关",3.93,1.05,4.47,MAC,24,.86),badge("查下一台路由器",3.93,-.19,4.47,MAC,24,.86))
            show(txt("先查路由选下一跳，再在出接口所在链路上解析。",0,-1.48,REP,26))
        with self.narrate("quiz"):
            page(10,"随堂题   ·   到底广播几次？")
            show(chain())
            show(txt("三段以太网   ·   相关 ARP 缓存均为空   ·   无丢包",0,.26,SOFT,24))
            options=VGroup(*(badge(s,x,-.83,3.35,REQ) for x,s in [(-4.2,"A     1 次"),(0,"B     2 次"),(4.2,"C     3 次")]))
            show(options)
        with self.narrate("solve"):
            hide(options)
            for i in range(3):
                fly(pts[i],pts[i+1],"REQ",REQ,.72)
                fly(pts[i+1],pts[i],"REP",REP,.53)
                show(badge(["H1 查 R1 左口","R1 查 R2 左口","R2 查 H2"][i],(i-1)*4.2,-.69,3.81,REP,22))
            show(txt("C     3 次广播请求  +  3 次单播应答",0,-1.65,REQ,28))
        with self.narrate("again"):
            page(10,"再发一次，还要广播吗？")
            show(chain())
            show(badge("路径不变，三处缓存都有效",0,.22,8.3,SOFT,25))
        with self.narrate("zero"):
            for i in range(3):fly(pts[i],pts[i+1],"IPv4",IP,.87)
            show(txt("0 次 ARP 广播     ·     仍然逐跳封装 3 个数据帧",0,-.94,REP,28))
        with self.narrate("recap"):
            page(10,"回到第一帧")
            show(network())
            show(layer(-.36,"最终目的 IP","发往 B","219.1.0.6",IP))
            show(layer(-1.36,"本跳目的 MAC","查 209.0.0.1","R1 左接口的 MAC",MAC))
