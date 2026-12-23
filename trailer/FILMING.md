# Filming a batch of shots

For one machine with four cores and no graphics card. Work in the repository, on this branch, without pushing.

1. `export CARGO_PROFILE_RELEASE_LTO=off CARGO_PROFILE_RELEASE_CODEGEN_UNITS=16; cargo build --release -p the-long-way-round --example film`. If it cannot find a Vulkan driver, install `mesa-vulkan-drivers`; `ffmpeg` is needed too.
2. `python3 trailer/shoot.py draft <shots>` films small versions into `trailer/work/draft`. Look at five or six stills from each.
3. Make each shot as good as it can be. The lines in `trailer/shots.py` are a start. The comment says what the shot is for, and `trailer/timeline.py` says how long it is seen and which words are over it. Look for: one clear subject; something in front, in the middle and far away; good light (low sun, long shadows); movement in the picture from the first instant; nothing cut through by the camera; no building in the way; traffic that does what the words say. Keep the length, the city's facts, and any person named. Try at least three different views for a shot without an interface.
4. `python3 trailer/shoot.py final <shots>` films at 1920x1080, 60 pictures a second. A second of film takes about 25 s of work. Wait for it in the foreground, in pieces under ten minutes.
5. Look at stills of the finished clip, then copy `<shot>.mp4` and `<shot>.log` to `/mnt/project-files/trailer/clips/`, and write the final line of `shots.py` for each shot to `/mnt/project-files/trailer/clips/<shot>.txt`. Write the `.txt` last: it says the clip is ready.

Commands are at the top of `crates/app/examples/film.rs`. Yaw 0 looks north and grows anticlockwise. `sky:hour,weather`: 0 clear, 1 overcast, 2 rain, 3 fog.
