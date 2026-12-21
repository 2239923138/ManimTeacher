from manim import *
from manim_teacher.scene import TeachingScene

B,G,Y,M=BLUE_B,GREEN_B,YELLOW,GREY_B
def t(s,x,y,c=WHITE,z=29):
    return Text(s,font='Microsoft YaHei',font_size=z,color=c).move_to([x,y,0])
def node(s,x,y):
    return VGroup(Circle(.38,color=B,fill_color=BLACK,fill_opacity=1),t(s,0,0,WHITE,25)).move_to([x,y,0]).set_z_index(3)
def ring(n,c=Y):
    return Circle(.47,color=c).move_to(n)
def bar(a,b,c=GREY_B):
    return Line(a.get_center(),b.get_center(),color=c,stroke_width=4,buff=.39)
class OspfMap(TeachingScene):
    def construct(self):
        def play(*args,d=.85):
            self.play(*args,run_time=d)
        def clear():
            play(*[FadeOut(i) for i in self.mobjects],d=.45)
        def show(*objs):
            play(FadeIn(*objs))
        def send(pairs,c=Y):
            dots=[Dot(a.get_center(),radius=.115,color=c).set_z_index(6) for a,b in pairs]
            play(*[dot.animate.move_to(b) for dot,(_,b) in zip(dots,pairs)],d=1.16)
            self.remove(*dots)
        a,b,c,d=[node(k,x,y) for k,x,y in [('A',-6,.75),('B',-3,2.52),('C',-3,-1.02),('D',0,.75)]]
        ab,ac,ad,bd,cd=[bar(u,v) for u,v in [(a,b),(a,c),(a,d),(b,d),(c,d)]]
        w=[t(str(n),x,y,Y) for n,x,y in [(2,-4.76,2.03),(1,-4.79,-.5),(8,-3,1.12),(2,-1.21,2.03),(5,-1.2,-.5)]]
        graph=VGroup(ab,ac,ad,bd,cd,a,b,c,d,*w)
        head=t('OSPF   开放最短路径优先',0,3.46,B,33)
        q=t('A  到  D，走哪条？',3.65,1.65)
        with self.narrate("step1") as cue:
            show(head,graph,q)
        with self.narrate("step2") as cue:
            play(ad.animate.set_color(Y),TransformFromCopy(w[2],t('直连     8',3.6,.66,Y)))
        with self.narrate("step3") as cue:
            play(Create(bar(a,b,G)),Create(bar(b,d,G)),d=1.25)
            show(t('经 B     2 + 2 = 4',3.6,-.25,G))
        with self.narrate("step4") as cue:
            show(t('经 C     1 + 5 = 6',3.6,-1.16))
        with self.narrate("step5") as cue:
            play(Indicate(w[3]),Create(ring(a)))
        with self.narrate("step6") as cue:
            clear()
            self.check_layout(A=a,B=b,C=c,D=d,**{'cost'+str(i):v for i,v in enumerate(w)})
            ad.set_color(M)
            self.add(graph)
            show(t('链路状态通告   LSA',3.62,2.65,B))
            play(TransformFromCopy(w[0],t('B → A      2',3.62,1.56)),TransformFromCopy(w[3],t('B → D      2',3.62,.68)))
        with self.narrate("step7") as cue:
            send([(b,a),(b,d)])
            play(Create(ring(a)),Create(ring(d)))
        with self.narrate("step8") as cue:
            send([(a,c),(d,c),(a,d),(d,a)])
            play(Create(ring(c)))
        with self.narrate("step9") as cue:
            show(t('洪泛   ·   重复版本去重',3.6,-.58,Y,26))
        with self.narrate("step10") as cue:
            show(t('LSDB   区域拓扑',3.6,-1.52,G))
            play(*[i.animate.set_color(G) for i in [ab,ac,ad,bd,cd]])
        with self.narrate("step11") as cue:
            play(Indicate(a),Indicate(b))
        with self.narrate("step12") as cue:
            clear()
            for i in [ab,ac,ad,bd,cd]: i.set_color(M)
            self.add(graph)
            show(t('最短路径优先   SPF',0,3.45,B,33),ring(a,G),t('从 A 出发的暂定代价',3.65,2.68,B))
        rows=[t(s,3.6,y) for s,y in [('C       1',1.7),('B       2',.83),('D       8',-.04)]]
        with self.narrate("step13") as cue:
            play(*[TransformFromCopy(w[i],r) for i,r in zip([1,0,2],rows)],d=1.36)
        calc=t('1 + 5 = 6  <  8',3.6,-1.24,Y)
        with self.narrate("step14") as cue:
            play(Create(ring(c,G)),rows[0].animate.set_color(G),ac.animate.set_color(G))
            play(TransformFromCopy(w[4],calc))
            play(Transform(rows[2],t('D       6',3.6,-.04)))
        with self.narrate("step15") as cue:
            play(Create(ring(b,G)),rows[1].animate.set_color(G),ab.animate.set_color(G),FadeOut(calc))
        with self.narrate("step16") as cue:
            play(TransformFromCopy(w[3],t('2 + 2 = 4  <  6',3.6,-1.24,Y)))
            play(Transform(rows[2],t('D       4',3.6,-.04,G)),bd.animate.set_color(G),Create(ring(d,G)))
        with self.narrate("step17") as cue:
            send([(a,b)],G)
            play(TransformFromCopy(b,t('到 D    下一跳 B',-3,-1.97,G)))
        with self.narrate("step18") as cue:
            clear()
            for i in [ab,ac,ad,bd,cd]: i.set_color(M)
            self.add(graph)
            play(Transform(w[3],t('9',-1.21,2.03,RED_B)),bd.animate.set_color(RED_B))
            show(t('A 的旧记录    B → D    2',3.55,1.8,M,26))
        with self.narrate("step19") as cue:
            send([(b,a),(b,d)])
            show(t('新记录    B → D    9',3.55,.84,Y,26))
        with self.narrate("step20") as cue:
            show(t('经 B   11    经 C   6    直连   8',3.5,-.2,WHITE,23))
        with self.narrate("step21") as cue:
            play(ac.animate.set_color(G),cd.animate.set_color(G),TransformFromCopy(c,t('到 D    下一跳 C',3.55,-1.26,G)))
        with self.narrate("step22") as cue:
            clear()
            left,right=node('A',-5,3.2),node('B',5,3.2)
            show(left,right,t('A 缺少 B 的新版通告',0,3.2,Y))
            play(*[Create(DashedLine([x,2.73,0],[x,-1.98,0],color=M)) for x in [-5,5]])
        def packet(i,s,rev=False,both=False):
            y=2.05-i*.91
            x=4.98 if rev else -4.98
            ar=(DoubleArrow if both else Arrow)([x,y-.33,0],[-x,y-.33,0],buff=0,color=G if i>=3 else B,stroke_width=3)
            show(t(s,0,y,WHITE,24))
            play(GrowArrow(ar) if not both else Create(ar),d=1.12)
        with self.narrate("step23") as cue:
            packet(0,'1    Hello    问候',both=True)
        with self.narrate("step24") as cue:
            show(t('10 s',-5.95,2.05,Y,24),t('40 s',5.95,2.05,Y,24))
        with self.narrate("step25") as cue:
            packet(1,'2    DD    数据库描述',both=True)
        with self.narrate("step26") as cue:
            packet(2,'3    LSR    请求新版')
        with self.narrate("step27") as cue:
            packet(3,'4    LSU    携带 LSA',True)
        with self.narrate("step28") as cue:
            packet(4,'5    LSAck    确认收到')
        with self.narrate("step29") as cue:
            play(Create(ring(left,G)),Create(ring(right,G)))
            play(FadeIn(t('Full',0,-1.97,G,24)))
        with self.narrate("step30") as cue:
            clear()
            show(t('链路状态的维护',0,3.2,B,34))
            play(Create(Arrow([-5.9,1,0],[6,1,0],buff=0,color=M)))
            show(t('发生变化',-3.8,1.8,Y),Dot([-3.8,1,0],color=Y))
            play(FadeIn(t('立即通告',-3.8,.27,Y)))
        with self.narrate("step31") as cue:
            play(Create(Line([-3.8,1,0],[3.8,1,0],color=G)),FadeIn(t('30 min',0,1.56,G)))
            show(Dot([3.8,1,0],color=G),t('定期刷新',3.8,.27,G))
        with self.narrate("step32") as cue:
            show(t('同一条 LSA      序号 n    →    n + 1',0,-1.24))
        with self.narrate("step33") as cue:
            clear()
            ip=Rectangle(width=3.5,height=1.36,color=B).move_to([-4.25,1.5,0])
            h=Rectangle(width=4,height=1.36,color=G).move_to([-.5,1.5,0])
            body=Rectangle(width=4.5,height=1.36,color=WHITE).move_to([3.75,1.5,0])
            show(t('IPv4 数据报',0,3.16,WHITE,33),ip,t('IP 首部',-4.25,1.5,B),h,t('OSPFv2 首部',-.5,1.5,G),body,t('分组内容',3.75,1.5))
        with self.narrate("step34") as cue:
            play(TransformFromCopy(ip,t('协议 = 89',-4.25,.05,B)))
        with self.narrate("step35") as cue:
            play(TransformFromCopy(h,t('24 字节     类型 1 至 5',1.18,.05,G)))
            show(t('版本   ·   长度   ·   路由器 ID   ·   区域 ID   ·   校验和   ·   鉴别信息',0,-1.22,M,23))
        with self.narrate("step36") as cue:
            clear()
            show(t('一个自治系统 AS',-4.6,3.39,B,27))
        def area(x,y,w,h,s,dy,color):
            return VGroup(Ellipse(width=w,height=h,color=color,stroke_width=2,fill_opacity=.08).move_to([x,y,0]),t(s,x,y+dy,color,22))
        zones=[area(-4.72,1.15,3.9,3.35,'区域 1',1.1,B),area(0,-.72,4.9,2.8,'区域 2',-.94,B),area(4.72,1.15,3.9,3.35,'区域 3',1.1,B)]
        core=area(0,1.51,6.22,2.55,'0.0.0.0',.93,G)
        r={i:node('R'+str(i),x,y) for i,x,y in [(1,-5.55,1.45),(2,-4.75,.29),(3,-2.91,1.15),(4,0,.41),(5,0,1.36),(6,1.22,2.08),(7,2.91,1.15),(8,0,-.79),(9,5.45,1.15)]}
        links=[bar(r[i],r[j]) for i,j in [(1,3),(2,3),(3,5),(5,6),(5,7),(4,5),(4,8),(7,9)]]
        with self.narrate("step37") as cue:
            self.check_layout(**{'R'+str(i):n for i,n in r.items()})
            show(*zones,*r.values(),*links)
        with self.narrate("step38") as cue:
            show(core)
            send([(r[1],r[3])])
            send([(r[3],r[5])])
            send([(r[5],r[7])])
        marks=[ring(r[i]) for i in [3,4,7]]
        role=t('ABR   区域边界路由器',-4.38,-1.55,Y,24)
        with self.narrate("step39") as cue:
            play(*[Create(m) for m in marks],FadeIn(role))
        with self.narrate("step40") as cue:
            play(Indicate(zones[0]),Indicate(r[3]))
        with self.narrate("step41") as cue:
            play(*[m.animate.set_color(G) for m in marks],Create(ring(r[5],G)),Create(ring(r[6],G)),Transform(role,t('BR   主干路由器',-4.6,-1.55,G,25)))
        with self.narrate("step42") as cue:
            show(t('其他 AS',3.52,3.38,Y,24))
            play(GrowArrow(Arrow([2.77,3.29,0],[1.59,2.39,0],buff=.05,color=Y)),Transform(role,t('ASBR   自治系统边界',-4.57,-1.55,Y,23)))
        with self.narrate("step43") as cue:
            play(*[Indicate(z[1]) for z in zones])
        with self.narrate("step44") as cue:
            clear()
            ns=[node(str(i+1),3.14*np.cos(i*PI/3),.67+2.15*np.sin(i*PI/3)) for i in range(6)]
            mesh=[bar(u,v) for i,u in enumerate(ns) for v in ns[i+1:]]
            show(*ns)
            play(LaggedStart(*[Create(e) for e in mesh],lag_ratio=.09),d=2)
        with self.narrate("step45") as cue:
            show(t('6 × 5 ÷ 2 = 15',0,3.53,Y))
        with self.narrate("step46") as cue:
            show(ring(ns[0],Y),ring(ns[3],G),t('DR',4.38,.67,Y),t('BDR',-4.48,.67,G))
        with self.narrate("step47") as cue:
            play(*[FadeOut(mesh[k]) for k in [5,7,8,10,11,14]],d=1.4)
            show(t('4 × 2 + 1 = 9',0,-2,G,27))
        with self.narrate("step48") as cue:
            play(Indicate(ns[1]),Indicate(ns[2]))
        with self.narrate("step49") as cue:
            play(Indicate(ns[0],color=Y))
        with self.narrate("step50") as cue:
            clear()
            w[2].become(t('4',-3,1.12,Y))
            w[3].become(t('2',-1.21,2.03,Y))
            for i in [ab,ac,ad,bd,cd]: i.set_color(M)
            self.add(graph)
            show(t('A 到 D    下一跳是谁？',3.63,1.68))
        with self.narrate("step51") as cue:
            play(*[e.animate.set_color(G) for e in [ad,ab,bd]])
            show(t('4  =  2 + 2',3.6,.65,G),t('等价多路径   ECMP',3.6,-.38,G,26))
        with self.narrate("step52") as cue:
            play(LaggedStart(*[FadeIn(t(s,x,3.46,col,27)) for s,x,col in [('洪泛 LSA',-4.8,Y),('→    同步 LSDB',-1.48,B),('→    SPF 算出下一跳',3.28,G)]],lag_ratio=.55),d=min(2.4,cue.remaining()))

