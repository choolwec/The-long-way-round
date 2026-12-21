"""Writes crates/world/data/templates.json. Run from the repository root."""
import json
T=[]
def t(id,name,fam,text,ops,roads,arms=None,size=(1,.8,1.5),adaptive=False,partial=False):
    T.append(dict(id=id,name=name,family=fam,text=text,size=size,roads=roads,ops=ops,**({"arms":arms} if arms else {}),**({"adaptive":True} if adaptive else {}),**({"partial":True} if partial else {})))
node=lambda id,x,y,z=0,**k:dict(op="node",id=id,at=[x,y],z=z,**k)
port=lambda id,x,y,z=0:dict(op="port",id=id,at=[x,y],z=z)
road=lambda f,to,ty,via=None,**k:dict(op="road",**{"from":f},to=to,type=ty,**({"via":via} if via else {}),**k)
rep=lambda n,*o:dict(op="rep",n=n,ops=list(o))
ring=lambda id,r,ty="ring",**k:dict(op="ring",id=id,r=r,type=ty,**k)
arms=lambda to,ln=70,ty="arm",**k:dict(op="arms",to=to,len=ln,type=ty,**k)
ctl=lambda n,kind:dict(op="control",node=n,kind=kind)
ban=lambda n,turn,arms=None:dict(op="ban",node=n,turn=turn,**({"from":arms} if arms else {}))
flag=lambda n,f:dict(op="flag",node=n,flag=f)
P,RB,S,I,G="Priority","Roundabout","Signals","Interchange","Crossing"
c0=node("c",0,0)
# ---- priority
t("p_t","T-junction",P,"Side road gives way to the main road.",[c0,arms("c",angles=[0,180,270])],{"arm":"local_2"},adaptive=True)
t("p_y","Y-junction",P,"Three roads at wide angles; the straightest pair goes first.",[c0,arms("c",angles=[0,140,220])],{"arm":"local_2"},adaptive=True)
t("p_x","Crossroads, give way",P,"The minor road gives way.",[c0,arms("c",angles=[0,90,180,270])],{"arm":"local_2"},adaptive=True)
t("p_x_stop","Crossroads, all stop",P,"Everyone stops, then goes in order of arrival.",[c0,arms("c",angles=[0,90,180,270]),ctl("c","all_stop")],{"arm":"local_2"},adaptive=True)
t("p_stagger","Staggered crossroads",P,"Two T-junctions side by side, safer than a crossroads.",[node("a",-25,0),node("b",25,0),port("w",-110,0),port("e",110,0),port("n",-25,85),port("s",25,-85),road("w","a","main"),road("a","b","main"),road("b","e","main"),road("n","a","side"),road("s","b","side")],{"main":"coll_2","side":"local_2"})
t("p_pocket","Crossroads with turn lanes",P,"Right-turners wait in their own lane, clear of through traffic.",[c0,arms("c",110,angles=[0,90,180,270],pocket=45)],{"arm":"coll_2"},adaptive=True)
t("p_slip","T-junction with slip lanes",P,"Left turns peel off on their own lanes past islands.",[node("c",0,0),port("w",-130,0),port("e",130,0),port("s",0,-130),node("w1",-60,0),node("e1",60,0),node("s1",0,-60),road("w","w1","main"),road("w1","c","main"),road("c","e1","main"),road("e1","e","main"),road("s","s1","side"),road("s1","c","side"),road("e1","s1","slip",[[26,-24]],d0=195,d1=255),road("s1","w1","slip",[[-26,-24]],d0=105,d1=165)],{"main":"coll_2","side":"coll_2","slip":"slip"})
t("p_refuge","Crossroads with refuges",P,"Islands let people cross one direction at a time.",[c0,arms("c",angles=[0,90,180,270]),flag("c","crossing")],{"arm":"coll_2_med"},adaptive=True)
# ---- roundabouts
R4=dict(angles=[0,90,180,270])
def rb(id,name,text,r,ri,arm,extra=[],n=(4,3,6),ln=70,**k): t(id,name,RB,text,[ring("r",r,**{x:y for x,y in k.items() if x in("ry",)}),arms("r",ln)]+extra,{"ring":ri,"arm":arm},arms=n,adaptive=True)
rb("r_mini","Mini roundabout","Fits a small crossroads.",10,"ring_1","local_2",n=(4,3,4),ln=50)
rb("r_1","Single-lane roundabout","Steady for light to medium traffic.",19,"ring_1","coll_2")
rb("r_2","Two-lane roundabout","More room for weaving.",30,"ring_2","art_4",ln=90)
rb("r_3","Three-lane roundabout","Large and fast; needs balanced flows.",44,"ring_3","art_6",ln=110)
rb("r_turbo","Turbo roundabout","Spiral lanes: choose your lane before you enter, no weaving.",32,"ring_2","art_4",[dict(op="turbo",ring="r")],ln=90)
rb("r_signal","Signalised roundabout","Lights share out the entries when one arm swamps the rest.",42,"ring_2","art_4",[ctl("r","signals")],ln=100)
t("r_hamburger","Hamburger roundabout",RB,"The main road runs straight across the middle under signals.",[ring("r",40,angles=[0,90,180,270]),arms("r",100,"main",angles=[0,180]),arms("r",80,"arm",angles=[90,270]),road("r:180","r:0","main"),ctl("r:0","signals"),ctl("r:180","signals")],{"ring":"ring_2","main":"art_4","arm":"coll_2"})
t("r_dogbone","Dog-bone roundabout",RB,"Two linked roundabouts handle four roads around an obstacle.",[ring("a",20,at=[-60,0],angles=[0,90,180,270]),ring("b",20,at=[60,0],angles=[0,90,180,270]),road("a:0","b:180","link"),*[x for p,a,x0,y0 in [("w","a:180",-160,0),("nw","a:90",-60,100),("sw","a:270",-60,-100),("e","b:0",160,0),("ne","b:90",60,100),("se","b:270",60,-100)] for x in (port(p,x0,y0),road(p,a,"arm"))]],{"ring":"ring_1","link":"coll_2","arm":"coll_2"})
t("r_bypass","Roundabout with bypass lanes",RB,"Left turns skip the roundabout altogether.",[ring("r",26,angles=[0,90,180,270]),rep(4,node("m",88,0),port("p",150,0),road("p","m","arm"),road("m","m+3","slip",[[52,-52]],d0=205,d1=245)),*[road(f"m.{k}",f"r:{k*90}","arm") for k in range(4)]],{"ring":"ring_2","arm":"art_4","slip":"slip"})
t("r_oval","Oval roundabout",RB,"Stretched to fit a long site and keep entries apart.",[ring("r",46,ry=22,angles=[0,60,120,180,240,300]),arms("r",80,angles=[0,60,120,180,240,300])],{"ring":"ring_2","arm":"coll_2"})
t("r_magic","Ring of mini roundabouts",RB,"Five small roundabouts around a larger one; traffic may circle either way.",[rep(5,ring("m",11,at=[52,0],angles=[0,125,235]),port("p",140,0),road("p","m:0","arm"),road("m:125","m+1:235","link",[[37.5,27.2]],d0=100,d1=152))],{"ring":"ring_1","arm":"coll_2","link":"local_2"})
def mainline(x=280,px=480,extra=()):
    return [port("pw",-px,0),port("pe",px,0),node("mw",-x,0),node("me",x,0),road("pw","mw","main"),road("me","pe","main")]
