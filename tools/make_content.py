import json
out='crates/city/data/'
def dump(n,v): open(out+n,'w').write(json.dumps(v,indent=1,ensure_ascii=False)+'\n'); print(n,len(v))
C=[]
def c(id,title,frm,mand,month,time,goals,adv,rew,pts,at,text,hint):
    C.append(dict(id=id,title=title,**{'from':frm},text=text,hint=hint,mandatory=mand,month=month,time=time,goals=goals,advance=adv,reward=rew,points=pts,at=at))
T=lambda a,b,cut,lorry=False:dict(kind='travel',**{'from':a},to=b,cut=cut,lorry=lorry)
J=lambda cut:dict(kind='junction',cut=cut)
A=lambda area,r:dict(kind='access',area=area,ratio=r)
F=lambda area,r:dict(kind='freight',area=area,ratio=r)
M=1e6
c('first_look','A junction that never clears','Mutinta Phiri, city engineer',True,0,10,[J(.25)],3*M,3*M,4,'Civic Centre',
 "Welcome to the job. We have marked a junction near the Civic Centre where drivers wait far longer than they should. Cut the average time lost there by a quarter. You may change its control, add turn lanes or put in a different junction altogether.",
 "Click the junction to see why it is failing. Signals suit two busy roads that cross; a roundabout suits roads of similar importance.")
c('hospital_run','Minutes matter','Dr Chanda Mwansa, Central Hospital',True,5,12,[T('Central Fire Station','Central Hospital',.15),A('Central Hospital',1.9)],5*M,5*M,5,'Central Hospital',
 "Ambulances lose precious minutes between the fire station and the hospital. Shorten the journey by 15 percent, and keep trips to the hospital moving.",
 "Look at the route on the map first. One slow junction often costs more than a kilometre of road.")
c('bus_line','A line for everyone','Friday Banda, Westbank Residents',True,10,12,[dict(kind='line_serves',sites=['Westbank Market','Central Bus Station','Central Hospital']),dict(kind='riders',month=60)],4*M,4*M,5,'Westbank Market',
 "Half of Westbank has no car. Run a bus line that stops near Westbank Market, the Central Bus Station and the Central Hospital, and carry 60 simulated riders in a month.",
 "Stops need to be within 300 metres of each place. More buses mean shorter waits.")
c('smelter_route','Ore on the move','Nsanka Smelter',True,17,14,[T('Nsanka Smelter','gateway:south',.15,True),F('Kabwata Works',2.2)],12*M,8*M,6,'Nsanka Smelter',
 "Lorries from the smelter to the southern border road crawl through city junctions. Cut their journey by 15 percent and keep deliveries around Kabwata Works moving.",
 "A lorry needs wide turns and few stops. Consider a direct link to the motorway.")
c('school_gate','The school gate','Westbank School parents',False,20,10,[dict(kind='foot_crossings',area='Westbank School',count=2),dict(kind='no_crash',area='Westbank School',months=4)],1.5*M,2.5*M,4,'Westbank School',
 "Children cross busy streets to reach Westbank School. Provide two crossings close to the gate, and keep the area free of crashes for four months.",
 "Turn on the crossing option in the junction panel, or add a signal stage for people on foot.")
c('river_crossing','A new river crossing','Ministry of Works',True,26,20,[dict(kind='crossings',count=1),T('Westbank School','Civic Centre',.15)],40*M,12*M,8,'Westbank Market',
 "Everything between Westbank and the centre squeezes over too few bridges. Build at least one more bridge or tunnel, and shorten the trip from Westbank to the Civic Centre by 15 percent.",
 "Raise the road before the bank to clear the water. Give the new crossing somewhere to go at both ends.")
c('match_ready','Ready for match day','Mopane Stadium',True,36,10,[A('Mopane Stadium',1.9),J(.2)],6*M,6*M,5,'Mopane Stadium',
 "The stadium wants to host the cup. Keep journeys near it below 1.9 times their empty-road time and cut delay at the marked junction by a fifth.",
 "Spread the load: several modest ways out work better than one wide one.")
