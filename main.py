import os, json, random, subprocess, time, math, wave
from array import array
import requests
import species
import episode as ep
from art import W_, H_, FPS, EMOTIONS, ACTIONS, SETTINGS
from studio import Studio, MOODS

WORK = ep.WORK
MODEL = ep.MODEL


# ---------------------------------------------------------------- story
def get_story(kinds):
    topic = random.choice(ep.TOPICS)
    cast_txt = "; ".join(f"c{i} is a {k}" for i, k in enumerate(kinds))
    prompt = (
        "Write a cheerful animated cartoon script in simple, warm Egyptian-friendly Arabic for kids "
        "aged 3 to 6. There is NO narrator: only the animal characters talk to each other. "
        f"Moral theme: {topic}. The cast: {cast_txt}. c0 is the main hero. "
        "Give every character a cute, different Arabic name (not a famous cartoon character) and a gender "
        "(boy or girl). "
        "Tell it as a small adventure with gentle suspense that is never scary: for example a lost item, "
        "a rainy surprise, a long path in the evening, a tricky bridge, a mystery sound that turns out to be "
        "something friendly. "
        "Rules: gentle, funny and joyful, no violence, no scary scenes, no politics, no brand names. "
        "First write an intro of 2 or 3 lines where the characters greet the viewers, say their names and "
        "tease what the episode is about. Then exactly 10 scenes. Each scene has 4 to 6 short lines of "
        "dialogue, each line 1 or 2 short Arabic sentences. The characters must say what they are doing and "
        "feeling so the story is clear without a narrator, call each other by name, ask each other "
        "questions, and react to each other. The last scene states the moral clearly. "
        "Then an outro of 2 or 3 lines: they cheer, say goodbye and invite the viewers to subscribe to the "
        "channel Bampino Kids and wait for the next story. "
        f"Each scene has a setting, one of {SETTINGS}, and a mood, one of {MOODS}: use day for the beginning, "
        "rain or night only for the small cozy problem, and sunset or rainbow for the happy ending. "
        f"Each line has an emotion, one of {EMOTIONS}, and an action, one of {ACTIONS} "
        "(use wave for greetings and jump for big excitement, otherwise none). "
        "Return ONLY JSON in this shape: "
        '{"title": "Arabic title", "description": "Arabic description with the moral", '
        '"characters": [{"id": "c0", "name": "Arabic name", "gender": "boy"}], '
        '"intro": [{"who": "c0", "text": "Arabic text", "emotion": "happy", "action": "wave"}], '
        '"scenes": [{"setting": "garden", "mood": "day", "lines": [{"who": "c1", "text": "Arabic text", '
        '"emotion": "happy", "action": "none"}]}], '
        '"outro": [{"who": "c0", "text": "Arabic text", "emotion": "happy", "action": "jump"}]}'
    )
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent"
    headers = {"x-goog-api-key": os.environ["GEMINI_API_KEY"]}
    body = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"responseMimeType": "application/json"},
    }
    # Gemini can temporarily return 429/503 when shared capacity is busy.
    # Retry transient API/network failures with increasing waits before failing the episode.
    for attempt in range(6):
        try:
            r = requests.post(url, headers=headers, json=body, timeout=180)
            if r.ok:
                try:
                    parts = r.json()["candidates"][0]["content"]["parts"]
                    story = json.loads("".join(p.get("text", "") for p in parts))
                    if not isinstance(story, dict) or not story.get("scenes"):
                        raise ValueError("Gemini returned an empty or invalid story")
                    return story
                except (KeyError, IndexError, TypeError, ValueError, json.JSONDecodeError) as e:
                    print("story response parse/validation error:", repr(e))
            else:
                print("Gemini API error:", r.status_code, r.text[:500])
                if r.status_code not in (408, 429, 500, 502, 503, 504):
                    raise SystemExit("Story generation failed with non-retryable HTTP status")
        except requests.RequestException as e:
            print("Gemini request error:", repr(e))
        if attempt < 5:
            delay = min(60, 10 * (attempt + 1))
            print(f"Retrying story generation in {delay}s (attempt {attempt + 2}/6)")
            time.sleep(delay)
    raise SystemExit("Story generation failed after 6 attempts")


