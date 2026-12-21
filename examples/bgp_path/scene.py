from manim import *
from manim_teacher.scene import TeachingScene

B,G,Y,P,D,R = '#68C7FF','#69E4AD','#FFD66B','#C1A0FF','#92A4BC','#FF786E'
def t(s,x=0,y=0,c=WHITE,h=.37,w=12):
    a=Text(s,font="Microsoft YaHei",color=c).scale_to_fit_height(h)
    if a.width>w: a.scale_to_fit_width(w)
    return a.move_to([x,y,0])
def box(a,c=Y):
    return SurroundingRectangle(a,buff=.105,color=c,stroke_width=3)
def bar(x,y,w,h,c):
    return RoundedRectangle(width=w,height=h,corner_radius=.15,color=c,stroke_width=2,fill_color=c,fill_opacity=.055).move_to([x,y,0])
def arr(a,b,c=B):
    return Arrow(a.get_center(),b.get_center(),buff=.32,color=c,stroke_width=5,max_tip_length_to_length_ratio=.25)
def node(s,x,y):
    return VGroup(bar(x,y,.91,.54,D).set_fill(BLACK,1),t(s,x,y,WHITE,.255,.78)).set_z_index(2)
class BgpPath(TeachingScene):
    def construct(self):
        self.camera.background_color=BLACK
        def play(*a,d=.75): self.play(*a,run_time=d)
        def clearboard(): play(FadeOut(Group(*self.mobjects)),d=.48)
        def run(a,b,c=B,d=1.2):
            v=arr(a,b,c)
            dot=Dot(v.get_start(),radius=.095,color=c).set_z_index(5)
            play(GrowArrow(v),MoveAlongPath(dot,Line(v.get_start(),v.get_end())),d=d)
            self.remove(dot)
            return v
        def copy(a,b): play(TransformFromCopy(a,b,path_arc=.22),d=1.05)
        def title(s): return t(s,0,3.35,WHITE,.47)
        head=title('BGP   ·   去往 X，下一跳填谁？')
        domains=VGroup(*[bar(x,y,w,1.95,c) for x,y,w,c in [(-4.65,1.5,4.1,B),(0,2.5,3.65,P),(4.65,1.5,4.1,G)]])
        names=VGroup(t('AS1',-6.04,2.12,B,.3),t('AS2',-1.19,3.13,P,.3),t('AS3',5.94,2.12,G,.3))
        a,b,c,f,u,v,m,n,k,l,z=[node(s,x,y) for s,x,y in [('R1a',-6,1.44),('R1b',-4.65,2.05),('R1c',-4.65,.91),('R1d',-3.29,1.64),('R2a',-1.2,2.36),('R2d',1.2,2.36),('R2b',0,3.05),('R2c',0,1.91),('R3a',3.3,1.64),('R3c',4.65,.91),('R3b',4.56,2.04)]]
        nodes=VGroup(a,b,c,f,u,v,m,n,k,l,z)
        X=t('X',5.95,1.27,G,.48)
        links=VGroup(*[Line(i,j,color='#566779',stroke_width=2) for i,j in [(a,b),(a,c),(b,f),(c,f),(b,c),(u,m),(m,v),(u,n),(n,v),(u,v),(k,z),(k,l),(z,l),(z,X),(l,X)]])
        ext=VGroup(*[DashedLine(i,j,color=D,dash_length=.12) for i,j in [(f,u),(v,k),(c,l)]])
        intro=VGroup(t('域内路由',-3,1.4,D),t('RIP    /    OSPF',-3,.45,B,.52),t('域间路由',3,1.4,D),t('BGP-4',3,.45,G,.52),t('路径向量',3,-.48,G))
        with self.narrate("hook") as cue:
            play(FadeIn(head),FadeIn(intro[:2]))
        with self.narrate("asdef") as cue:
            play(FadeIn(t('AS   自治系统',-3,-.48,B)))
        with self.narrate("bgp") as cue:
            play(FadeIn(intro[2:]))
        with self.narrate("policy") as cue:
            play(Create(box(intro[4])))
        with self.narrate("map") as cue:
            clearboard()
            play(FadeIn(domains),FadeIn(names),FadeIn(links),FadeIn(nodes),FadeIn(X),d=1.1)
            play(Create(boxX:=box(X,G)))
        with self.narrate("prefix") as cue:
            example=t('X   =   203.0.113.0/24',0,-.85,G,.47)
            copy(X,example)
        with self.narrate("peer") as cue:
            legend=t('eBGP    跨 AS 通告路由',0,-.59,B)
            play(FadeOut(example),FadeOut(boxX),Create(ext),FadeIn(legend))
        with self.narrate("tcp") as cue:
            tcp=t('TCP    ·    179',0,-1.48,D)
            play(FadeIn(tcp),Create(pair:=box(VGroup(v,k),B)))
        with self.narrate("notice") as cue:
            play(FadeOut(pair),FadeOut(tcp))
            adv=run(k,v)
        with self.narrate("why") as cue:
            play(Indicate(adv,color=Y))
        with self.narrate("reverse") as cue:
            play(FadeOut(adv),FadeOut(legend))
            data=run(v,k,Y)
            note=t('数据    AS2  →  AS3  →  X',0,-.72,Y,.43)
            play(FadeIn(note))
        with self.narrate("fields") as cue:
            play(FadeOut(data),FadeOut(note))
            xs=[-5.3,-2.55,.55,4.45]
            hdr=VGroup(*[t(s,x,.035,D,.29) for x,s in zip(xs,['接收方','前缀','AS-PATH','NEXT-HOP'])])
            def row(who,y):
                return VGroup(t(who,xs[0],y,WHITE,.32),*[t('?',x,y,D,.36) for x in xs[1:]])
            r=row('AS2',-.57)
            play(FadeIn(hdr),FadeIn(r))
        with self.narrate("dest") as cue:
            def fill(q,src,out):
                play(FadeOut(q),TransformFromCopy(src,out,path_arc=.23),d=1.22)
            x0=t('X',xs[1],-.57,G)
            fill(r[1],X,x0)
        with self.narrate("path") as cue:
            adv=run(k,v)
            play(Create(focus:=box(names[2])))
        with self.narrate("single") as cue:
            p0=t('AS3',.55,-.57,G)
            fill(r[2],names[2],p0)
        with self.narrate("askip") as cue:
            play(FadeOut(focus),FadeOut(adv),Create(box(v)),Create(box(k)))
        with self.narrate("locate") as cue:
            # Clear only the two endpoint highlights.
            play(*[FadeOut(o) for o in self.mobjects if isinstance(o,SurroundingRectangle)])
            data=run(v,k,Y)
            def pin(i,j,s,x,y):
                point=i.get_center()+.28*(j.get_center()-i.get_center())
                lab=t(s,x,y,Y,.3)
                return VGroup(Line(point,lab.get_top()+UP*.06,color=Y,stroke_width=2),Dot(point,radius=.075,color=Y),lab).set_z_index(4)
            ip3=pin(k,v,'IP3a',2.04,1.22)
            play(FadeIn(ip3))
        with self.narrate("ip") as cue:
            h0=t('IP3a',4.45,-.57,Y)
            fill(r[3],ip3[2],h0)
        with self.narrate("read") as cue:
            first=VGroup(r[0],x0,p0,h0)
            play(Create(frame:=box(first)))
            self.check_layout(headers=hdr,first=first,nodes=nodes,X=X)
        with self.narrate("inside") as cue:
            play(FadeOut(frame),FadeOut(data))
            internal=run(v,u,P)
        with self.narrate("ibgp") as cue:
            inn=t('iBGP    R2d  →  R2a',0,-1.56,P)
            play(FadeIn(inn))
        with self.narrate("same") as cue:
            play(Create(keep:=box(VGroup(p0,h0),P)))
        with self.narrate("rule") as cue:
            play(FadeOut(keep),FadeOut(inn),FadeOut(internal))
            deny=t('普通 iBGP    R2d  →  R2a  ↛  R2b',0,-1.54,R)
            play(FadeIn(deny))
        with self.narrate("mesh") as cue:
            play(FadeOut(deny))
            fan=VGroup(*[arr(v,j,P) for j in [m,n,u]])
            play(*[GrowArrow(o) for o in fan])
        with self.narrate("out") as cue:
            play(FadeOut(fan))
            left=run(u,f)
            s=row('AS1  路由 1',-1.24)
            play(FadeIn(s))
        with self.narrate("change") as cue:
            x1=t('X',-2.55,-1.24,G)
            fill(s[1],x0,x1)
        with self.narrate("prepend") as cue:
            p1=t('AS2',-.16,-1.24,P)
            p2=t('AS3',1.26,-1.24,G)
            fill(s[2],p0,p2)
            copy(names[1],p1)
        with self.narrate("next") as cue:
            ip2=pin(u,f,'IP2a',-2.06,1.22)
            play(FadeIn(ip2))
            h1=t('IP2a',4.45,-1.24,Y)
            fill(s[3],ip2[2],h1)
        with self.narrate("compare") as cue:
            play(Create(both:=box(VGroup(h0,h1))))
        with self.narrate("low") as cue:
            play(FadeOut(both),FadeOut(left))
            low=run(l,c,B,1.68)
            q=row('AS1  路由 2',-1.91)
            play(FadeIn(q))
        with self.narrate("test") as cue:
            play(Indicate(l))
        with self.narrate("direct") as cue:
            x2=t('X',-2.55,-1.91,G)
            p3=t('AS3',.55,-1.91,G)
            fill(q[1],X,x2)
            fill(q[2],names[2],p3)
        with self.narrate("other") as cue:
            ipC=pin(l,c,'IP3c',3.35,.55)
            play(FadeOut(low),FadeIn(ipC))
            h2=t('IP3c',4.45,-1.91,Y)
            fill(q[3],ipC[2],h2)
            second=VGroup(s[0],x1,p1,p2,h1)
            third=VGroup(q[0],x2,p3,h2)
            self.check_layout(headers=hdr,first=first,second=second,third=third)
        with self.narrate("two") as cue:
            play(Create(select:=box(VGroup(second,third),B)))
        with self.narrate("assume") as cue:
            play(Transform(select,box(second)),first.animate.set_opacity(.2),third.animate.set_opacity(.2))
        with self.narrate("local") as cue:
            play(Create(aa:=box(a)))
        with self.narrate("igp") as cue:
            play(FadeOut(aa),FadeOut(first),FadeOut(third),FadeOut(select),FadeOut(hdr))
            route=VGroup(*[Line(i,j,color=Y,stroke_width=5) for i,j in [(a,b),(b,f),(f,u)]])
            play(LaggedStart(*[Create(o) for o in route],lag_ratio=.8),d=1.8)
        with self.narrate("fib") as cue:
            play(second.animate.shift(UP*.91))
            fib=t('R1a 转发表     X    →    R1b    /    接口 0',0,-1.53,Y,.4)
            copy(b,fib)
        with self.narrate("packet") as cue:
            ball=Dot(a.get_center(),color=Y,radius=.115).set_z_index(6)
            for j in [b,f,u]: play(ball.animate.move_to(j),d=min(.95,cue.remaining()*.42))
        with self.narrate("diff") as cue:
            play(Create(box(h1)),Create(box(fib)))
        with self.narrate("business") as cue:
            clearboard()
            play(FadeIn(title('谁愿意替别的 AS 转发？')))
            mid=node('本域',0,1)
            L=node('甲',-4,1)
            H=node('乙',4,1)
            play(FadeIn(VGroup(L,mid,H)))
        with self.narrate("stub") as cue:
            r1=run(L,mid)
            def desc(s): return t(s,0,-.58,WHITE,.42)
            label=desc('末梢 AS    ·    不提供过境转发')
            play(FadeIn(label),Create(Cross(Line([1.6,.65,0],[2.3,1.35,0]),stroke_width=6)))
        with self.narrate("multi") as cue:
            play(FadeOut(label),Create(Line(mid,H,color=D).set_z_index(-1)),FadeIn(label2:=desc('多归属    ·    连接多个 AS')))
        with self.narrate("transit") as cue:
            play(FadeOut(label2),*[FadeOut(o) for o in self.mobjects if isinstance(o,Cross)])
            run(mid,H)
            play(FadeIn(desc('转接 AS    ·    提供过境服务')))
        with self.narrate("peerbiz") as cue:
            play(FadeIn(t('对等互联    ·    双方约定交换范围',0,-1.55,B)))
        with self.narrate("loop") as cue:
            clearboard()
            A,F,C,S=[node(i,x,y) for i,x,y in [('AS1',0,3),('AS2',-3.7,1),('AS3',3.7,1),('AS6',5.85,1)]]
            play(FadeIn(VGroup(A,F,C,S)),FadeIn(t('X',5.85,.24,G)))
            run(S,C)
            path=VGroup(t('AS6',2.4,-.95,G,.45))
            play(FadeIn(path[0]),FadeIn(t('X',-4,-.95,G,.45)))
        with self.narrate("back") as cue:
            run(C,A)
            own=t('AS3',.8,-.95,B,.45)
            copy(C,own)
        with self.narrate("again") as cue:
            run(A,F)
            copy(A,t('AS1',-.8,-.95,WHITE,.45))
        with self.narrate("rejectq") as cue:
            run(F,C)
            copy(F,t('AS2',-2.4,-.95,WHITE,.45))
        with self.narrate("reject") as cue:
            play(Create(box(own,R)),Create(box(C,R)))
            play(FadeIn(t('拒收这条路由',0,-1.92,R,.38)))
        with self.narrate("choose") as cue:
            clearboard()
            heading=title('去往 X    ·    两条候选路由')
            play(FadeIn(heading))
            def col(x,s1,s2,s3):
                return VGroup(*[t(s,x,y,D if i==0 else WHITE,.33 if i==0 else .41,4.6) for i,(s,y) in enumerate([(s1,2.22),(s2,1.2),(s3,.14)])])
            ex=col(-4.95,'出口','R1d','R1c')
            pa=col(-1.14,'AS-PATH','AS2   AS3   AS5','AS4   AS5')
            pref=col(3.88,'LOCAL-PREF','200','100')
            play(FadeIn(ex),FadeIn(pa),FadeIn(pref))
        with self.narrate("which") as cue:
            play(Create(mark:=box(pa)))
        with self.narrate("pref") as cue:
            play(Transform(mark,box(pref)))
            play(pref[1].animate.set_color(Y),ex[1].animate.set_color(Y))
            result=desc('优先走 R1d').shift(DOWN*.61)
            play(FadeIn(result))
        with self.narrate("tie") as cue:
            play(FadeOut(result),ex[1].animate.set_color(WHITE),Transform(pref[1],pref[2].copy().move_to(pref[1])))
        with self.narrate("short") as cue:
            play(Transform(mark,box(pa)))
            play(pa[2].animate.set_color(Y),ex[2].animate.set_color(Y))
            play(FadeIn(short:=t('2  <  3     选 R1c',0,-1.2,Y,.45)))
        with self.narrate("count") as cue:
            play(Indicate(pa[2],color=G))
        with self.narrate("hot") as cue:
            play(FadeOut(short),FadeOut(mark),Transform(pa[1],t('AS2   AS5',-1.14,1.2,WHITE,.41)),pa[2].animate.set_color(WHITE),ex[2].animate.set_color(WHITE))
        with self.narrate("exit") as cue:
            play(FadeOut(pa),FadeOut(pref),FadeOut(ex),FadeOut(heading))
            play(FadeIn(title('热土豆路由    ·    尽早离开本 AS')))
            aa,bb,cc,dd=[node(s,x,y) for s,x,y in [('R1a',-2.6,.25),('R1b',-2.6,2),('R1c',2.6,.25),('R1d',2.6,2)]]
            play(FadeIn(VGroup(aa,bb,cc,dd)),Create(Line(aa,bb,color=D)),Create(Line(cc,dd,color=D)),Create(Line(aa,cc,color=D)),Create(Line(bb,dd,color=D)))
            play(FadeIn(t('各链路代价相同',0,-.64,D,.32)))
        with self.narrate("near") as cue:
            run(aa,cc,Y)
        with self.narrate("different") as cue:
            run(bb,dd,Y)
        with self.narrate("last") as cue:
            play(FadeIn(t('本地偏好高  →  AS 跳数少  →  域内代价低  →  ID 小',0,-1.67,B,.38)))
        with self.narrate("open") as cue:
            clearboard()
            play(FadeIn(title('BGP-4    ·    一次会话')))
            def msg(s,x,y,col): return t(s,x,y,col,.37,4.6)
            def event(i,s,meaning,col):
                y=2.18-i*1.05
                play(FadeIn(msg(s,-2.85,y,col)),FadeIn(msg(meaning,2.24,y,WHITE)))
            event(0,'OPEN','建立会话，协商参数',B)
        with self.narrate("alive") as cue:
            event(1,'KEEPALIVE','确认与保活',B)
        with self.narrate("update") as cue:
            event(2,'UPDATE','通告或撤销路由',G)
        with self.narrate("error") as cue:
            event(3,'NOTIFICATION','报告错误，关闭会话',R)
        with self.narrate("header") as cue:
            clearboard()
            play(FadeIn(title('BGP 通用首部    ·    19 字节')))
            def field(s,x,y,w,col):
                return VGroup(Rectangle(width=w,height=.82,color=col,fill_color=col,fill_opacity=.13),t(s,0,0,col,.31,w-.12)).move_to([x,y,0])
            top=VGroup(field('标记    16',-1.5,1.99,8,B),field('长度  2',3.65,1.99,2.3,Y),field('类型  1',5.7,1.99,1.8,G))
            play(FadeIn(top[0]))
        with self.narrate("length") as cue:
            play(FadeIn(top[1]))
            play(FadeIn(top[2]))
        with self.narrate("body") as cue:
            bg=field('BGP 首部',-.9,.73,3.2,B)
            copy(top,bg)
            body=field('报文主体',3.1,.73,4.8,P)
            play(FadeIn(body))
        with self.narrate("encap") as cue:
            play(FadeIn(field('TCP 首部',-3.65,.73,2.3,Y)))
            play(FadeIn(field('IP 首部',-5.8,.73,2,G)))
            play(FadeIn(t('BGP  →  TCP  →  IP',0,-1.04,WHITE,.43)))
        with self.narrate("quiz") as cue:
            clearboard()
            play(FadeIn(VGroup(domains,names,nodes,links,ext,X,ip3,hdr)))
            run(k,v)
            final=row('AS2',-.57)
            play(FadeIn(final))
        with self.narrate("answer") as cue:
            for i,src,obj in [(1,X,x0),(2,names[2],p0),(3,ip3[2],h0)]:
                fill(final[i],src,obj.copy().set_opacity(1))
        with self.narrate("recap") as cue:
            play(FadeIn(t('去哪里？       经过哪些 AS？       先交给谁？',.85,-1.67,Y,.37)))