t("r_grade","Grade-separated roundabout",RB,"The motorway passes under; the roundabout above feeds four ramps.",[*mainline(),road("mw","me","main"),ring("r",62,z=7,angles=[25,90,155,205,270,335]),port("pn",0,240),port("ps",0,-240),road("pn","r:90","cross"),road("ps","r:270","cross"),road("mw","r:155","ramp",d0=14,d1=0),road("r:25","me","ramp",d0=0,d1=-14),road("me","r:335","ramp",d0=194,d1=180),road("r:205","mw","ramp",d0=180,d1=166)],{"main":"mway_4","cross":"art_4","ramp":"ramp_1","ring":"ring_2"})
# ---- signals
X=dict(angles=[0,90,180,270])
t("s_t","Signalised T-junction",S,"Three approaches in turn.",[c0,arms("c",100,angles=[0,180,270]),ctl("c","signals")],{"arm":"art_4"},adaptive=True)
t("s_x","Signalised crossroads",S,"Opposing roads go together; right turns wait for gaps.",[c0,arms("c",100,**X),ctl("c","signals")],{"arm":"art_4"},adaptive=True)
t("s_stagger","Signalised staggered crossroads",S,"Two linked T-junctions run as one.",[node("a",-45,0),node("b",45,0),port("w",-160,0),port("e",160,0),port("n",-45,110),port("s",45,-110),road("w","a","main"),road("a","b","main"),road("b","e","main"),road("n","a","side"),road("s","b","side"),ctl("a","signals"),ctl("b","signals")],{"main":"art_4","side":"coll_2"})
t("s_protected","Signals with right-turn phase",S,"Right turns have their own lane and their own green.",[c0,arms("c",150,pocket=70,**X),ctl("c","signals_protected")],{"arm":"art_4"},adaptive=True)
t("s_walk","Signals with all-pedestrian phase",S,"Everyone stops while people cross in every direction.",[c0,arms("c",100,**X),ctl("c","signals_walk"),flag("c","crossing")],{"arm":"art_4_plain"},adaptive=True)
t("s_bus","Signals with bus priority",S,"Buses keep their own lanes and hold the green.",[c0,arms("c",110,**X),ctl("c","signals_bus")],{"arm":"art_4_bus"},adaptive=True)
t("s_split","Split-phase signals",S,"One approach at a time; suits uneven roads.",[c0,arms("c",100,**X),ctl("c","signals_split")],{"arm":"art_4"},adaptive=True)
t("s_displaced","Displaced right-turn junction",S,"Right-turners cross early, so all main movements share one green.",[c0,rep(2,node("u",-120,0),port("p",-230,0),road("p","u","main"),road("u","c","main",id="in"),node("q",0,-62),port("s",0,-170),road("c","q","side"),road("q","s","side"),road("u","q","slip",[[-80,-24],[-26,-34]],d0=325,d1=290),ctl("u","signals")),ban("c","Right",["in.0","in.1"]),ctl("c","signals")],{"main":"art_4","side":"coll_2","slip":"slip"})
t("s_jughandle","Jughandle junction",S,"Right-turners leave on the left and cross with the side road.",[c0,rep(2,node("u",-120,0),port("p",-230,0),road("p","u","main"),road("u","c","main",id="in"),node("q",0,75),port("n",0,170),road("n","q","side"),road("q","c","side"),road("u","q","slip",[[-55,42]],d0=30,d1=0)),ban("c","Right",["in.0","in.1"]),ctl("c","signals")],{"main":"art_4","side":"coll_2","slip":"slip"})
t("s_uturn","Median U-turn junction",S,"No right turns at the centre: drivers go past, turn back, then turn left.",[c0,rep(2,node("u",-150,0),port("p",-260,0),road("p","u","main"),road("u","c","main",id="in"),port("n",0,140),road("n","c","side",id="sd"),flag("u","uturn")),ban("c","Right",["in.0","in.1","sd.0","sd.1"]),ctl("c","signals")],{"main":"art_4","side":"coll_2"})
# ---- interchanges: motorway along x, eastbound on the north side
Z=7
def cross(y,extra=(),py=300,z=Z,ctlk=None):
    o=[port("pn",0,py),port("ps",0,-py),node("jn",0,y,z),node("js",0,-y,z),road("pn","jn","cross"),road("js","ps","cross"),road("jn","js","cross")]
    if ctlk: o+=[ctl("jn",ctlk),ctl("js",ctlk)]
    return o
