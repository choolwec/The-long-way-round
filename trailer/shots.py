"""Every shot in the trailer, in order. The commands are those of crates/app/examples/film.rs.
Each shot runs about 1.5 s longer than its place in timeline.py, so that the edit can move."""
T, B = 'two-years', 'twenty-years-busy'
SHOTS = {
 # Opening: a queue. The pointer picks one car, and it is Mulenga Zulu. The edit pushes in on the panel. Keep the view and the times.
 '01-click': dict(city=B, ui=1, text=1.6, until=7.0, before=['sky:7.2,0', 'view:1085,592,1,60,24,48,40,0,0,0,-1.2,0,-0.7'], film=['hold:0.15', 'aim:@1085,592,0.9', 'tap', 'hold:9.5']),
 # The same queue at bumper height, going nowhere
 '02-bumper': dict(city=B, until=7.0, before=['sky:7.2,0'], film=['ease:0', 'fly:4;1085,591,1.2,300,5,15,40;1085,591,1.2,293,5,13,40']),
 # The pointer passes along the queue, and every car has a name
 '03-names': dict(city=B, ui=1, text=2.2, until=7.0, before=['sky:7.2,0', 'view:1095,592,1,75,30,40,40,0,0,0,0,0,0'], film=['aim:@1082,592,0.3', 'hold:0.55', 'aim:@1090,592,0.2', 'hold:0.45', 'aim:@1097,592,0.2', 'hold:0.45', 'aim:@1104,592,0.2', 'hold:0.45', 'aim:@1110,592,0.2', 'hold:1.6']),
 # Up from the roundabout until the whole city is there
 '04-rise': dict(city=B, until=7.0, before=['sky:6.5,0', 'hours:6.5,7.1'], film=['ease:1', 'fly:5.5;1000,592,2,90,9,70,45;700,300,0,105,22,500,45;250,-150,0,115,18,1350,45']),
 # Before dawn: one pale car on an empty road, headlights on. Mulenga's first letter is read over it.
 '05-early': dict(city=T, until=4.6, before=['sky:4.9,0', 'hours:4.9,5.2'], film=['ease:0', 'ride:@-83,2813;8;0,0,1.1,8,5,9,50;0,1,1.6,-6,7,12,48;0,6,3,-10,9,24,45']),
 # Wide: junctions laid out below like a plan. "The engineer? That's you."
 '06-engineer': dict(city=B, until=8, before=['sky:7.2,0'], film=['ease:0', 'fly:4;108,-411,0,-2,22,310,45;108,-411,0,30,60,460,45']),
 # A bridge is drawn over the river
 '07-bridge': dict(city=T, ui=1, text=1.05, until=17, before=['sky:17.3,0', 'key:1', 'press:Hide', 'view:-730,-60,0,-75,16,370,45,0,0,0,-1.5,0,-6', 'key:R', 'press:Arterial'], film=['aim:-879,-16,0.5', 'tap', 'aim:-582,1,1.2', 'tap', 'hold:0.1', 'key:Escape', 'key:Escape', 'aim:-745,-100,0.8', 'hold:2.6']),
 # Signals become a roundabout
 '08-roundabout': dict(city=B, ui=1, text=1.05, until=16.6, before=['cash:64250000', 'sky:16.8,0', 'key:1', 'press:Hide', 'view:403,592,0,-8,35,150,45,0,0,0,3,0,-3', 'key:J', 'press:Roundabouts', 'wait:3', 'aim:424,596,0.1', 'wait:2'], film=['aim:403,607,0.6', 'tap', 'pace:4', 'hold:0.1', 'key:Escape', 'aim:375,560,0.5', 'hold:2.8']),
 # A great interchange lands on open ground in one click
 '09-interchange': dict(city=T, ui=1, text=1.05, until=7, before=['cash:412600000', 'sky:6.9,0', 'key:1', 'press:Hide', 'view:2450,0,0,82,19,720,45,0,0,0,3,0,-14', 'key:J', 'press:Interchanges', 'wait:3', 'over:Diverging diamond', 'pan:900', 'wait:20', 'press:Turbine', 'wait:3', 'key:Period', 'key:Period', 'key:Period', 'aim:2485,35,0.1', 'wait:4'], film=['aim:2420,0,0.45', 'tap', 'hold:0.1', 'key:Escape', 'aim:2790,90,0.6', 'hold:2.5']),
 '10-roads': dict(city=T, ui=1, text=1.6, until=9, before=['sky:10,0', 'key:1', 'view:250,-1350,0,10,40,300,45,0,0,0,3,0,-3', 'key:R', 'press:Local', 'wait:3'], film=['to:Collector,0.35', 'tap', 'to:Arterial,0.4', 'tap', 'to:Motorway,0.4', 'tap', 'to:Rural,0.4', 'tap', 'to:Special,0.4', 'tap', 'hold:1.5']),
 '11-junctions': dict(city=T, ui=1, text=1.6, until=9, before=['sky:10,0', 'key:1', 'view:250,-1350,0,10,40,300,45,0,0,0,3,0,-3', 'key:J', 'press:Priority', 'wait:3'], film=['to:Roundabouts,0.4', 'tap', 'hold:0.15', 'to:Signals,0.4', 'tap', 'hold:0.15', 'to:Interchanges,0.4', 'tap', 'hold:2']),
 '12-lanes': dict(city=B, until=9, before=['sky:12,0', 'key:F4', 'wait:40'], film=['ease:0', 'fly:3;1000,592,0,0,60,160,45;1000,592,0,15,55,140,45']),
 '13-light': dict(city=T, until=9, before=['sky:8,0'], film=['ease:0', 'fly:3;1011,594,1,80,9,42,40;1011,594,1,72,9,38,40']),
 '14-turn': dict(city=B, until=9, before=['sky:8,0'], film=['ease:0', 'ride:@1000,630;4;0,0,1.5,30,18,16,50;0,0,1.5,10,14,14,50']),
 '15-lost': dict(city=B, until=9, before=['sky:12,0', 'key:F3', 'wait:40'], film=['ease:0', 'fly:5;250,-150,0,10,55,1900,45;250,-150,0,25,50,1500,45']),
 # The joke lands: total gridlock from above, horns
 '16-jam': dict(city=B, until=7.6, before=['sky:7.6,0'], film=['ease:0', 'fly:4;1060,592,0,90,62,75,45;1040,592,0,96,62,90,45']),
 # In the queue with Mulenga. The second letter.
 '17-inside': dict(city=B, until=7.0, before=['sky:7.2,0'], film=['ease:0', 'ride:@1085,592;8;0,0,1.3,150,6,9,45;0,0,1.3,130,5,8,45']),
 # The city pushes back
 '18-still': dict(city=B, until=7.5, before=['sky:7.6,3'], film=['pace:7', 'ease:0', 'fly:4;1000,592,0,70,24,190,45;1000,592,0,80,20,160,45']),
 '19-works': dict(city=B, until=9, before=['sky:16.8,1'], film=['ease:0', 'fly:3.5;1750,-900,0,40,16,330,45;1700,-860,0,55,13,270,45']),
 '20-river': dict(city=B, until=9, before=['sky:16.5,2'], film=['ease:0', 'fly:3.5;85,850,3,-60,7,240,45;85,850,3,-58,5,180,45']),
 '21-mayor': dict(city=B, ui=1, text=1.7, until=9, before=['sky:16,1', 'key:1', 'view:250,-50,20,150,10,200,45,0,0,0,-0.5,0,0', 'press:Office', 'wait:4', 'press:Rules of the council', 'wait:6'], film=['hold:4']),
 '22-cup': dict(city=B, until=17, before=['sky:19,0'], film=['ease:0', 'fly:5.6;850,-450,5,40,24,230,45;850,-450,5,70,30,170,45']),
 # Two half-second blows before the silence: red brake lights, and the whole network in trouble
 '23-quick': dict(city=B, until=7.6, before=['sky:19.6,2'], film=['ease:0', 'fly:2;1085,591,1,270,4,14,40;1085,591,1,270,4,10,40']),
 '24-quick': dict(city=B, until=7.6, before=['sky:19.8,2'], film=['ease:0', 'fly:2;1000,592,0,40,70,200,45;1000,592,0,60,70,160,45']),
 # Night, rain, brake lights, almost still. The third letter: the quiet heart of the film.
 '25-night': dict(city=B, until=6.0, before=['sky:20.2,2'], film=['ease:0', 'fly:10.5;1078,590.6,1.4,91,3.5,24,40;1072,590.6,1.4,87,3.5,23,40']),
 # First light at the same kind of crossroads: it is torn up and rebuilt as a roundabout. Hopeful.
 '26-again': dict(city=T, ui=1, until=6, before=['sky:6.1,0', 'key:1', 'view:1011,590,0,35,30,170,45,0,0,0,4,0,-4', 'key:J', 'press:Roundabouts', 'wait:3'], film=['hold:0.4', 'aim:1011,594,1.2', 'tap', 'hold:1', 'key:Escape', 'hold:3.4']),
 # The payoff. The same pale car as in 05, in golden morning light, road open ahead. The biggest moment.
 '27-open': dict(city=T, until=4.6, before=['sky:6.2,0', 'hours:6.2,6.6'], film=['ease:0', 'ride:@-83,2813;8;0,6,2,-150,6,14,45;0,4,1.4,-100,5,13,45;0,3,1.6,-40,6,14,45']),
 '28-flow': dict(city=T, until=7.5, before=['sky:6.8,0'], film=['ease:0', 'fly:3.5;1011,650,0,0,16,90,45;1011,560,0,0,14,80,45']),
 '29-circle': dict(city=B, until=17, before=['sky:17.6,0'], film=['ease:0', 'fly:3.5;1000,592,0,200,24,130,45;1000,592,0,240,18,110,45']),
 '30-bridge': dict(city=B, until=17, before=['sky:17.9,0'], film=['ease:0', 'fly:3.5;85,850,3,-75,9,240,45;160,870,3,-60,6,170,45']),
 # One flight from evening into night, over everybody
 '31-home': dict(city=B, until=17, before=['sky:17.6,0', 'hours:17.7,20.8'], film=['ease:0', 'fly:12;-300,900,0,200,6,1500,45;0,300,0,180,10,900,45;250,-150,0,150,16,700,45;350,-250,0,120,14,1100,45']),
 '32-name': dict(city=B, until=20, before=['sky:21,0'], film=['ease:0', 'fly:6.5;350,-250,0,120,14,1100,45;350,-250,0,112,17,1350,45']),
}