c('ring_south','Southern relief','City council',True,45,18,[dict(kind='new_road',**{'class':'Arterial'},km=1.5),A('Southgate',1.8)],35*M,10*M,7,'Southgate School',
 "Southgate Road carries traffic that has no business in Southgate. Build at least 1.5 km of new arterial road and bring journeys in Southgate below 1.8 times their empty-road time.",
 "Through traffic will move only if the new road is quicker from end to end.")
c('market_lorries','Give the market back','Old Market Traders',False,48,12,[dict(kind='lorries_out',area='Old Market',max=4),F('Central',2.4)],4*M,5*M,4,'Old Market',
 "Lorries use the streets by the Old Market as a short cut. Keep no more than four of them near the market at any time without starving the centre of deliveries.",
 "Ban lorries from a few key streets and check that they still have a good way round.")
c('toll_start','Pay as you go','Ministry of Finance',True,54,14,[dict(kind='toll_income',month=150000)],8*M,6*M,5,'gateway:south',
 "The ministry would like the network to earn part of its keep. Set up toll gates that bring in ZMW 150,000.00 in a month.",
 "Drivers compare the toll with the time it saves them. Free-flow gates cost more to run but do not hold up traffic.")
c('uni_access','Lectures start at eight','Lakeside University',False,62,12,[T('Central Bus Station','Lakeside University',.2),A('Lakeside University',1.8)],12*M,7*M,5,'Lakeside University',
 "Students from the city centre arrive late every morning. Cut the drive from the bus station to the university by a fifth and keep the area around it moving.",
 "This builds on whatever crossing you made earlier.")
c('mill_hill','Mill Hill wakes up','Mill Hill Mills',True,70,16,[T('Mill Hill Mills','gateway:south',.2,True),F('Mill Hill',2.0)],25*M,9*M,6,'Mill Hill Mills',
 "The mills are expanding and need a better road south. Cut the lorry journey to the southern gateway by a fifth.",
 "A western bypass would serve this and take lorries out of Westbank.")
c('quiet_chibolya','Peace in Chibolya','Grace Zulu, Chibolya elder',False,75,16,[dict(kind='content',area='Chibolya',min=.62)],5*M,6*M,5,'Chibolya School',
 "Chibolya's homes stand close to busy roads. Raise residents' satisfaction to 62 percent through better routes, lower speeds, crossings or a tunnel.",
 "The satisfaction overlay shows which roads do the harm.")
c('north_gate','The northern gateway','Chamber of Commerce',True,82,18,[T('gateway:north','Copperline Freight Depot',.2,True),A('Riverside North',1.9)],30*M,10*M,7,'gateway:north',
 "Trade from the north reaches the freight depot through Riverside. Shorten the lorry journey by a fifth and keep Riverside North moving.",
 "An eastern route avoids the centre altogether.")
c('two_lines','A network, not a line','Transport users group',False,90,14,[dict(kind='riders',month=220)],8*M,7*M,5,'Central Bus Station',
 "One line is a start. Carry 220 simulated riders in a month across your bus network.",
 "Lines that meet at a common stop near busy places work best. Bus lanes keep them on time.")
c('safe_centre','No more sirens','Superintendent Tembo, traffic police',True,96,14,[dict(kind='no_crash',area='Civic Centre',months=5)],7*M,7*M,6,'Civic Centre',
 "There have been too many crashes in the centre. Go five months without one within 400 metres of the Civic Centre.",
 "Speed and uncontrolled crossings cause most crashes. The junction panel lists each junction's record.")
c('escarpment','Over the escarpment','Fish Eagle Lodge',True,105,18,[T('Civic Centre','Fish Eagle Lodge',.2),A('Upper Terrace',1.6)],28*M,9*M,6,'Fish Eagle Lodge',
 "Visitors give up on the climb to Upper Terrace. Cut the drive from the Civic Centre by a fifth.",
 "Climbing lanes and passing lanes let cars get by slow lorries.")
