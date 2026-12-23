"""When everything happens. Music: 96 beats a minute, so a bar is 2.5 s; pictures change on bars or parts of them."""
BAR = 2.5
b = lambda n: n * BAR
END = 126.5
# Shot, first bar, seconds into the shot
CUTS = [('01-click', 0, 0), ('02-bumper', 3.5, 0), ('03-names', 4.5, 0), ('04-rise', 6, 0), ('05-early', 7.5, 0), ('08-roundabout', 10, 0), ('BLACK', 10.86, 0),
        ('TITLE', 11, 0), ('07-bridge', 13, 0), ('06-engineer', 14.5, 0), ('09-interchange', 15.5, 0), ('10-roads', 16.25, 0), ('11-junctions', 17.25, 0),
        ('12-lanes', 18.25, 0), ('13-light', 18.75, 0), ('14-turn', 19.25, 0), ('15-lost', 19.75, 0), ('16-jam', 21, 0), ('17-inside', 22, 0),
        ('18-still', 24.5, 0), ('19-works', 25.5, .5), ('20-river', 26.25, 0), ('21-mayor', 27, 0), ('22-cup', 28, 0), ('23-quick', 29.5, 0), ('24-quick', 29.75, 0),
        ('25-night', 30, 0), ('26-again', 34.5, 0), ('27-open', 36.5, 0), ('28-flow', 39, .4), ('29-circle', 39.75, .3), ('30-bridge', 40.5, .5),
        ('31-home', 41.25, 0), ('32-name', 45.5, 0), ('PS', 47.5, 0)]
# Who speaks, name of the recording, time, words. N is the narrator, M is Mulenga Zulu.
N, M = 'N', 'M'
WORDS = [
 (N, 'n1', 1.6, "This is Mulenga Zulu."), (N, 'n1b', 3.6, "Fifty-eight. Works at the hardware shop."), (N, 'n1c', 6.7, "Patience: calm."), (N, 'n1d', 9.7, "For now."),
 (N, 'n2', 11.5, "Every car in this city is somebody."), (N, 'n2b', 14.15, "With a home, a job, somewhere to be."), (N, 'n2c', 17.45, "Ten minutes ago."),
 (M, 'm1', 19.1, "Dear Engineer."), (M, 'm1b', 20.6, "You do not know me."), (M, 'm1c', 22.4, "But you decide what time I get up."),
 (N, 'n3', 25.2, "The engineer? That's you."),
 (N, 'n4', 32.7, "The city builds itself. You build the roads."), (N, 'n4b', 36.5, "And keep it moving."), (N, 'n4c', 39.2, "Easy."),
 (N, 'n5', 40.8, "Thirty-eight kinds of road."), (N, 'n5b', 43.3, "Forty-seven junctions."), (N, 'n5c', 45.7, "Every lane."), (N, 'n5d', 46.95, "Every light."), (N, 'n5e', 48.2, "Every turn."),
 (N, 'n5f', 50.0, "Then press play."),
 (M, 'm2', 55.1, "Dear Engineer."), (M, 'm2b', 56.6, "I have learnt the whole hymn book."), (M, 'm2c', 59.4, "In the queue."),
 (N, 'n6', 61.4, "And the city won't sit still."), (N, 'n6b', 64.0, "The factories move."), (N, 'n6c', 65.8, "The river rises."), (N, 'n6d', 67.7, "The mayor has had an idea."), (N, 'n6e', 70.5, "And on Saturday, there's a cup final."),
 (M, 'm3', 76.0, "I retire one day, you know."), (M, 'm3b', 78.6, "I have worked out how much of my life I will have spent on this road."), (M, 'm3c', 83.6, "I will not tell you the number."),
 (N, 'n7', 86.8, "So. You try again."),
 (M, 'm4', 91.8, "It used to take forty minutes."), (M, 'm4b', 94.5, "Now it takes twenty-two."), (M, 'm4c', 97.6, "I have started having breakfast sitting down."),
 (N, 'n8', 103.9, "You have twenty years."), (N, 'n8b', 107.0, "And a whole city, that just wants to get home."),
 (N, 'n9', 115.1, "The Long Way Round."),
 (M, 'm5', 119.2, "P.S. We have a new dog."), (M, 'm5b', 121.6, "He barks at buses."), (M, 'm5c', 123.4, "But only the late ones."),
]
HONK = 125.6
# Small print on the opening shot, and when it shows
LABEL = ('All footage captured in-engine', 2.4, 6.0)
# Big words on the picture, landing on the beat: bar, bars shown, words
CARDS = [(6.25, 1.2, 'EVERY CAR|IS SOMEBODY'), (16.25, 1, '38|KINDS OF ROAD'), (17.25, 1, '47|JUNCTIONS'), (18.25, .5, 'EVERY LANE'), (18.75, .5, 'EVERY LIGHT'), (19.25, .5, 'EVERY TURN'),
         (36.75, .9, '40|MINUTES'), (37.75, 1.1, '22|MINUTES'), (41.75, 1, '20 YEARS')]
