# How the trailer is made

About two minutes, 1920x1080 at 60 pictures a second. Everything is free: the pictures are the game itself, the music and sounds are worked out in Python, the voices are Qwen3-TTS (Apache 2.0) speaking in voices made from a description, and the handwriting is Caveat (Open Font Licence, `LICENCE-Caveat.txt`).

| File | What it holds |
|---|---|
| `SCRIPT.md` | The idea, the words and the pictures |
| `timeline.py` | When each shot, word and big title comes. Change times here only; the music, sound and titles follow |
| `shots.py` | Each shot: city, hour, weather, flight and clicks |
| `FILMING.md`, `shoot.py` | How to film, also on several machines at once |
| `music.py` | The score, from the game's own theme |
| `voice.py`, `pick.py`, `voices/` | The words: speak whole scenes, find the lines in them, choose the takes. `voices/` holds a sample of each speaker |
| `sound.py` | The mix. `NARRATOR=N1` or `N3` chooses the narrator |
| `titles.py`, `cut.py` | Everything written on the picture, and the edit |

Order: film; `python trailer/music.py`; `python trailer/voice.py speak N3`, `speak M`, `cut`; `python trailer/pick.py`; `NARRATOR=N3 python trailer/sound.py final`; `python trailer/cut.py final`. For the other narrator, make its mix and then `NARRATOR=N1 PICTURE=<finished film> python trailer/cut.py final <new film>`, which keeps the picture and changes only the sound. `python trailer/cut.py draft` makes a small, quick version, and `40-45` as a last word makes only those seconds.

Needs ffmpeg and Python 3 with NumPy, SciPy, Pillow and soundfile; `voice.py speak` needs qwen-tts, and `voice.py cut` needs faster-whisper. The results go to `trailer/work/`, which is not kept in the repository.

The film camera is `crates/app/examples/film.rs`; its commands are listed at the top of that file. Filming uses a clock that moves one picture at a time (`crates/app/src/clock.rs`), so a slow computer still makes a smooth film. Ordinary play uses the real clock.

Facts that must stay true are at the end of `SCRIPT.md`.
