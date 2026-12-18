import os, json, random, subprocess, asyncio, time, glob, math, wave, re
from array import array
import requests
import species
from art import W_, H_, FPS, EMOTIONS, ACTIONS, SETTINGS
from show import Show

MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.8-flash")
PRIVACY = os.environ.get("PRIVACY", "private")
WORK = "work"
os.makedirs(WORK, exist_ok=True)

TOPICS = [
    "telling the truth", "sharing toys with friends", "keeping clean",
    "respecting parents and elders", "helping others", "being brave",
    "being patient", "saying thank you", "working together",
    "saying sorry", "being kind to animals", "tidying up your room",
    "eating healthy food", "going to sleep on time", "not being afraid of the dark",
    "waiting for your turn", "taking care of nature", "forgiving a friend",
    "being honest about a mistake", "making a new friend", "not giving up", "being grateful",
]
VOICE_BY = {
    ("boy", 0): ("ar-EG-ShakirNeural", "+55Hz", "+5%"),
    ("boy", 1): ("ar-SA-HamedNeural", "+70Hz", "+5%"),
    ("boy", 2): ("ar-EG-ShakirNeural", "+85Hz", "+10%"),
    ("girl", 0): ("ar-EG-SalmaNeural", "+45Hz", "+8%"),
    ("girl", 1): ("ar-SA-ZariyahNeural", "+40Hz", "+8%"),
    ("girl", 2): ("ar-EG-SalmaNeural", "+75Hz", "+12%"),
}
FALLBACK_VOICE = ("ar-EG-SalmaNeural", "+45Hz", "+8%")
BAD_VOICES = set()


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stderr[-1500:])
        raise SystemExit("command failed: " + cmd[0])
    return r.stdout


# ---------------------------------------------------------------- story
def pick_cast():
    n = random.choice([2, 3, 3])
    return random.sample(species.ALL, n)


def get_story(kinds):
    topic = random.choice(TOPICS)
    cast_txt = "; ".join(f"c{i} is a {k}" for i, k in enumerate(kinds))
    prompt = (
        "Write a cheerful animated cartoon script in simple, warm Egyptian-friendly Arabic for kids "
        "aged 3 to 6. There is NO narrator: only the animal characters talk to each other. "
        f"Moral theme: {topic}. The cast: {cast_txt}. c0 is the main hero. "
        "Give every character a cute, different Arabic name (not a famous cartoon character) and a gender "
        "(boy or girl). "
        "Rules: gentle, funny and joyful, no violence, no scary scenes, no politics, no brand names. "
        "First write an intro of 2 or 3 lines where the characters greet the viewers, say their names and "
        "tease what the episode is about. Then exactly 10 scenes. Each scene has 4 to 6 short lines of "
        "dialogue, each line 1 or 2 short Arabic sentences. The characters must say what they are doing and "
        "feeling so the story is clear without a narrator, call each other by name, ask each other "
        "questions, and react to each other. Include a small problem in the middle and a happy ending. "
        "The last scene states the moral clearly. Then an outro of 2 or 3 lines: they cheer, say goodbye and "
        "invite the viewers to subscribe to the channel Bampino Kids and wait for the next story. "
        f"Each scene setting is one of {SETTINGS}. "
        f"Each line has an emotion, one of {EMOTIONS}, and an action, one of {ACTIONS} "
        "(use wave for greetings and jump for big excitement, otherwise none). "
        "Return ONLY JSON in this shape: "
        '{"title": "Arabic title", "description": "Arabic description with the moral", '
        '"characters": [{"id": "c0", "name": "Arabic name", "gender": "boy"}], '
        '"intro": [{"who": "c0", "text": "Arabic text", "emotion": "happy", "action": "wave"}], '
        '"scenes": [{"setting": "garden", "lines": [{"who": "c1", "text": "Arabic text", '
        '"emotion": "happy", "action": "none"}]}], '
        '"outro": [{"who": "c0", "text": "Arabic text", "emotion": "happy", "action": "jump"}]}'
    )
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent"
    headers = {"x-goog-api-key": os.environ["GEMINI_API_KEY"]}
    body = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"responseMimeType": "application/json"},
    }
    for _ in range(3):
        r = requests.post(url, headers=headers, json=body, timeout=180)
        if r.ok:
            try:
                parts = r.json()["candidates"][0]["content"]["parts"]
                return json.loads("".join(p.get("text", "") for p in parts))
            except Exception as e:
                print("parse error:", e)
        else:
            print(r.status_code, r.text[:500])
        time.sleep(10)
    raise SystemExit("Story generation failed")