DR={"main":"mway_4","cross":"art_4","ramp":"ramp_1"}
def dia(y,x=280): return [road("mw","jn","ramp",[[-95,y*.82]] if y>50 else None,d0=16,d1=0),road("jn","me","ramp",[[95,y*.82]] if y>50 else None,d0=0,d1=-16),road("me","js","ramp",[[95,-y*.82]] if y>50 else None,d0=196,d1=180),road("js","mw","ramp",[[-95,-y*.82]] if y>50 else None,d0=180,d1=164)]
t("i_diamond","Diamond interchange",I,"Four straight ramps and two signals. Simple and cheap.",[*mainline(),road("mw","me","main"),*cross(80,ctlk="signals"),*dia(80)],DR)
t("i_compressed","Compressed diamond",I,"Ramps hug the motorway where land is short.",[*mainline(),road("mw","me","main"),*cross(42,ctlk="signals"),*dia(42)],DR)
t("i_single","Single-point interchange",I,"All ramps meet at one large signal above the motorway.",[*mainline(),road("mw","me","main"),node("c",0,0,Z),port("pn",0,260),port("ps",0,-260),road("pn","c","cross"),road("c","ps","cross"),road("mw","c","ramp",[[-85,40]],d0=16,d1=-28),road("c","me","ramp",[[85,40]],d0=28,d1=-16),road("me","c","ramp",[[85,-40]],d0=196,d1=152),road("c","mw","ramp",[[-85,-40]],d0=208,d1=164),ctl("c","signals")],DR)