c('lakeside_calm','Hands off the lake road','Lakeside Residents',False,112,14,[dict(kind='content',area='Lakeside',min=.65),A('Lakeside',1.8)],5*M,6*M,4,'Lakeside',
 "Lakeside wants its shore road quiet, but still wants to get to work. Raise satisfaction to 65 percent without letting journeys suffer.",
 "Give through traffic a better road and lower the limit on the old one.")
c('works_gate','Shift change','Kabwata Works Association',True,120,14,[A('Kabwata Works',1.7),J(.3)],14*M,8*M,6,'Copperline Freight Depot',
 "Three shifts, one road. Bring journeys around Kabwata Works below 1.7 times their empty-road time and cut delay at the marked junction by 30 percent.",
 "Workers and lorries need not share every road.")
c('flyover','Level best','City council',True,130,18,[dict(kind='crossings',count=2),J(.4)],45*M,12*M,8,'Civic Centre',
 "At-grade junctions have done all they can on our busiest corner. Cut delay at the marked junction by 40 percent and build at least two bridges or underpasses.",
 "The interchange and grade-separated templates adapt to their surroundings. Watch what your ramps do to the next junction along.")
c('green_centre','Room to breathe','Mayor\'s office',False,140,14,[dict(kind='content',area='Central',min=.6),dict(kind='lorries_out',area='Civic Centre',max=3)],8*M,7*M,5,'Civic Centre',
 "The mayor wants a centre fit to walk in: satisfaction at 60 percent and no more than three lorries near the Civic Centre at once.",
 "Move through traffic out first. Then lower speeds and add crossings.")
c('second_ring','Closing the ring','Ministry of Works',True,152,24,[dict(kind='new_road',**{'class':'Motorway'},km=2.5),T('gateway:west','gateway:east',.25)],80*M,15*M,9,'gateway:west',
 "Traffic from west to east still crosses the city. Build at least 2.5 km of new motorway and cut the journey across the region by a quarter.",
 "Every exit you add makes the ring more useful to locals and slower for everyone else.")
c('toll_million','The road that pays','Ministry of Finance',False,170,16,[dict(kind='toll_income',month=600000),dict(kind='city',ratio=2.0)],10*M,10*M,5,'gateway:south',
 "Raise ZMW 600,000.00 from tolls in a month while the city as a whole keeps moving.",
 "Put gates where people save the most time, and leave a free road for those who cannot pay.")
c('legacy','The long way round','Mutinta Phiri, city engineer',True,195,30,[dict(kind='city',ratio=1.7),dict(kind='content',area='Central',min=.6),dict(kind='riders',month=300)],50*M,20*M,10,'Civic Centre',
 "I retire next year, and I would like to hand over a city that works: journeys citywide below 1.7 times their empty-road time, satisfied homes in the centre and a bus network people use.",
 "There is no single fix left. Look for the ten worst junctions and take them one by one.")
assert len(C)==24 and sum(x['mandatory'] for x in C)==16, (len(C),sum(x['mandatory'] for x in C))
dump('challenges.json',C)