def clean_lines(raw, ids):
    out = []
    for ln in raw or []:
        who = ln.get("who") if ln.get("who") in ids else ids[0]
        text = (ln.get("text") or "").strip()
        if text:
            out.append(dict(
                who=who, text=text,
                emotion=ln.get("emotion") if ln.get("emotion") in EMOTIONS else "happy",
                action=ln.get("action") if ln.get("action") in ACTIONS else "none"))
    return out


def clean_story(story, kinds):
    chars = {c.get("id"): c for c in story.get("characters", []) if isinstance(c, dict)}
    cast, ids = [], []
    for i, kind in enumerate(kinds):
        cid = f"c{i}"
        c = chars.get(cid, {})
        gender = c.get("gender") if c.get("gender") in ("boy", "girl") else random.choice(["boy", "girl"])
        cast.append(dict(id=cid, species=kind, name=c.get("name") or cid, gender=gender))
        ids.append(cid)
    scenes = []
    for sc in story.get("scenes", []):
        lines = clean_lines(sc.get("lines"), ids)
        if lines:
            setting = sc.get("setting") if sc.get("setting") in SETTINGS else random.choice(SETTINGS)
            scenes.append(dict(setting=setting, lines=lines))
    intro = clean_lines(story.get("intro"), ids)
    outro = clean_lines(story.get("outro"), ids)
    return cast, intro, scenes, outro


# ---------------------------------------------------------------- voices
async def _tts(text, voice, pitch, rate, path):
    import edge_tts
    await edge_tts.Communicate(text, voice, rate=rate, pitch=pitch).save(path)


def speak(text, voice_cfg, path):
    cfg = voice_cfg if voice_cfg[0] not in BAD_VOICES else FALLBACK_VOICE
    for attempt in range(2):
        try:
            asyncio.run(_tts(text, cfg[0], cfg[1], cfg[2], path))
            return
        except Exception as e:
            print("edge-tts error:", e)
            time.sleep(2)
    BAD_VOICES.add(cfg[0])
    if cfg != FALLBACK_VOICE:
        try:
            asyncio.run(_tts(text, FALLBACK_VOICE[0], FALLBACK_VOICE[1], FALLBACK_VOICE[2], path))
            return
        except Exception as e:
            print("fallback voice error:", e)
    from gtts import gTTS
    gTTS(text, lang="ar").save(path)


def to_wav(src, dst):
    run(["ffmpeg", "-y", "-i", src, "-ar", "16000", "-ac", "1", "-c:a", "pcm_s16le", dst])


def read_wav(path):
    with wave.open(path) as w:
        raw = w.readframes(w.getnframes())
    a = array("h")
    a.frombytes(raw)
    return a


def envelope(a):
    chunk = 16000 // FPS
    vals = []
    for i in range(0, len(a), chunk):
        seg = a[i:i + chunk]
        if len(seg):
            vals.append(math.sqrt(sum(x * x for x in seg) / len(seg)))
    if not vals:
        return [0.0]
    ref = sorted(vals)[int(len(vals) * 0.9)] or 1.0
    env = [min(1.0, v / ref) for v in vals]
    sm = []
    for i in range(len(env)):
        lo, hi = max(0, i - 1), min(len(env), i + 2)
        sm.append(sum(env[lo:hi]) / (hi - lo))
    return sm


def mouth_of(e):
    return 0 if e < 0.2 else (1 if e < 0.55 else 2)


# ---------------------------------------------------------------- music and sound effects
def add_note(buf, sr, freq, start_s, dur_s, amp):
    start = int(start_s * sr)
    length = min(int(dur_s * sr), len(buf) - start)
    for i in range(max(length, 0)):
        x = i / sr
        buf[start + i] += amp * math.exp(-3.2 * x) * (
            math.sin(2 * math.pi * freq * x) + 0.3 * math.sin(4 * math.pi * freq * x)
            + 0.1 * math.sin(6 * math.pi * freq * x))


