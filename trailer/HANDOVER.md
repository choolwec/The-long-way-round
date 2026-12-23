# Trailer: where it stands, and how to carry on

Wanted: a two-minute trailer, properly written, properly shot, with a good voice, mostly from pictures of the game itself.

## Done

- `SCRIPT.md`: script, voices and shot list, with times. A first draft: no voice has read it, so lengths are guesses.
- `music.py`: a two-minute score made from the game's own theme. It runs, but **nobody has listened to it**. Needs Python 3 with NumPy and SciPy, takes about three minutes: `python music.py work` writes `work/music.wav`. The sections are locked to bars at 92 beats a minute (2.609 s a bar):

| Bar | Time | What happens |
|---|---|---|
| 0 | 0:00.0 | Silence, first note in bar 2 |
| 7 | 0:18.3 | The city: a layer joins every bar or two |
| 13 | 0:33.9 | Title card lands after a short silence |
| 15 | 0:39.1 | The job: full band |
| 24 | 1:02.6 | The city pushes back: minor, drums |
| 30 | 1:18.3 | Everything drops out |
| 32 | 1:23.5 | The second letter: kalimba alone |
| 36 | 1:33.9 | Everybody home, a tone higher |
| 41 | 1:47.0 | The name of the game: last chord, rings to about 1:53 |

  These times replace those in `SCRIPT.md` where they differ. Cut pictures on bars.
- The film camera, `crates/app/examples/film.rs`, with small changes that let the game run on a clock which moves one picture at a time (`crates/app/src/clock.rs`, used in `app.rs`, `worker.rs` and `ui`), a camera that can be held anywhere, and a lens that can be changed (`crates/render/src/camera.rs`). Ordinary play uses the real clock and the usual lens as before. The tests have not been run since these changes.

It builds on Windows, and loading a city and taking four stills worked. **Recording (`rec`, `fly`, `ride`, `glide`, `cut`) has been compiled but never tried.** The four stills have not been looked at.

## The film camera

It takes every command of `play.rs`, and these:

| Command | What it does |
|---|---|
| `rec:name,fps` … `cut` | Records every picture between them to `$FILM/name.mp4`, through ffmpeg (`$FFMPEG`, or the one on the path) |
| `fly:secs;x,y,z,yaw,pitch,dist,fov;…` | A smooth line through the views. `z` counts from the ground, angles are in degrees, a pitch below 0 looks up, `fov` 0 is the usual 45 |
| `ride:n;secs;…` | The same, counted from vehicle `n` and turning with it |
| `find:x,y,radius` | Lists vehicles near a place, with their numbers for `ride` |
| `hours:from,to` | The hour moves over the next flight. Set `sky:hour,weather` first |
| `pace:n` | How fast the city moves, any number |
| `ease:0` or `ease:1` | Even pace, or a soft start and end |
| `glide:x,y,secs` | Moves the pointer, which is drawn when the interface shows |
| `hold:secs`, `hide:1` or `hide:0`, `free:` | Wait; hide or show the interface; give the camera back to the game |
| `lens:` | Not made; give the angle in `fly` |

`SIZE=2560x1440` records large and scales down to 1920x1080, which smooths edges. `. trailer/env.sh` sets the folders.

    . trailer/env.sh
    film load:docs/testing/saves/twenty-years-busy.lwr settle hide:1 sky:6.2,0 rec:dawn,60 "fly:6;200,0,0,30,25,900,0;200,0,0,60,12,500,30" cut

Places are in `crates/world/data/map.json`: the centre is near 250,-150, the stadium 850,-450, the lake -2050,-2000.

## Left to do

1. Build the film camera where the work goes on, and try a recording.
2. Look for the shots in the script and film trial versions. Then make the final ones from the finished game: the models were still being improved when this was written.
3. The voices. The plan was Kokoro, a free voice under the Apache 2.0 licence that needs no account: `bm_george` or another British man for the narrator, a woman's voice for the resident. Try several, and change the script wherever a line sounds wrong.
4. Sound: engines, crickets, rain, clicks and horns can be made like those in `crates/audio/src/synth.rs`.
5. Titles, from `docs/brand/logo.png` and the Inter typeface in `crates/app/assets/fonts`.
6. Edit, lower the music under the voices, grade, and even out the loudness. Make a 1080p version and a small one for a phone.
7. Watch it from start to end, and check the facts listed in the script.

Nothing may be paid for, and no account opened, without the owner's yes.