P=[]
def p(id,title,text,hint,cut,months,budget,pts,**pick): P.append(dict(id=id,title=title,text=text,hint=hint,pick=pick,cut=cut,months=months,budget=budget*M,points=pts))
L,Co,Ar,Ru,Mo,Ra,Ri='Local','Collector','Arterial','Rural','Motorway','Ramp','Ring'
p('priority_overload','Nobody lets them in','Drivers on the side road at {place} wait and wait for a gap in the main traffic.','Signals or a roundabout would give the side road a turn.',.35,6,2.5,3,control='auto',**{'class':[Ar]},cause=['GiveWay'])
p('priority_small','A crossroads out of its depth','{place} was fine when the area was quiet. Now all four arms are busy.','A mini or single-lane roundabout fits in little space.',.3,6,1.5,2,control='auto',**{'class':[Co]},arms=[4,6])
p('all_stop','Stop, start, stop','Everyone stops at {place}, even when nobody is coming.','All-way stops carry less traffic than almost anything else.',.35,5,1.2,2,control='stop')
p('red_forever','Red for too long','The signals at {place} no longer match the traffic.','Try the suggest-timings tool, then look at the turn lanes.',.25,4,1,2,control='signals',cause=['Signal'])
p('right_turn','Stuck behind the right-turner','One vehicle waiting to turn right at {place} holds up everyone behind it.','A turn pocket or a right-turn stage frees the lane.',.3,6,2,3,**{'class':[Ar,Co]},cause=['Queue'],arms=[4,5])
p('five_ways','Five ways to get lost','Five roads meet at {place} and nobody is sure whose turn it is.','A roundabout copes well with odd numbers of roads.',.3,8,4,3,arms=[5,8])
p('blocked_box','The blocked box','Queues from the next junction trap vehicles in the middle of {place}.','Mark it keep clear, or give the road beyond more room.',.25,5,1.2,3,cause=['Queue'],**{'class':[Ar]})
p('merge_squeeze','Two into one','Traffic joining at {place} has no room to merge.','Lengthen the taper, set a zipper merge, or meter the ramp.',.3,6,5,3,**{'class':[Mo]},cause=['Merge'])
p('ramp_queue','The ramp that reaches the motorway','The queue at the foot of the ramp at {place} is creeping back towards fast traffic.','Give the ramp more green or a slip lane.',.3,6,6,3,**{'class':[Ra,Ar]},near=None,cause=['Signal','GiveWay'])
p('school_run','The school run','Every morning {place} fills with cars dropping children at school.','A crossing stage and a one-way loop can both help.',.25,6,1.8,3,near='School')
p('market_day','Market street','Shoppers, minibuses and delivery vans all want {place} at once.','Spread the load over parallel streets.',.25,6,2,3,near='Market')
p('hospital_corner','A corner near the hospital','Delay at {place} is holding up patients.','Even small savings count here.',.3,5,3,4,near='Hospital')
p('stadium_corner','Match-day corner','{place} copes on a quiet day and fails when the stadium opens.','Think about the way out as well as the way in.',.25,8,3,3,near='Stadium')
p('depot_turn','Too tight for lorries','Lorries leaving the depot take an age to clear {place}.','More lanes, or a junction with wider turns.',.3,6,3.5,3,near='Depot')
p('crash_site','An accident waiting to happen again','{place} has seen several crashes this year.','Signals and roundabouts both make conflicts safer.',.2,6,2.5,4,crashes=2)
p('bus_stuck','The bus is late','Buses lose more time at {place} than anywhere else on their line.','Bus priority at the signals, or a bus lane on the approach.',.3,6,2.5,3,bus=True)
p('people_crossing','Feet before wheels','So many people cross at {place} that traffic hardly moves.','A footbridge or an all-walk stage separates the two.',.3,6,2.5,3,cause=['Pedestrians'])
p('toll_queue','Paying to queue','The booths at {place} cannot keep up.','Free-flow lanes do not stop anyone.',.4,4,1.5,3,cause=['Toll'])
p('ring_starved','No way into the roundabout','One stream dominates the roundabout at {place} and nobody else gets in.','Signals on the entries, or a bypass lane for the biggest turn.',.3,6,4,3,**{'class':[Ri]})
p('country_corner','A country corner','Fast traffic and turning lorries do not mix at {place}.','A roundabout slows everyone a little and delays nobody much.',.3,7,3,2,**{'class':[Ru]})
assert len(P)==20
for x in P: x['pick']={k:v for k,v in x['pick'].items() if v is not None}
dump('problems.json',P)