ddi=[*mainline(300,500),road("mw","me","main")]
for s,w,e,k in ((1,"mw","me","n"),(-1,"me","mw","s")):
    o="s" if k=="n" else "n"
    a=0 if s>0 else 180
    ddi+=[port("p"+k,0,340*s),node("o"+k,0,190*s),node("x"+k,0,112*s,Z),road("p"+k,"o"+k,"cross"),road("o"+k,"x"+k,"cross"),
      node("f"+k,-15*s,40*s,Z),node("g"+k,15*s,40*s,Z),node("d"+k,-150*s,62*s,2),node("m"+k,150*s,62*s,2),
      road("x"+k,"f"+k,"half",d0=a+245,d1=a+270),road("g"+k,"x"+k,"half",d0=a+90,d1=a+115),
      road(w,"d"+k,"ramp",d0=a+16,d1=a+14),road("d"+k,"f"+k,"ramp",d0=a-8,d1=a-40),road("d"+k,"o"+k,"ramp",[[-60*s,120*s]],d0=a+30,d1=a+65),
      road("g"+k,"m"+k,"ramp",d0=a+40,d1=a+8),road("o"+k,"m"+k,"ramp",[[60*s,120*s]],d0=a-65,d1=a-30),road("m"+k,e,"ramp",d0=a-14,d1=a-16),ctl("x"+k,"signals")]
ddi+=[road("fn","gs","half"),road("fs","gn","half")]
t("i_ddi","Diverging diamond",I,"Traffic swaps sides over the bridge, so right turns onto ramps never cross oncoming cars.",ddi,{"main":"mway_4","cross":"art_4","ramp":"ramp_1","half":"coll_1way_2"})
LOOP=[[150,18],[178,78],[140,140],[70,150]]
def rot(p,k):
    for _ in range(k): p=[-p[1],p[0]]
    return p+[]
def loop(f,to,k,ty="ramp",d1=None,sc=1): return road(f,to,ty,[[round(v*sc,1) for v in rot(q,k)] for q in LOOP],d0=(k*90+8)%360,d1=(k*90+(262 if d1 is None else d1))%360)
cdl=lambda f,to,k: road(f,to,"ramp",[rot(q,k) for q in [[146,44],[176,92],[140,143],[70,150]]],d0=(k*90+8)%360,d1=(k*90+262)%360)
def tight(f,to,k,wide=False):
    # Passes outside the loop in the same quadrant.
    pts=[[-270,62],[-188,188],[-62,270]] if not wide else [[-330,58],[-215,196],[-62,270]] if wide==1 else [[-270,62],[-196,215],[-58,330]]
    return road(f,to,"ramp",[rot(q,k) for q in pts],d0=(k*90+(26 if wide!=1 else 20))%360,d1=(k*90+(64 if wide!=2 else 70))%360)
big=[port("pw",-560,0),port("pe",560,0),port("pn",0,560,Z),port("ps",0,-560,Z),node("w2",-330,0),node("e2",330,0),node("n2",0,330,Z),node("s2",0,-330,Z),node("w1",-95,0),node("e1",95,0),node("n1",0,95,Z),node("s1",0,-95,Z)]
main=lambda *n:[road(a,b,"main") for a,b in zip(n,n[1:])]
crs=lambda *n:[road(a,b,"cross") for a,b in zip(n,n[1:])]
FF={"main":"mway_4","cross":"mway_4","ramp":"ramp_1"}
Y=230
pcl=[*mainline(330,530),node("w1",-95,0),node("e1",95,0),*main("mw","w1","e1","me"),port("pn",0,380),port("ps",0,-380),node("n2",0,Y,5),node("s2",0,-Y,5),node("jn",0,95,Z),node("js",0,-95,Z),*crs("pn","n2","jn","js","s2","ps"),ctl("n2","signals"),ctl("s2","signals"),
 road("mw","n2","ramp",[[-175,190]],d0=22,d1=0),road("n2","me","ramp",[[175,190]],d0=0,d1=-22),road("me","s2","ramp",[[175,-190]],d0=202,d1=180),road("s2","mw","ramp",[[-175,-190]],d0=180,d1=158)]
