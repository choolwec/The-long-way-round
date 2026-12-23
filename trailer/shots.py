"""Every shot in the trailer, in order. The commands are those of crates/app/examples/film.rs."""
T, B = 'two-years', 'twenty-years-busy'
SHOTS = {
 # 1  one car before dawn
 '01-car': dict(city=T, until=4.8, before=['sky:5.0,0'], film=['ease:0', 'ride:936;13;0,0,1.2,14,7,9,50;0,1,1.2,4,7,10,50;0,3,1.4,-6,9,13,50']),
 # 2  the same road, an hour later
 '02-queue': dict(city=B, until=6.0, before=['sky:5.6,0', 'hours:5.6,6.4'], film=['ease:1', 'fly:6;1100,592,1,90,4,40,45;1060,592,2,90,7,75,45']),
 # 3  the whole city
 '03-rise': dict(city=B, until=7.0, before=['sky:6.5,0', 'hours:6.5,7.1'], film=['ease:1', 'fly:6;1000,592,2,90,9,70,45;700,300,0,105,22,500,45;250,-150,0,115,18,1700,45']),
 '03b-late': dict(city=B, until=7.5, before=['sky:7.4,0'], film=['ease:0', 'fly:2;240,-98,1,60,6,22,40;236,-98,1,50,6,20,40']),
 '03c-lost': dict(city=B, until=7.5, before=['sky:7.4,0'], film=['ease:0', 'fly:2;0,-150,0,30,70,110,45;0,-150,0,45,70,100,45']),
 '03d-early': dict(city=B, until=7.5, before=['sky:7.4,0'], film=['ease:0', 'fly:3.5;216,-250,1.5,0,3,24,38;216,-240,1.5,6,3,20,38']),
 # 8  the city pushes back
 '08a-works': dict(city=B, until=9, before=['sky:16.8,1'], film=['ease:0', 'fly:3.5;1700,-600,10,30,10,260,40;1700,-600,20,10,8,230,40']),
 '08b-river': dict(city=B, until=9, before=['sky:16.5,2'], film=['ease:0', 'fly:3.5;60,1000,5,20,8,260,45;60,1000,5,0,6,200,45']),
 '08c-mayor': dict(city=B, until=9, before=['sky:10,3'], film=['ease:0', 'fly:3.5;250,-50,20,150,10,200,45;250,-50,20,175,10,170,45']),
 '08d-cup': dict(city=B, until=17, before=['sky:19.6,2'], film=['ease:0', 'fly:4;850,-450,5,45,22,300,45;850,-450,5,75,28,210,45']),
 # 9  night, rain, brake lights
 '09-jam': dict(city=B, until=6.0, before=['sky:21.5,2'], film=['ease:0', 'fly:6;1100,592,2,-90,5,45,38;1092,592,2,-90,5,45,38']),
 # 11  day into night
 '11-home': dict(city=B, until=17, before=['sky:17.6,0', 'hours:17.6,20.6'], film=['ease:0', 'fly:14;-300,900,0,200,6,1500,45;0,300,0,180,10,900,45;250,-150,0,150,16,700,45;350,-250,0,120,14,1100,45']),
}