E=[]
def e(id,title,at,text,after,**k): E.append(dict(id=id,title=title,at=at,text=text,after=after,**k))
e('match','League match','Mopane Stadium','A league match kicks off at 15:00. Expect full roads before and after.','The crowd has gone home.',notice=2,hour=15,hours=2.5,people=260,large=True)
e('cup_final','Cup final','Mopane Stadium','The cup final is here. Streets around the stadium close to general traffic.','The cup has been lifted and the streets are open again.',notice=4,hour=16,hours=3,people=480,closed=220,large=True,random=False)
e('derby','Local derby','Mopane Stadium','Mopane United meet Westbank Rovers. Tempers and traffic will both run hot.','A draw. Honour is satisfied and so, slowly, is the traffic.',notice=2,hour=17,hours=2.5,people=340,closed=120,large=True)
e('concert','Concert at the stadium','Mopane Stadium','The Copper Strings play the stadium tonight.','The last encore has faded.',notice=3,hour=19,hours=3,people=300,large=True)
e('music_festival','Lakeside festival','Lakeside','Three days of music by the lake bring visitors from far away.','The stages are coming down.',notice=5,days=2,hour=12,hours=9,people=280,crowd='both',large=True)
e('market_day','Grand market day','Old Market','Traders from the whole region set up around the Old Market.','The last stalls are packed away.',notice=1,hour=8,hours=6,people=180)
e('west_market','Westbank harvest market','Westbank Market','Farmers bring the harvest to Westbank Market.','Sold out by dusk.',notice=1,hour=7,hours=7,people=160,freight=1.2)
e('trade_fair','Mining trade fair','Civic Centre','Buyers and exhibitors fill the Civic Centre.','The deals are done.',notice=4,days=2,hour=9,hours=7,people=220,crowd='both',large=True)
e('tour_surge','Holiday visitors','Fish Eagle Lodge','A travel feature has sent visitors to the escarpment.','The lodge has rooms again.',notice=2,days=3,hour=10,hours=8,people=160,crowd='gateways')
e('coaches','Coach arrivals','Central Bus Station','Forty coaches arrive for a church convention.','The coaches have left.',notice=1,hour=11,hours=4,people=150,crowd='gateways')
e('road_race','City road race','Civic Centre','Runners take over the streets around the Civic Centre for the morning.','The streets are open again.',notice=3,hour=6,hours=6,people=120,closed=300,large=True)
e('exodus','Holiday exodus','gateway:north','Everyone with family in the north leaves on the same day.','The city feels strangely quiet.',notice=2,hour=12,hours=8,people=220,demand=1.1,large=True)
e('term_start','Term begins','Lakeside University','New students arrive with their belongings.','Lectures have begun.',notice=3,hour=9,hours=6,people=170,crowd='both')
e('election','Election day','Civic Centre','Polling stations open at 06:00 across the city.','The count is under way.',notice=5,hour=6,hours=12,people=200,random=False)
e('vip','State visit','Civic Centre','A visiting president is driven from the southern road to the Civic Centre. Nearby streets shut without much warning.','The motorcade has left.',notice=0,hour=10,hours=4,closed=260,large=True)
e('strike','Bus strike','Central Bus Station','Bus drivers stop work over pay. Passengers will find other ways to travel.','Drivers are back at work.',notice=1,days=2,hour=0,hours=24,no_buses=True,demand=1.08,large=True)
e('works_water','Burst water main','busiest','A water main has burst. The road is dug up while it is mended.','The road is open again.',notice=0,days=1,hour=8,hours=14,shut=True)
e('works_cable','Cable works','busiest','A planned cable replacement closes one road for two days.','The cable is in and the road is open.',notice=2,days=2,hour=7,hours=11,shut=True)
e('flood','Flooded road','low road','The river is over the road after days of rain.','The water has gone down.',notice=0,days=2,hour=0,hours=24,shut=True,rain=True)
e('storm','Heavy storm','Civic Centre','A storm sits over the city. Everyone drives slowly, and some do not drive at all.','The sky has cleared.',notice=0,hour=0,hours=24,rain=True,demand=.92)
e('fog','Thick fog','Upper Terrace','Fog fills the escarpment and the valley.','The fog has lifted.',notice=0,hour=0,hours=12,fog=True)
e('bridge_check','Bridge inspection','bridge','Engineers close a bridge to look at its bearings.','The bridge is sound and open.',notice=2,hour=8,hours=12,shut=True,large=True)
e('tunnel_fire','Fire on the bridge','bridge','A lorry has burned out on a bridge. It is shut until it has been checked.','The bridge has reopened.',notice=0,hour=9,hours=15,shut=True,large=True,random=False)
e('depot_surge','Depot surge','Copperline Freight Depot','A delayed convoy has arrived all at once. The depot works round the clock.','The backlog has cleared.',notice=1,days=2,hour=0,hours=24,freight=1.8)
e('border_delay','Border delay','gateway:south','Lorries held at the border have been released together.','Border traffic is back to normal.',notice=0,hour=5,hours=12,freight=1.5,people=60,crowd='gateways')
assert len(E)==25
dump('events.json',E)