def make_music(path, seconds=60, step=0.35):
    sr = 22050
    buf = [0.0] * (int(sr * seconds))
    scale = [261.63, 293.66, 329.63, 392.0, 440.0, 523.25, 587.33, 659.25]
    idx, t, k = 2, 0.0, 0
    while t < seconds - 1:
        idx = max(0, min(len(scale) - 1, idx + random.choice([-2, -1, 1, 2])))
        add_note(buf, sr, scale[idx], t, 1.1, 1.0)
        if k % 4 == 0:
            add_note(buf, sr, scale[0] / 2 if (k // 4) % 2 == 0 else scale[3] / 2, t, 1.8, 0.55)
        t += step
        k += 1
    peak = max(abs(v) for v in buf) or 1.0
    data = array("h", (int(v / peak * 0.8 * 32767) for v in buf))
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(data.tobytes())


def pick_music():
    files = glob.glob("music/*.mp3") + glob.glob("music/*.wav") + glob.glob("music/*.m4a")
    if files:
        return random.choice(files)
    path = f"{WORK}/music.wav"
    make_music(path)
    return path


SR = 16000


def fx_boing():
    n, ph, out = int(0.4 * SR), 0.0, []
    for i in range(n):
        x = i / SR
        f = 260 + 520 * x / 0.4 + 40 * math.sin(x * 60)
        ph += 2 * math.pi * f / SR
        out.append(0.7 * math.sin(ph) * math.exp(-5 * x))
    return out


def fx_pop():
    n, ph, out = int(0.14 * SR), 0.0, []
    for i in range(n):
        x = i / SR
        ph += 2 * math.pi * (1000 - 5000 * x) / SR
        out.append(0.7 * math.sin(ph) * math.exp(-28 * x))
    return out


def fx_ding(freq=1318.0):
    n, out = int(0.7 * SR), []
    for i in range(n):
        x = i / SR
        out.append(0.5 * (math.sin(2 * math.pi * freq * x) + 0.3 * math.sin(4 * math.pi * freq * x))
                   * math.exp(-5 * x))
    return out


def fx_whoosh():
    n, out, lp = int(0.5 * SR), [], 0.0
    for i in range(n):
        x = i / SR
        lp += (random.uniform(-1, 1) - lp) * 0.18
        out.append(0.55 * lp * math.sin(math.pi * x / 0.5) ** 2)
    return out


def write_sfx(events, total, path):
    buf = [0.0] * int(SR * (total + 1))
    lib = {"boing": fx_boing(), "pop": fx_pop(), "ding": fx_ding(), "whoosh": fx_whoosh()}
    for t, kind in events:
        if kind == "cheer":
            for j in range(5):
                wav = fx_ding(880 * (2 ** (j * 2 / 12.0)))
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
    data = array("h", (int(max(-1.0, min(1.0, v)) * 30000) for v in buf))
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(data.tobytes())


# ---------------------------------------------------------------- songs
def pick_song():
    files = []
    for ext in ("mp3", "m4a", "wav", "ogg"):
        files += glob.glob(f"songs/*.{ext}")
    if not files:
        return None
    path = random.choice(files)
    dur = float(run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                     "-of", "csv=p=0", path]).strip())
    lyrics = []
    txt = os.path.splitext(path)[0] + ".txt"
    if os.path.exists(txt):
        with open(txt, encoding="utf-8") as f:
            lyrics = [ln.strip() for ln in f if ln.strip()]
    m = re.search(r"(\d{2,3})\s*bpm", os.path.basename(path), re.I)
    return dict(path=path, dur=min(dur, 60.0), lyrics=lyrics, bpm=int(m.group(1)) if m else 112)


