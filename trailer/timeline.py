"""When everything happens. Music: 92 beats a minute, so a bar is 2.6087 s; pictures change on bars or parts of them."""
BAR = 240 / 92
b = lambda n: n * BAR
END = 120.5
# Shot, first bar, seconds into the shot
CUTS = [('01-car', 0, 0), ('02-queue', 5, .3), ('03-rise', 7, .3), ('03b-late', 9, 0), ('03c-lost', 9.5, 0), ('03d-early', 10, 0), ('04-click', 11, 0), ('BLACK', 12.76, 0),
        ('TITLE', 13, 0), ('06a-bridge', 15, 0), ('06b-roundabout', 17, 0), ('06d-over', 18, 0), ('07a-roads', 19, 0), ('07b-junctions', 20, 0), ('07c-lanes', 21, 0),
        ('07d-light', 21.75, 0), ('07e-turn', 22.25, .4), ('07f-lost', 22.75, 0), ('08-still', 24, 0), ('08a-works', 25, 0), ('08b-river', 26, 0), ('08c-mayor', 27, 0), ('08d-cup', 28, 0),
        ('09-jam', 30, 0), ('10-again', 32, 0), ('11-home', 36, 0), ('12-name', 41, 0), ('PS', 43, 0)]
# Voice, name of the recording, time, words
R, N = ('bf_emma', .86), ('bm_george', .9)
WORDS = [
 (R, 'r1', 2.9, "You do not know me."), (R, 'r1b', 5.0, "But you decide what time I get up."),
 (R, 'r2', 10.0, "The road to work is yours to fix."), (R, 'r2b', 14.4, "And I am hopeful."),
 (N, 'n1', 18.9, "Everybody on this road is somebody."), (N, 'n1b', 23.5, "Somebody's late."), (N, 'n1c', 25.1, "Somebody's lost."), (N, 'n1d', 26.85, "Somebody left early, to be sure."),
 (N, 'n2', 30.3, "And every one of them is waiting,"), (N, 'n2b', 33.3, "for you."),
 (N, 'n3', 39.7, "You are not the mayor."), (N, 'n3b', 42.0, "You do not build the city."), (N, 'n3c', 45.0, "You just have to keep it moving."),
 (N, 'n4', 50.0, "Thirty-eight kinds of road."), (N, 'n4b', 52.6, "Forty-seven junctions."),
 (N, 'n4c', 55.1, "Every lane,"), (N, 'n4d', 57.0, "every light,"), (N, 'n4e', 58.3, "every turn:"), (N, 'n4f', 59.9, "yours."),
 (N, 'n5', 62.95, "But a city never sits still."), (N, 'n5b', 66.0, "The factories move."), (N, 'n5c', 68.5, "The river rises."), (N, 'n5d', 70.65, "The mayor has had an idea."), (N, 'n5e', 74.2, "And on Saturday, there is a cup final."),
 (N, 'n6', 80.5, "So you try again."),
 (R, 'r3', 84.6, "It used to take forty minutes."), (R, 'r3b', 87.5, "Now it takes twenty-two."), (R, 'r3c', 90.4, "I have started having breakfast sitting down."),
 (N, 'n7', 95.2, "Twenty years."), (N, 'n7b', 97.8, "One city."), (N, 'n7c', 100.6, "And everybody in it just wants to get home."),
 (N, 'n8', 108.8, "The Long Way Round."),
 (R, 'r4', 112.9, "P.S. We have a new dog."), (R, 'r4b', 115.2, "He barks at buses."), (R, 'r4c', 117.2, "But only the late ones."),
]
HONK = 119.25
# Small print on the opening shot, and when it shows
LABEL = ('All footage captured in-engine', 2.4, 5.8)