R=[]
def r(id,title,agenda,at,radius,notice,effect,text): R.append(dict(id=id,title=title,agenda=agenda,at=at,radius=radius,notice=notice,effect=effect,text=text))
H=['Lorry']
r('lorry_curfew','Lorry curfew','green','Civic Centre',600,6,dict(kind='ban',classes=H,hours=[7,19]),'No lorries within 600 metres of the Civic Centre between 07:00 and 19:00.')
r('school_limits','School-zone limits','safety','schools',220,4,dict(kind='limit',kmh=30),'A 30 km/h limit on every street within 220 metres of a school.')
r('low_emission','Low-emission zone','green','Old Market',380,8,dict(kind='ban',classes=['Lorry','Van'],hours=[0,24]),'No lorries or vans near the Old Market at any hour.')
r('bus_lanes','Bus lanes on Cairo Way','green','Cairo Way',0,14,dict(kind='bus_lanes',share=.5),'At least half the length of Cairo Way must have bus lanes by the deadline.')
r('no_parking','Clearways','business','Eastern Collector',0,4,dict(kind='no_parking'),'Parking is removed along the Eastern Collector.')
r('congestion','Congestion charge','green','Civic Centre',550,10,dict(kind='charge',price=18),'Drivers pay ZMW 18.00 to enter the centre. The council keeps the money.')
r('weak_bridge','Weight limit','safety','bridge',0,5,dict(kind='ban',classes=H,hours=[0,24]),'A bridge may no longer carry lorries.')
r('one_way','One-way streets','safety','Old Market',350,10,dict(kind='one_way',streets=4),'At least four streets near the Old Market must become one-way.')
r('walk_street','A street for walking','green','Old Market',90,8,dict(kind='ban',classes=['Car','Van','Lorry','Motorbike','Bus','Minibus','Taxi'],hours=[9,18]),'Streets beside the Old Market close to vehicles from 09:00 to 18:00.')
r('deliveries','Night deliveries','business','Central',500,6,dict(kind='ban',classes=['Lorry','Van'],hours=[7,18]),'Shops in the centre receive deliveries only outside working hours.')
r('crossings','Safe crossings','safety','Riverside School',250,10,dict(kind='crossings',count=2),'Two crossings on foot are required within 250 metres of Riverside School.')
r('quiet_nights','Quiet nights','any','Riverside North',600,5,dict(kind='ban',classes=H,hours=[21,6]),'No lorries in Riverside North between 21:00 and 06:00.')
r('urban_limit','Slower streets','safety','Southgate',700,6,dict(kind='limit',kmh=30),'Local streets in Southgate are limited to 30 km/h.')
r('toll_cap','Toll ceiling','business','city',0,6,dict(kind='toll_cap',price=25),'No toll for a car may be above ZMW 25.00.')
r('black_spots','Zero black spots','safety','city',0,14,dict(kind='black_spots',crashes=4),'By the deadline, no junction may have four or more crashes in the last year.')
assert len(R)==15
dump('rules.json',R)