# ---------------------------------------------------------------- build the episode
def build_video(story, kinds, out_path):
    cast, intro, scenes, outro = clean_story(story, kinds)
    voices = {}
    count = {"boy": 0, "girl": 0}
    for c in cast:
        voices[c["id"]] = VOICE_BY[(c["gender"], count[c["gender"]] % 3)]
        count[c["gender"]] += 1
    rnd = random.Random(random.randint(1, 10 ** 6))
    show = Show([dict(id=c["id"], species=c["species"]) for c in cast], rnd)

    timeline, narr, sfx = [], bytearray(), []
    state = dict(cursor=0.0, n=0)

    def add(kind, setting, lines, dur=None, **extra):
        t0 = state["cursor"]
        items = []
        for ln in lines:
            mp3, wav = f"{WORK}/l{state['n']}.mp3", f"{WORK}/l{state['n']}.wav"
            speak(ln["text"], voices[ln["who"]], mp3)
            to_wav(mp3, wav)
            a = read_wav(wav)
            d = len(a) / 16000
            cur = state["cursor"]
            gap = max(0.0, cur - (len(narr) / 2 / 16000))
            narr.extend(b"\x00\x00" * int(16000 * gap))
            narr.extend(a.tobytes())
            items.append(dict(who=ln["who"], start=cur, end=cur + d, env=envelope(a),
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
        sc = dict(kind=kind, setting=setting, t0=t0, t1=state["cursor"], items=items, **extra)
        timeline.append(sc)
        sfx.append((t0, "whoosh"))
        for i in range(len(cast)):
            sfx.append((t0 + 0.18 * i + 0.9, "pop"))
        return sc

    first_setting = random.choice(["garden", "beach", "forest"])
    add("dance", first_setting, intro, dur=7.0, title=story.get("title", ""), bpm=112)
    songs_used = []
    ball_at = min(3, max(0, len(scenes) - 2))
    song_at = min(6, max(0, len(scenes) - 2))
    song = pick_song()
    for si, sc in enumerate(scenes):
        add("story", sc["setting"], sc["lines"])
        if si == ball_at:
            b = add("ball", random.choice(["garden", "beach"]), [], dur=10.0)
            for ht in show.hits(b["t0"], 10.0):
                sfx.append((ht, "pop"))
        if si == song_at:
            if song:
                d = song["dur"]
                s2 = add("dance", random.choice(["garden", "room", "beach"]), [], dur=d,
                         bpm=song["bpm"], lyrics=song["lyrics"])
                songs_used.append((song["path"], s2["t0"], d))
            else:
                beat = f"{WORK}/beat.wav"
                make_music(beat, seconds=16, step=0.27)
                s2 = add("dance", random.choice(["garden", "room", "beach"]), [], dur=15.0, bpm=111)
                songs_used.append((beat, s2["t0"], 15.0))
        print("voices done for scene", si + 1)
    last = add("party", "garden", outro)
    sfx.append((last["t0"] + 0.3, "cheer"))
    total = state["cursor"] + 1.0
    narr.extend(b"\x00\x00" * int(16000 * max(0.0, total - len(narr) / 2 / 16000)))
    with wave.open(f"{WORK}/narration.wav", "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(16000)
        w.writeframes(bytes(narr))
    write_sfx(sfx, total, f"{WORK}/sfx.wav")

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
        if si != last_si:
            show.reset_offsets()
            last_si = si
        sc = timeline[si]
        st = None
        for it in sc["items"]:
            if it["start"] <= t < it["end"]:
                idx = min(int((t - it["start"]) * FPS), len(it["env"]) - 1)
                st = dict(speaker=it["who"], mouth=mouth_of(it["env"][idx]), emotion=it["emotion"],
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
        else:
            lyric = None
            if sc.get("lyrics"):
                lyric = sc["lyrics"][min(len(sc["lyrics"]) - 1, int(ts / ln_ * len(sc["lyrics"])))]
            im = show.dance_frame(si, sc["setting"], t, ts, ln_, st, bpm=sc.get("bpm", 112),
                                  title=sc.get("title"), lyric=lyric)
        enc.stdin.write(im.tobytes())
    enc.stdin.close()
    enc.wait()

    # mix: voices + effects + background music (quiet while a song plays) + songs
    music = pick_music()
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
    run(cmd)
    return total, cast


def upload(story, path):
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload
    creds = Credentials(
        None,
        refresh_token=os.environ["YT_REFRESH_TOKEN"],
        token_uri="https://oauth2.googleapis.com/token",
        client_id=os.environ["YT_CLIENT_ID"],
        client_secret=os.environ["YT_CLIENT_SECRET"],
        scopes=["https://www.googleapis.com/auth/youtube.upload"],
    )
    youtube = build("youtube", "v3", credentials=creds)
    body = {
        "snippet": {
            "title": story["title"][:95],
            "description": story["description"] + "\n\nBampino Kids",
            "tags": ["قصص اطفال", "كرتون اطفال", "Bampino Kids", "كرتون عربي", "اغاني اطفال"],
            "categoryId": "27",
        },
        "status": {"privacyStatus": PRIVACY, "selfDeclaredMadeForKids": True},
    }
    media = MediaFileUpload(path, mimetype="video/mp4", resumable=True)
    resp = youtube.videos().insert(part="snippet,status", body=body, media_body=media).execute()
    print("Uploaded:", resp["id"], "as", PRIVACY)


def main():
    kinds = pick_cast()
    print("Cast:", kinds)
    story = get_story(kinds)
    print("Title:", story["title"])
    total, cast = build_video(story, kinds, "final.mp4")
    print("Video length: %.0f seconds" % total, [c["name"] for c in cast])
    upload(story, "final.mp4")


if __name__ == "__main__":
    main()