t("i_parclo_a","Partial cloverleaf, joining loops",I,"Loops serve traffic joining the motorway; ramps leave directly.",[*pcl,loop("jn","w1",1),loop("js","e1",3)],DR,size=(1,.9,1.4))
t("i_parclo_b","Partial cloverleaf, leaving loops",I,"Loops serve traffic leaving the motorway.",[*pcl,loop("e1","jn",0,d1=235),loop("w1","js",2,d1=235),ctl("jn","signals"),ctl("js","signals")],DR,size=(1,.9,1.4))
t("i_clover","Full cloverleaf",I,"Four loops and no signals. Watch the weaving between loops.",[*big,*main("pw","w2","w1","e1","e2","pe"),*crs("pn","n2","n1","s1","s2","ps"),loop("e1","n1",0),loop("n1","w1",1),loop("w1","s1",2),loop("s1","e1",3),tight("w2","n2",0),tight("s2","w2",1),tight("e2","s2",2),tight("n2","e2",3)],FF,size=(1,.9,1.4))
cd=[]
for s,a,b,A,B,N in ((1,"w2","e2","cw","ce","n"),(-1,"e2","w2","cw_","ce_","s")):
    ang=0 if s>0 else 180
    cd+=[node(A,-95*s,27*s),node(B,95*s,27*s),road(a,A,"cd",[[-200*s,25*s]],d0=ang+14,d1=ang),road(A,B,"cd"),road(B,b,"cd",[[200*s,25*s]],d0=ang,d1=ang-14)]