S=[]
def s(id,title,month,*b): S.append(dict(id=id,title=title,month=month,beats=list(b)))
def b(title,text,wait,good,bad,event=None,test=None,points=0):
    d=dict(title=title,text=text,wait=wait,good=good,bad=bad,points=points)
    if event: d['event']=event
    if test: d['test']=test
    return d
city=lambda r:dict(kind='city',ratio=r)
s('cup','Cup-final week',30,
 b('Mopane United reach the final','The final will be played at home. The council asks for the roads to be ready.',2,1,1),
 b('Ticket rush','Queues for tickets stretch round the stadium.',1,2,2,'match'),
 b('The final','Streets round the stadium are closed. The whole country is watching.',2,3,4,'cup_final',A('Mopane Stadium',2.4)),
 b('A final to remember','Visitors praised how easy it was to get in and out.',1,9,9,points=4),
 b('Stuck at the whistle','Thousands missed the kick-off, and they are writing to the papers.',1,9,9,points=-3))
s('smelter','The smelter dispute',58,
 b('Rumours at Nsanka','The smelter may move part of its work to Mill Hill if lorries cannot get through.',4,1,1),
 b('A trial convoy','The smelter sends extra loads to test the roads.',2,2,3,'depot_surge',F('Kabwata Works',2.4)),
 b('The smelter stays','Management is satisfied and will keep its jobs in Kabwata.',1,9,9,points=4),
 b('Half the work leaves','Freight has begun to shift west, and Mill Hill will grow.',1,9,9,points=-3))
s('floods','The long rains',84,
 b('Rain in the forecast','Forecasters expect the wettest season for years.',1,1,1),
 b('The river rises','A low road is under water.',2,2,3,'flood',city(2.6)),
 b('High and dry','The city kept moving through the worst of it.',1,9,9,points=3),
 b('Cut off','A second road floods, and whole districts lose half a day.',2,9,9,'storm',points=-3))
s('election','The election',102,
 b('Candidates on the road','Transport is the main issue. Candidates promise very different things.',3,1,1),
 b('Election day','Polling stations open across the city.',1,2,3,'election',city(2.1)),
 b('A vote of confidence','The new council thanks its engineers in its first speech.',1,9,9,points=4),
 b('A vote for change','The new council was elected on anger about traffic.',1,9,9,points=-4))
s('festival','The festival grows',126,
 b('A bigger lakeside festival','Organisers want to double the festival.',3,1,1),
 b('The first weekend','Visitors pour in along the shore road.',2,2,3,'music_festival',A('Lakeside',2.2)),
 b('Encore','The festival will return every year.',1,9,9,points=3),
 b('Gridlock by the lake','Performers walked the last two kilometres.',1,9,9,points=-3))
s('strike','Pay talks',146,
 b('Talks break down','Bus drivers and the operator cannot agree.',2,1,1),
 b('Strike','The buses stop.',2,2,3,'strike',city(2.3)),
 b('An orderly strike','Traffic coped, and the two sides return to talks.',1,9,9,points=3),
 b('A city at a standstill','Every extra car made it worse.',1,9,9,points=-2))
s('visit','The summit',166,
 b('A regional summit','Eleven delegations will meet at the Civic Centre.',3,1,1),
 b('The advance party','Security closes streets with little warning.',2,2,2,'vip'),
 b('The summit opens','Delegates, press and visitors arrive together.',2,3,4,'trade_fair',A('Civic Centre',2.2)),
 b('A smooth summit','The host city is praised abroad.',1,9,9,points=5),
 b('The late president','One delegation arrived two hours late.',1,9,9,points=-3))
s('bridge','The old bridge',188,
 b('Cracks in the bearings','Inspectors are worried about one of the older bridges.',3,1,1),
 b('Closed for inspection','The bridge shuts for a day.',2,2,3,'bridge_check',city(2.3)),
 b('Alternatives in place','Drivers barely noticed. The repairs can wait for a quiet month.',1,9,9,points=4),
 b('A lorry burns','A breakdown on the crowded bridge turned into a fire.',2,9,9,'tunnel_fire',points=-3))
assert len(S)==8
dump('storylines.json',S)
