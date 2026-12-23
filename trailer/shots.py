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
 '06-engineer': dict(city=B, until=9, before=['sky:8.2,0'], film=['ease:0', 'fly:4;2150,-1800,0,40,28,420,45;2150,-1800,0,60,26,330,45']),
 # A bridge is drawn over the river
 '07-bridge': dict(city=T, ui=1, until=9, before=['sky:9.5,0', 'key:1', 'view:450,1080,0,20,38,420,45,0,0,0,1.2,0,-4', 'key:R', 'press:Arterial'], film=['aim:380,900,0.8', 'tap', 'aim:500,1250,1.2', 'tap', 'hold:1', 'key:Escape', 'hold:2.4']),
 # Signals become a roundabout
 '08-roundabout': dict(city=T, ui=1, until=9, before=['sky:9.5,0', 'key:1', 'view:1011,585,0,60,40,200,45,0,0,0,3,0,-3', 'key:J', 'press:Roundabouts', 'wait:3'], film=['aim:1011,594,0.7', 'tap', 'hold:3']),
 # A great interchange lands on open ground in one click
 '09-interchange': dict(city=T, ui=1, until=9, before=['sky:9.5,0', 'key:1', 'view:1600,-300,0,30,45,700,45,0,0,0,2,0,-8', 'key:J', 'press:Interchanges', 'wait:3'], film=['aim:1600,-300,0.6', 'tap', 'hold:3']),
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
 # One unbroken take with 32: up from the evening queue, over the city, down to lit homes at night, then up into the stars for the name. 17.13 s long; the edit uses the first 10.625 s.
 '31-home': dict(city=B, until=17, before=['sky:17.5,0', 'hours:17.5,21.2'], film=['ease:0', 'fly:17.125;960.82,588.5,-2.679,90,6,150,45;949.38,590.55,5.03,89.8485,7.52689,150,44.9995;923.13,583.68,28.67,92.8851,9.441,150,45.0002;889.48,571.2,57.18,97.6477,11.2949,150,45.0004;855,556.33,79.6,102.713,12.6416,150,44.999;823.14,541.72,86.86,107.386,13.0432,150,44.9994;795.19,529.28,73.95,111.588,12.2116,150,45.0052;772.33,519.32,49.87,115.053,10.7241,150,44.996;755.46,511.81,28.05,117.568,9.12775,150,44.9803;745.53,507.37,19.77,119.25,7.09822,150,45.0367;744.44,506.32,28.73,120.736,3.58858,150,44.8235;752.6,511.89,47.12,122.436,-0.694735,150,44.0714;766.23,526.18,64.94,124.075,-3.59876,150,43.1251;780.73,543.88,78.21,125.531,-5.13467,150,42.4092;794.47,562.12,87.22,126.809,-5.76842,150,41.9263;807.06,579.39,93.59,127.951,-6.04261,150,41.5116;818.18,594.21,98.98,129,-6.5,150,41']),
 # The same take as 31-home, from picture 637 (10.62 s): 32-name.mp4 is cut from it, not filmed again. To make it: ffmpeg -i 31-home.mp4 -vf "select=gte(n\,637),setpts=PTS-STARTPTS" -c:v libx264 -crf 10 -r 60 32-name.mp4
 '32-name': dict(city=B, until=17, before=['sky:17.5,0', 'hours:17.5,21.2'], film=['ease:0', 'fly:17.125;960.82,588.5,-2.679,90,6,150,45;949.38,590.55,5.03,89.8485,7.52689,150,44.9995;923.13,583.68,28.67,92.8851,9.441,150,45.0002;889.48,571.2,57.18,97.6477,11.2949,150,45.0004;855,556.33,79.6,102.713,12.6416,150,44.999;823.14,541.72,86.86,107.386,13.0432,150,44.9994;795.19,529.28,73.95,111.588,12.2116,150,45.0052;772.33,519.32,49.87,115.053,10.7241,150,44.996;755.46,511.81,28.05,117.568,9.12775,150,44.9803;745.53,507.37,19.77,119.25,7.09822,150,45.0367;744.44,506.32,28.73,120.736,3.58858,150,44.8235;752.6,511.89,47.12,122.436,-0.694735,150,44.0714;766.23,526.18,64.94,124.075,-3.59876,150,43.1251;780.73,543.88,78.21,125.531,-5.13467,150,42.4092;794.47,562.12,87.22,126.809,-5.76842,150,41.9263;807.06,579.39,93.59,127.951,-6.04261,150,41.5116;818.18,594.21,98.98,129,-6.5,150,41']),
}
