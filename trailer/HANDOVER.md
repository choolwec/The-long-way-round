# How the trailer is made

Two minutes, 1920x1080 at 60 pictures a second. Everything is free: the pictures are the game itself, the music and sounds are worked out in Python, the voices are Kokoro (Apache 2.0) and the handwriting is Caveat (Open Font Licence, `LICENCE-Caveat.txt`).

| File | What it holds |
|---|---|
| `SCRIPT.md` | The idea, the words and the pictures |
| `timeline.py` | When each shot, word and sound comes. Change times here only |
| `shots.py` | Each shot: city, hour, weather, flight and clicks |
| `shoot.py` | Films shots: `python trailer/shoot.py draft` (small, three minutes) or `final` (about an hour on four cores without a graphics card), with shot names to film only some |
| `music.py` | The score, from the game's own theme: `python trailer/music.py trailer/work/sound` |
| `voice.py` | The words: `python trailer/voice.py <folder with kokoro-v1.0.onnx and voices-v1.0.bin>`, which come from the releases of `thewh1teagle/kokoro-onnx` |
| `titles.py`, `sound.py`, `cut.py` | Title card and postscript, the mix, the edit. Each takes `draft` or `final` |

Order: build the film camera (`cargo build --release -p the-long-way-round --example film`), then `music`, `voice`, `shoot`, `titles`, `sound`, `cut`. Needs ffmpeg and Python 3 with NumPy, SciPy, Pillow, soundfile and kokoro-onnx. The results go to `trailer/work/`, which is not kept in the repository.

The film camera is `crates/app/examples/film.rs`; its commands are listed at the top of that file. Filming uses a clock that moves one picture at a time (`crates/app/src/clock.rs`), so a slow computer still makes a smooth film. Ordinary play uses the real clock.

Facts that must stay true: 38 road types and 47 junction layouts (README); the cup final, floods, moving industry and the mayor's rules are all in the game.