big2=[x for x in big if x["id"] not in("w1","e1")]
t("i_clover_cd","Cloverleaf with collector roads",I,"Side roads take the weaving off the motorway.",[*big2,*main("pw","w2","e2","pe"),*crs("pn","n2","n1","s1","s2","ps"),*cd,cdl("ce","n1",0),loop("n1","cw",1),cdl("ce_","s1",2),loop("s1","cw_",3),node("w3",-440,0),node("e3",440,0),tight("w3","n2",0,1),tight("s2","w3",1,2),tight("e3","s2",2,1),tight("n2","e3",3,2)],{**FF,"cd":"ramp_2"},size=(1,.9,1.4))
T[-1]["ops"]=[o for o in T[-1]["ops"] if not(o.get("op")=="road" and o.get("type")=="main")]+main("pw","w3","w2","e2","e3","pe")
t("i_trumpet","Trumpet",I,"A motorway T-junction with one loop.",[*mainline(330,530),node("ln",-75,0),*main("mw","ln","me"),port("ps",0,-330),node("js",0,-110,4),node("t",0,75,Z),road("ps","js","cross"),road("js","t","cross"),road("t","ln","ramp",[[-28,140],[-95,158],[-150,105],[-138,35]],d0=100,d1=-8),road("mw","t","ramp",[[-225,95],[-130,225],[-20,232],[22,150]],d0=16,d1=258),road("me","js","ramp",[[120,-45]],d0=196,d1=225),road("js","mw","ramp",[[-120,-45]],d0=135,d1=164)],{"main":"mway_4","cross":"coll_2_med","ramp":"ramp_1"},size=(1,.9,1.4))
t("i_direct_t","Directional T",I,"Three motorways meet with direct ramps.",[*mainline(330,530),*main("mw","me"),port("ps",0,-560),node("s2",0,-330),road("s2","ps","cross"),road("me","s2","ramp",[[170,-38],[95,-95],[38,-170]],d0=194,d1=256),road("s2","mw","ramp",[[-38,-170],[-95,-95],[-170,-38]],d0=104,d1=166),road("mw","s2","ramp",[[-170,30,6],[-26,-26,8],[16,-190,3]],d0=14,d1=258),road("s2","me","ramp",[[-16,-190,10],[26,-26,15],[170,30,7]],d0=102,d1=-14)],FF,size=(1,.9,1.4),)
q4=[port("pw",-560,0),port("pe",560,0),port("pn",0,560,Z),port("ps",0,-560,Z),node("w2",-360,0),node("e2",360,0),node("n2",0,360,Z),node("s2",0,-360,Z),*main("pw","w2","e2","pe"),*crs("pn","n2","s2","ps")]
def flyover(f,to,k,z): return road(f,to,"ramp",[rot(q,k)+[h] for q,h in [([-190,34],z*.8),([-26,-26],z),([34,-190],z*.8)]],d0=(k*90+13)%360,d1=(k*90+257)%360)
t("i_stack","Four-level stack",I,"Every turn is direct. The most capacity, and the most concrete.",[*q4,tight("w2","n2",0),tight("s2","w2",1),tight("e2","s2",2),tight("n2","e2",3),flyover("w2","s2",0,14),flyover("e2","n2",2,14),flyover("n2","w2",3,21),flyover("s2","e2",1,21)],FF,size=(1,.9,1.4))
def spiral(f,to,k): return road(f,to,"ramp",[rot(q,k)+[h] for q,h in [([-215,70],9),([-110,150],16),([0,170],17),([95,95],15),([112,0],13),([70,-110],9),([34,-220],8)]],d0=(k*90+14)%360,d1=(k*90+257)%360)
t("i_turbine","Turbine",I,"Ramps spiral around the centre: high capacity with lower bridges.",[*q4,*[dict(tight(a,b,k),via=[rot(q,k) for q in [[-190,190]]],d0=(k*90+28)%360,d1=(k*90+62)%360) for a,b,k in (("w2","n2",0),("s2","w2",1),("e2","s2",2),("n2","e2",3))],spiral("w2","s2",0),spiral("n2","w2",3),spiral("e2","n2",2),spiral("s2","e2",1)],FF,size=(1,.9,1.4))
t("i_dumbbell","Roundabout interchange",I,"A diamond with a roundabout at each end instead of signals.",[*mainline(300,500),road("mw","me","main"),ring("a",22,at=[0,88],z=Z,angles=[0,90,180,270]),ring("b",22,at=[0,-88],z=Z,angles=[0,90,180,270]),port("pn",0,300),port("ps",0,-300),road("pn","a:90","cross"),road("a:270","b:90","cross"),road("b:270","ps","cross"),road("mw","a:180","ramp",[[-110,76]],d0=16,d1=0),road("a:0","me","ramp",[[110,76]],d0=0,d1=-16),road("me","b:0","ramp",[[110,-76]],d0=196,d1=180),road("b:180","mw","ramp",[[-110,-76]],d0=180,d1=164)],{"main":"mway_4","cross":"coll_2","ramp":"ramp_1","ring":"ring_1"})
t("i_half","Half diamond",I,"Ramps to and from one direction only.",[*mainline(),road("mw","me","main"),*cross(80),road("mw","jn","ramp",[[-95,66]],d0=16,d1=0),road("js","mw","ramp",[[-95,-66]],d0=180,d1=164)],DR,partial=True)
# ---- crossings
t("g_over","Flyover or underpass",G,"One road passes over the other with no connection.",[port("pw",-200,0),port("pe",200,0),port("pn",0,200),port("ps",0,-200),node("n",0,35,Z),node("s",0,-35,Z),road("pw","pe","main"),road("pn","n","cross"),road("n","s","cross"),road("s","ps","cross")],{"main":"art_4","cross":"coll_2"},partial=True)
t("g_foot","Footbridge crossing",G,"People cross above the traffic, which never has to stop.",[port("pw",-90,0),port("pe",90,0),node("c",0,0),road("pw","c","main"),road("c","pe","main"),flag("c","footbridge")],{"main":"art_4"})
t("g_bus","Bus-only crossing",G,"Buses pass over the junction and miss the queues.",[port("pw",-220,0),port("pe",220,0),c0,port("pn",0,110),port("ps",0,-110),node("w",-140,0),node("e",140,0),road("pw","w","main"),road("w","c","main"),road("c","e","main"),road("e","pe","main"),road("pn","c","side"),road("c","ps","side"),node("bw",-60,34,Z),node("be",60,34,Z),road("w","bw","bus",d0=38,d1=0),road("bw","be","bus"),road("be","e","bus",d0=0,d1=-38),ctl("c","signals")],{"main":"art_4_bus","side":"coll_2","bus":"busway"})
open("crates/world/data/templates.json","w").write("[\n"+",\n".join(json.dumps(x) for x in T)+"\n]\n")
from collections import Counter;print(len(T),Counter(x["family"] for x in T))
