import os, json, random, subprocess, asyncio, time, glob, math, wave
from array import array
import requests
from art import Stage, W_, H_, FPS, SPECIES, SETTINGS, EMOTIONS, ACTIONS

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
]

VOICES = {
    "bampino": ("ar-EG-ShakirNeural", "+55Hz", "+5%"),
    "friend1": ("ar-EG-SalmaNeural", "+45Hz", "+8%"),
    "friend2": ("ar-SA-HamedNeural", "+70Hz", "+5%"),
}


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stderr[-1500:])
        raise SystemExit("command failed: " + cmd[0])
    return r.stdout


def get_story():
    topic = random.choice(TOPICS)
    prompt = (
        "Write a cheerful animated cartoon script in simple, warm Egyptian-friendly Arabic for kids "
        "aged 3 to 6. There is NO narrator: only the animal characters talk to each other. "
        f"Moral theme: {topic}. The main character is always Bampino, a little rabbit (who = bampino). "
        f"He has a friend (who = friend1) of species one of {SPECIES}, and optionally a second friend "
        "(who = friend2) of a different species. "
        "Rules: gentle, funny and joyful, no violence, no scary scenes, no politics, no brand names. "
        "Exactly 12 scenes. Each scene has 4 to 6 short lines of dialogue. Each line is 1 or 2 short Arabic "
        "sentences. The characters must say what they are doing and feeling so the story is clear "
        "without a narrator, call each other by name, ask each other questions, and react to each other. "
        "Include a small problem in the middle and a happy ending. The last scene states the moral clearly "
        "and ends with everyone celebrating. "
        f"Each scene setting is one of {SETTINGS}. "
        f"Each line has an emotion, one of {EMOTIONS}, and an action, one of {ACTIONS} "
        "(use wave for greetings and jump for big excitement, otherwise none). "
        "Return ONLY JSON in this shape: "
        '{"title": "Arabic title", "description": "Arabic description with the moral", '
        '"friend1": "bear", "friend2": "cat or none", '
        '"scenes": [{"setting": "garden", "lines": [{"who": "bampino or friend1 or friend2", '
        '"text": "Arabic text", "emotion": "happy", "action": "none"}]}]}'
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


def clean_story(story):
    f1 = story.get("friend1") if story.get("friend1") in SPECIES else "bear"
    f2 = story.get("friend2") if story.get("friend2") in SPECIES and story.get("friend2") != f1 else None
    cast = [dict(id="bampino", species="rabbit"), dict(id="friend1", species=f1)]
    if f2:
        cast.append(dict(id="friend2", species=f2))
    ids = {c["id"] for c in cast}
    scenes = []
    for sc in story["scenes"]:
        lines = []
        for ln in sc.get("lines", []):
            who = ln.get("who") if ln.get("who") in ids else "bampino"
            text = (ln.get("text") or "").strip()
            if text:
                lines.append(dict(who=who, text=text,
                                  emotion=ln.get("emotion") if ln.get("emotion") in EMOTIONS else "happy",
                                  action=ln.get("action") if ln.get("action") in ACTIONS else "none"))
        if lines:
            setting = sc.get("setting") if sc.get("setting") in SETTINGS else random.choice(SETTINGS)
            scenes.append(dict(setting=setting, lines=lines))
    return cast, scenes


async def _tts(text, voice, pitch, rate, path):
    import edge_tts
    await edge_tts.Communicate(text, voice, rate=rate, pitch=pitch).save(path)


def speak(text, who, path):
    voice, pitch, rate = VOICES[who]
    for _ in range(3):
        try:
            asyncio.run(_tts(text, voice, pitch, rate, path))
            return
        except Exception as e:
            print("edge-tts error:", e)
            time.sleep(2)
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


# ---------------------------------------------------------------- music
def add_note(buf, sr, freq, start_s, dur_s, amp):
    start = int(start_s * sr)
    length = min(int(dur_s * sr), len(buf) - start)
    for i in range(max(length, 0)):
        x = i / sr
        buf[start + i] += amp * math.exp(-3.2 * x) * (
            math.sin(2 * math.pi * freq * x) + 0.3 * math.sin(4 * math.pi * freq * x)
            + 0.1 * math.sin(6 * math.pi * freq * x))


def make_music(path, seconds=60):
    sr = 22050
    buf = [0.0] * (sr * seconds)
    scale = [261.63, 293.66, 329.63, 392.0, 440.0, 523.25, 587.33, 659.25]
    idx, t, k = 2, 0.0, 0
    while t < seconds - 2:
        idx = max(0, min(len(scale) - 1, idx + random.choice([-2, -1, 1, 2])))
        add_note(buf, sr, scale[idx], t, 1.1, 1.0)
        if k % 4 == 0:
            add_note(buf, sr, scale[0] / 2 if (k // 4) % 2 == 0 else scale[3] / 2, t, 1.8, 0.55)
        t += 0.35
        k += 1
    peak = max(abs(v) for v in buf) or 1.0
    data = array("h", (int(v / peak * 0.8 * 32767) for v in buf))
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(data.tobytes())


def pick_music():
    files = glob.glob("music/*.mp3") + glob.glob("music/*.wav")
    if files:
        return random.choice(files)
    path = f"{WORK}/music.wav"
    make_music(path)
    return path


# ---------------------------------------------------------------- build the video
def build_video(story, out_path):
    cast, scenes = clean_story(story)
    rnd = random.Random(random.randint(1, 10 ** 6))
    stage = Stage(cast, rnd)

    timeline = []
    narr = bytearray()
    cursor = 0.0
    n = 0
    for si, sc in enumerate(scenes):
        t0 = cursor
        items = []
        for ln in sc["lines"]:
            mp3, wav = f"{WORK}/l{n}.mp3", f"{WORK}/l{n}.wav"
            speak(ln["text"], ln["who"], mp3)
            to_wav(mp3, wav)
            a = read_wav(wav)
            dur = len(a) / 16000
            gap = max(0.0, cursor - (len(narr) / 2 / 16000))
            narr += b"\x00\x00" * int(16000 * gap)
            narr += a.tobytes()
            items.append(dict(who=ln["who"], start=cursor, end=cursor + dur, env=envelope(a),
                              emotion=ln["emotion"], action=ln["action"]))
            cursor += dur + 0.25
            n += 1
        cursor += 0.6
        timeline.append(dict(setting=sc["setting"], t0=t0, t1=cursor, items=items,
                             party=(si == len(scenes) - 1)))
        print("voices done for scene", si + 1)
    total = cursor + 1.0
    narr += b"\x00\x00" * int(16000 * max(0.0, total - len(narr) / 2 / 16000))
    with wave.open(f"{WORK}/narration.wav", "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(16000)
        w.writeframes(bytes(narr))

    enc = subprocess.Popen(
        ["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W_}x{H_}", "-r", str(FPS),
         "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-pix_fmt", "yuv420p",
         f"{WORK}/silent.mp4"], stdin=subprocess.PIPE, stderr=subprocess.DEVNULL)
    nframes = int(total * FPS)
    si = 0
    last_si = -1
    for f in range(nframes):
        t = f / FPS
        while si < len(timeline) - 1 and t >= timeline[si]["t1"]:
            si += 1
        if si != last_si:
            stage.reset_offsets()
            last_si = si
        sc = timeline[si]
        st = None
        for it in sc["items"]:
            if it["start"] <= t < it["end"]:
                idx = min(int((t - it["start"]) * FPS), len(it["env"]) - 1)
                st = dict(speaker=it["who"], mouth=mouth_of(it["env"][idx]), emotion=it["emotion"],
                          action=it["action"], t_in=t - it["start"])
                break
        im = stage.frame(si, sc["setting"], t, t - sc["t0"], sc["t1"] - sc["t0"], st, sc["party"])
        enc.stdin.write(im.tobytes())
    enc.stdin.close()
    enc.wait()

    music = pick_music()
    run(["ffmpeg", "-y", "-i", f"{WORK}/silent.mp4", "-i", f"{WORK}/narration.wav",
         "-stream_loop", "-1", "-i", music, "-filter_complex",
         "[1:a]volume=1.6[v];[2:a]volume=0.10[m];[v][m]amix=inputs=2:duration=first:normalize=0[a]",
         "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k",
         "-shortest", out_path])
    return total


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
            "description": story["description"] + "\n\nBampino kids",
            "tags": ["قصص اطفال", "كرتون اطفال", "Bampino kids", "كرتون عربي"],
            "categoryId": "27",
        },
        "status": {"privacyStatus": PRIVACY, "selfDeclaredMadeForKids": True},
    }
    media = MediaFileUpload(path, mimetype="video/mp4", resumable=True)
    resp = youtube.videos().insert(part="snippet,status", body=body, media_body=media).execute()
    print("Uploaded:", resp["id"], "as", PRIVACY)


def main():
    story = get_story()
    print("Title:", story["title"])
    total = build_video(story, "final.mp4")
    print("Video length: %.0f seconds" % total)
    upload(story, "final.mp4")


if __name__ == "__main__":
    main()