def clean_story(story, kinds):
    cast, intro, scenes, outro = ep.clean_story(story, kinds)
    raw = [s for s in story.get("scenes", []) if ep.clean_lines(s.get("lines"), ["c0"])]
    for sc, rs in zip(scenes, raw):
        sc["mood"] = rs.get("mood") if rs.get("mood") in MOODS else "day"
    for sc in scenes:
        sc.setdefault("mood", "day")
    return cast, intro, scenes, outro


# ---------------------------------------------------------------- sound
def write_sfx(events, rains, total, path):
    SR = ep.SR
    buf = [0.0] * int(SR * (total + 1))
    lib = {"boing": ep.fx_boing(), "pop": ep.fx_pop(), "ding": ep.fx_ding(), "whoosh": ep.fx_whoosh()}
    for t, kind in events:
        if kind == "cheer":
            for j in range(5):
                wav = ep.fx_ding(880 * (2 ** (j * 2 / 12.0)))
                st = int((t + j * 0.13) * SR)
                for i, v in enumerate(wav):
                    if st + i < len(buf):
                        buf[st + i] += v
            continue
        wav = lib[kind]
        st = int(t * SR)
        for i, v in enumerate(wav):
            if st + i < len(buf):
                buf[st + i] += v
    for t0, t1 in rains:
        lp = 0.0
        a, b = int(t0 * SR), min(len(buf), int(t1 * SR))
        for i in range(a, b):
            x = random.uniform(-1, 1)
            lp += (x - lp) * 0.55
            fade = min(1.0, (i - a) / (SR * 0.6), (b - i) / (SR * 0.6))
            buf[i] += 0.16 * (x - lp) * fade
    data = array("h", (int(max(-1.0, min(1.0, v)) * 30000) for v in buf))
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(data.tobytes())


