"""Every shot in the trailer, in order. The commands are those of crates/app/examples/film.rs."""
T, B = 'two-years', 'twenty-years-busy'
SHOTS = {
 # 1  one car before dawn
 '01-car': dict(city=T, until=4.6, before=['sky:4.9,0', 'hours:4.9,5.3'], film=['ease:0', 'ride:@-83,2813;13.5;0,0,0.9,20,4,8,50;0,0,1.1,8,5,9,50;0,1,1.6,-6,7,12,48;0,6,3,-10,9,24,45']),
 # 2  the same road, an hour later
 '02-queue': dict(city=B, until=6.0, before=['sky:5.6,0', 'hours:5.6,6.4'], film=['ease:1', 'fly:6;1100,592,1,90,4,40,45;1060,592,2,90,7,75,45']),
 # 3  the whole city
 '03-rise': dict(city=B, until=7.0, before=['sky:6.5,0', 'hours:6.5,7.1'], film=['ease:1', 'fly:6;1000,592,2,90,9,70,45;700,300,0,105,22,500,45;250,-150,0,115,18,1350,45']),
 '03b-late': dict(city=B, until=7.5, before=['sky:7.4,0'], film=['ease:0', 'fly:2;232,-98,1.2,75,5,13,40;231,-98,1.2,70,5,12,40']),
 '03c-lost': dict(city=B, until=7.5, before=['sky:7.4,0'], film=['ease:0', 'fly:2;1000,592,0,0,80,120,45;1000,592,0,25,80,105,45']),
 '03d-early': dict(city=B, until=7.5, before=['sky:7.4,0'], film=['ease:0', 'fly:3.5;216,-250,1.5,0,3,24,38;216,-240,1.5,6,3,20,38']),
 # 4  one of them
 '04-click': dict(city=B, ui=1, text=1.6, until=7.0, before=['sky:7.2,0', 'view:1085,592,1,60,24,48,40,0,0,0,-1.2,0,-0.7'], film=['hold:0.4', 'aim:@1085,592,1.3', 'tap', 'hold:4']),
 # 6  the work
 '06a-bridge': dict(city=T, ui=1, until=9, before=['sky:9.5,0', 'key:1', 'view:450,1080,0,20,38,420,45,0,0,0,1.2,0,-4', 'key:R', 'press:Arterial'], film=['aim:380,900,0.8', 'tap', 'aim:500,1250,1.4', 'tap', 'hold:1', 'key:Escape', 'hold:2']),
 '06b-roundabout': dict(city=T, ui=1, until=9, before=['sky:9.5,0', 'key:1', 'view:1011,585,0,60,40,200,45,0,0,0,3,0,-3', 'key:J', 'press:Roundabouts', 'wait:3'], film=['aim:1011,594,0.8', 'tap', 'hold:2.2']),
 '06d-over': dict(city=B, until=9, before=['sky:8.2,0'], film=['ease:0', 'fly:3.5;2150,-1800,0,40,28,420,45;2150,-1800,0,60,26,330,45']),
 '07a-roads': dict(city=T, ui=1, text=1.6, until=9, before=['sky:10,0', 'key:1', 'view:250,-1350,0,10,40,300,45,0,0,0,3,0,-3', 'key:R', 'press:Local', 'wait:3'], film=['to:Collector,0.35', 'tap', 'to:Arterial,0.4', 'tap', 'to:Motorway,0.4', 'tap', 'to:Rural,0.4', 'tap', 'to:Special,0.4', 'tap', 'hold:0.8']),
 '07b-junctions': dict(city=T, ui=1, text=1.6, until=9, before=['sky:10,0', 'key:1', 'view:250,-1350,0,10,40,300,45,0,0,0,3,0,-3', 'key:J', 'press:Priority', 'wait:3'], film=['to:Roundabouts,0.4', 'tap', 'hold:0.15', 'to:Signals,0.4', 'tap', 'hold:0.15', 'to:Interchanges,0.4', 'tap', 'hold:0.8']),
 '07c-lanes': dict(city=B, until=9, before=['sky:12,0', 'key:F4', 'wait:40'], film=['ease:0', 'fly:3;1000,592,0,0,60,160,45;1000,592,0,15,55,140,45']),
 '07d-light': dict(city=T, until=9, before=['sky:8,0'], film=['ease:0', 'fly:3;1011,594,1,80,9,42,40;1011,594,1,72,9,38,40']),
 '07e-turn': dict(city=B, until=9, before=['sky:8,0'], film=['ease:0', 'ride:@1000,630;4;0,0,1.5,30,18,16,50;0,0,1.5,10,14,14,50']),
 '07f-lost': dict(city=B, until=9, before=['sky:12,0', 'key:F3', 'wait:40'], film=['ease:0', 'fly:4;250,-150,0,10,55,1900,45;250,-150,0,25,50,1500,45']),
 # 8  the city pushes back
 '08-still': dict(city=B, until=7.5, before=['sky:7.6,3'], film=['pace:7', 'ease:0', 'fly:3;1000,592,0,70,24,190,45;1000,592,0,80,20,160,45']),
 '08a-works': dict(city=B, until=9, before=['sky:16.8,1'], film=['ease:0', 'fly:3.5;1750,-900,0,40,16,330,45;1700,-860,0,55,13,270,45']),
 '08b-river': dict(city=B, until=9, before=['sky:16.5,2'], film=['ease:0', 'fly:3.5;85,850,3,-60,7,240,45;85,850,3,-58,5,180,45']),
 '08c-mayor': dict(city=B, ui=1, text=1.7, until=9, before=['sky:16,1', 'key:1', 'view:250,-50,20,150,10,200,45,0,0,0,-0.5,0,0', 'press:Office', 'wait:4', 'press:Rules of the council', 'wait:6'], film=['hold:3.5']),
 '08d-cup': dict(city=B, until=17, before=['sky:19,0'], film=['ease:0', 'fly:5.6;850,-450,5,40,24,230,45;850,-450,5,70,30,170,45']),
 # 9  night, rain, brake lights
 '09-jam': dict(city=B, until=6.0, before=['sky:20.2,2'], film=['ease:0', 'fly:6;1078,590.6,1.4,91,3.5,24,40;1074,590.6,1.4,89,3.5,24,40']),
 # 10  the first car again
 '10-again': dict(city=T, until=4.6, before=['sky:6.2,0', 'hours:6.2,6.6'], film=['ease:0', 'ride:@-83,2813;10.5;0,6,2,-150,6,14,45;0,4,1.4,-100,5,13,45;0,3,1.6,-40,6,14,45']),
 # 11  day into night
 '11-home': dict(city=B, until=17, before=['sky:17.6,0', 'hours:17.7,20.8'], film=['ease:0', 'fly:13.4;-300,900,0,200,6,1500,45;0,300,0,180,10,900,45;250,-150,0,150,16,700,45;350,-250,0,120,14,1100,45']),
 # 12  under the name of the game
 '12-name': dict(city=B, until=20, before=['sky:21,0'], film=['ease:0', 'fly:7;350,-250,0,120,14,1100,45;350,-250,0,112,17,1350,45']),
}