# ---------------------------------------------------------------- build the episode
def build_video(story, kinds, out_path, renderer="2d"):
    cast, intro, scenes, outro = clean_story(story, kinds)
    voices = {}
    count = {"boy": 0, "girl": 0}
    for c in cast:
        voices[c["id"]] = ep.VOICE_BY[(c["gender"], count[c["gender"]] % 3)]
        count[c["gender"]] += 1
    rnd = random.Random(random.randint(1, 10 ** 6))
    show = Studio([dict(id=c["id"], species=c["species"]) for c in cast], rnd)

    timeline, narr, sfx, rains = [], bytearray(), [], []
    state = dict(cursor=0.0, n=0)

    def add(kind, setting, mood, lines, dur=None, **extra):
        t0 = state["cursor"]
        items = []
        for ln in lines:
            mp3, wav = f"{WORK}/l{state['n']}.mp3", f"{WORK}/l{state['n']}.wav"
            ep.speak(ln["text"], voices[ln["who"]], mp3)
            ep.to_wav(mp3, wav)
            a = ep.read_wav(wav)
            d = len(a) / 16000
            cur = state["cursor"]
            gap = max(0.0, cur - (len(narr) / 2 / 16000))
            narr.extend(b"\x00\x00" * int(16000 * gap))
            narr.extend(a.tobytes())
            items.append(dict(who=ln["who"], start=cur, end=cur + d, env=ep.envelope(a),
                              emotion=ln["emotion"], action=ln["action"], text=ln["text"]))
            if ln["action"] == "jump":
                sfx.append((cur + 0.05, "boing"))
            elif ln["action"] == "wave":
                sfx.append((cur + 0.05, "pop"))
            elif ln["emotion"] == "surprised":
                sfx.append((cur + 0.05, "ding"))
            state["cursor"] = cur + d + 0.25
            state["n"] += 1
        if lines:
            state["cursor"] += 0.6
        if dur is not None:
            state["cursor"] = max(state["cursor"], t0 + dur)
        sc = dict(kind=kind, setting=setting, mood=mood, t0=t0, t1=state["cursor"], items=items, **extra)
        timeline.append(sc)
        sfx.append((t0, "whoosh"))
        for i in range(len(cast)):
            sfx.append((t0 + 0.18 * i + 0.9, "pop"))
        if mood == "rain":
            rains.append((t0, state["cursor"]))
        return sc

    add("dance", random.choice(["garden", "beach", "forest"]), "day", intro, dur=7.0,
        title=story.get("title", ""), bpm=112)
    songs_used = []
    n_sc = len(scenes)
    ball_at = min(2, max(0, n_sc - 3))
    chase_at = min(5, max(0, n_sc - 3))
    song_at = min(7, max(0, n_sc - 2))
    song = ep.pick_song()
    for si, sc in enumerate(scenes):
        add("story", sc["setting"], sc["mood"], sc["lines"])
        if si == ball_at:
            b = add("ball", random.choice(["garden", "beach"]), "day", [], dur=10.0)
            for ht in show.hits(b["t0"], 10.0):
                sfx.append((ht, "pop"))
        if si == chase_at:
            add("chase", random.choice(["garden", "forest"]), "day", [], dur=9.0)
        if si == song_at:
            mood = random.choice(["day", "sunset"])
            if song:
                d = song["dur"]
                s2 = add("dance", random.choice(["garden", "room", "beach"]), mood, [], dur=d,
                         bpm=song["bpm"], lyrics=song["lyrics"])
                songs_used.append((song["path"], s2["t0"], d))
            else:
                beat = f"{WORK}/beat.wav"
                ep.make_music(beat, seconds=16, step=0.27)
                s2 = add("dance", random.choice(["garden", "room", "beach"]), mood, [], dur=15.0, bpm=111)
                songs_used.append((beat, s2["t0"], 15.0))
        print("voices done for scene", si + 1)
    last = add("party", "garden", random.choice(["rainbow", "sunset"]), outro)
    sfx.append((last["t0"] + 0.3, "cheer"))
    total = state["cursor"] + 1.0
    narr.extend(b"\x00\x00" * int(16000 * max(0.0, total - len(narr) / 2 / 16000)))
    with wave.open(f"{WORK}/narration.wav", "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(16000)
        w.writeframes(bytes(narr))
    write_sfx(sfx, rains, total, f"{WORK}/sfx.wav")

    if renderer == "blender3d":
        # Export the actual generated cast, scene timeline, dialogue timings and mouth envelopes.
        timeline_path = f"{WORK}/episode_timeline.json"
        frames_dir = f"{WORK}/blender_frames"
        os.makedirs(frames_dir, exist_ok=True)
        render_fps = max(1, int(os.environ.get("BAMPINO_3D_RENDER_FPS", "12")))
        render_width = max(160, int(os.environ.get("BAMPINO_3D_RENDER_WIDTH", "480")))
        render_height = max(90, int(os.environ.get("BAMPINO_3D_RENDER_HEIGHT", "270")))
        payload = {
            "duration": total, "render_fps": render_fps,
            "width": render_width, "height": render_height,
            "cast": cast, "timeline": timeline,
        }
        with open(timeline_path, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False)
        subprocess.run([
            "blender", "--background", "--python", "blender_episode.py", "--",
            "--timeline", timeline_path, "--output", f"{frames_dir}/frame_"
        ], check=True)
        ep.run([
            "ffmpeg", "-y", "-framerate", str(render_fps), "-i", f"{frames_dir}/frame_%06d.png",
            "-r", str(FPS), "-c:v", "libx264", "-preset", "veryfast", "-crf", "21",
            "-pix_fmt", "yuv420p", f"{WORK}/silent.mp4"
        ])
    elif renderer == "2d":
        enc = subprocess.Popen(
            ["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W_}x{H_}", "-r", str(FPS),
             "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-pix_fmt", "yuv420p",
             f"{WORK}/silent.mp4"], stdin=subprocess.PIPE, stderr=subprocess.DEVNULL)
        nframes = int(total * FPS)
        si, last_si = 0, -1
        for f in range(nframes):
            t = f / FPS
            while si < len(timeline) - 1 and t >= timeline[si]["t1"]:
                si += 1
            sc = timeline[si]
            if si != last_si:
                show.reset_offsets()
                show.reset_camera()
                show.mood = sc["mood"]
                last_si = si
            st = None
            for it in sc["items"]:
                if it["start"] <= t < it["end"]:
                    idx = min(int((t - it["start"]) * FPS), len(it["env"]) - 1)
                    st = dict(speaker=it["who"], mouth=ep.mouth_of(it["env"][idx]), emotion=it["emotion"],
                              action=it["action"], t_in=t - it["start"], text=it["text"])
                    break
            ts, ln_ = t - sc["t0"], sc["t1"] - sc["t0"]
            kind = sc["kind"]
            if kind == "story":
                im = show.story_frame(si, sc["setting"], t, ts, ln_, st, False)
            elif kind == "party":
                im = show.story_frame(si, sc["setting"], t, ts, ln_, st, True)
            elif kind == "ball":
                im = show.ball_frame(si, sc["setting"], t, ts, ln_, st)
            elif kind == "chase":
                im = show.chase_frame(si, sc["setting"], t, ts, ln_, st)
            else:
                lyric = None
                if sc.get("lyrics"):
                    lyric = sc["lyrics"][min(len(sc["lyrics"]) - 1, int(ts / ln_ * len(sc["lyrics"])))]
                im = show.dance_frame(si, sc["setting"], t, ts, ln_, st, bpm=sc.get("bpm", 112),
                                      title=sc.get("title"), lyric=lyric)
            enc.stdin.write(im.tobytes())
        enc.stdin.close()
        if enc.wait() != 0:
            raise RuntimeError("2D video encoder failed")
    else:
        raise ValueError("renderer must be '2d' or 'blender3d'")


    music = ep.pick_music()
    cmd = ["ffmpeg", "-y", "-i", f"{WORK}/silent.mp4", "-i", f"{WORK}/narration.wav",
           "-i", f"{WORK}/sfx.wav", "-stream_loop", "-1", "-i", music]
    for p, _, _ in songs_used:
        cmd += ["-i", p]
    bg = "[3:a]volume=0.10"
    for _, ts, d in songs_used:
        bg += f",volume=0:enable='between(t,{ts:.2f},{ts + d:.2f})'"
    fc = ["[1:a]volume=1.6[v]", "[2:a]volume=0.55[fx]", bg + "[bg]"]
    labels = ["[v]", "[fx]", "[bg]"]
    for j, (_, ts, d) in enumerate(songs_used):
        ms = int(ts * 1000)
        fc.append(f"[{4 + j}:a]atrim=0:{d:.2f},asetpts=PTS-STARTPTS,aformat=channel_layouts=stereo,"
                  f"adelay={ms}|{ms},volume=0.8[s{j}]")
        labels.append(f"[s{j}]")
    fc.append("".join(labels) + f"amix=inputs={len(labels)}:duration=first:normalize=0[a]")
    cmd += ["-filter_complex", ";".join(fc), "-map", "0:v", "-map", "[a]", "-c:v", "copy",
            "-c:a", "aac", "-b:a", "160k", "-shortest", out_path]
    ep.run(cmd)
    return total, cast


def main():
    kinds = ep.pick_cast()
    print("Cast:", kinds)
    story = get_story(kinds)
    print("Title:", story["title"])
    total, cast = build_video(story, kinds, "final.mp4")
    print("Video length: %.0f seconds" % total, [c["name"] for c in cast])
    ep.upload(story, "final.mp4")


if __name__ == "__main__":
    main()
