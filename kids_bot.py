import os, json, random, subprocess, asyncio, urllib.parse, time, glob, math, wave
from array import array
import requests
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.8-flash")
PRIVACY = os.environ.get("PRIVACY", "private")
W = "work"
FPS = 25
os.makedirs(W, exist_ok=True)

HERO_LOOK = ("Bampino, a cute small white rabbit with big round brown eyes, "
             "long ears with pink inside, wearing a small round blue vest, fluffy round tail")
TOPICS = [
    "telling the truth", "sharing toys with friends", "keeping clean",
    "respecting parents and elders", "helping others", "being brave",
    "being patient", "saying thank you", "working together",
    "saying sorry", "being kind to animals", "tidying up your room",
]
STYLE = ("cute colorful children's book illustration, flat cartoon style, "
         "soft pastel colors, friendly characters, bright and happy, no text, ")


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stderr[-1500:])
        raise SystemExit("command failed: " + cmd[0])
    return r.stdout


def get_story():
    topic = random.choice(TOPICS)
    prompt = (
        "Write a children's story in simple, warm Arabic for ages 3 to 6. "
        f"Moral theme: {topic}. The main character is always Bampino the little rabbit, "
        "with one or two animal friends. "
        "Rules: gentle and friendly, no violence, no scary scenes, no politics, no brand names. "
        "Exactly 14 scenes. Each scene narration is 3 short Arabic sentences. "
        "The story has a beginning, a small problem, and a happy ending. "
        "The last scene states the moral clearly. "
        "In each image_prompt describe only the action and the setting in English, "
        "and write the main character simply as Bampino. "
        "Return ONLY JSON in this shape: "
        '{"title": "Arabic title", "description": "Arabic description with the moral", '
        '"friends_look": "English description of how the friends look", '
        '"scenes": [{"narration": "Arabic text", "image_prompt": "English description of the scene"}]}'
    )
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent"
    headers = {"x-goog-api-key": os.environ["GEMINI_API_KEY"]}
    body = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"responseMimeType": "application/json"},
    }
    for _ in range(3):
        r = requests.post(url, headers=headers, json=body, timeout=120)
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


def make_image(prompt, base, seed):
    q = urllib.parse.quote(STYLE + prompt)
    url = f"https://image.pollinations.ai/prompt/{q}?width=1280&height=720&nologo=true&seed={seed}"
    exts = {"image/jpeg": "jpg", "image/png": "png", "image/webp": "webp"}
    for _ in range(3):
        try:
            r = requests.get(url, timeout=120)
            ctype = r.headers.get("content-type", "").split(";")[0]
            if r.ok and ctype.startswith("image"):
                path = f"{base}.{exts.get(ctype, 'jpg')}"
                with open(path, "wb") as f:
                    f.write(r.content)
                return path
        except Exception as e:
            print("image error:", e)
        time.sleep(8)
    print("Image failed, using a plain color background")
    path = f"{base}.png"
    run(["ffmpeg", "-y", "-f", "lavfi", "-i", "color=c=0xFFD166:s=1280x720",
         "-frames:v", "1", path])
    return path


def make_audio(text, path):
    try:
        import edge_tts

        async def go():
            await edge_tts.Communicate(text, "ar-EG-SalmaNeural", rate="-10%").save(path)

        asyncio.run(go())
    except Exception as e:
        print("edge-tts failed, using gTTS:", e)
        from gtts import gTTS
        gTTS(text, lang="ar").save(path)


def duration(path):
    out = run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
               "-of", "csv=p=0", path])
    return float(out.strip())


def add_note(buf, sr, freq, start_s, dur_s, amp):
    start = int(start_s * sr)
    length = min(int(dur_s * sr), len(buf) - start)
    for i in range(max(length, 0)):
        x = i / sr
        v = math.exp(-3.0 * x) * (math.sin(2 * math.pi * freq * x)
                                  + 0.3 * math.sin(4 * math.pi * freq * x)
                                  + 0.1 * math.sin(6 * math.pi * freq * x))
        buf[start + i] += amp * v


def make_music(path, seconds=90):
    sr = 22050
    buf = [0.0] * (sr * seconds)
    scale = [261.63, 293.66, 329.63, 392.0, 440.0, 523.25, 587.33]
    idx, t, k = 2, 0.0, 0
    while t < seconds - 2:
        idx = max(0, min(len(scale) - 1, idx + random.choice([-2, -1, 0, 1, 2])))
        add_note(buf, sr, scale[idx], t, 1.4, 1.0)
        if k % 4 == 0:
            add_note(buf, sr, scale[0] / 2, t, 2.4, 0.5)
        t += 0.6
        k += 1
    peak = max(abs(v) for v in buf) or 1.0
    data = array("h", (int(v / peak * 0.8 * 32767) for v in buf))
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(data.tobytes())


def make_clip(img, aud, out, i):
    d = duration(aud) + 0.7
    frames = int(d * FPS) + 1
    center = "x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
    if i % 2 == 0:
        z = "z='min(zoom+0.0007,1.25)'"
    else:
        z = "z='if(eq(on,0),1.25,max(zoom-0.0007,1.0))'"
    vf = f"scale=3200:1800,zoompan={z}:{center}:d={frames}:s=1280x720:fps={FPS},format=yuv420p"
    run(["ffmpeg", "-y", "-i", img, "-i", aud, "-t", f"{d:.2f}", "-vf", vf,
         "-af", "apad", "-c:v", "libx264", "-preset", "veryfast",
         "-c:a", "aac", "-ar", "44100", "-ac", "2", "-r", str(FPS), out])


def add_music(video, out):
    files = glob.glob("music/*.mp3") + glob.glob("music/*.wav")
    if files:
        music = random.choice(files)
    else:
        music = f"{W}/music.wav"
        make_music(music)
    run(["ffmpeg", "-y", "-i", video, "-stream_loop", "-1", "-i", music,
         "-filter_complex",
         "[1:a]volume=0.12[m];[0:a][m]amix=inputs=2:duration=first:normalize=0[a]",
         "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-shortest", out])


def main():
    story = get_story()
    print("Title:", story["title"])
    friends = story.get("friends_look", "")
    seed = random.randint(1, 99999)
    names = []
    for i, s in enumerate(story["scenes"]):
        aud, clip = f"{W}/s{i}.mp3", f"c{i}.mp4"
        img = make_image(f"{HERO_LOOK}. Friends: {friends}. {s['image_prompt']}",
                         f"{W}/s{i}", seed)
        make_audio(s["narration"], aud)
        make_clip(img, aud, f"{W}/{clip}", i)
        names.append(clip)
        print("scene", i + 1, "done")
    with open(f"{W}/list.txt", "w") as f:
        for n in names:
            f.write(f"file '{n}'\n")
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", f"{W}/list.txt",
         "-c", "copy", f"{W}/story.mp4"])
    add_music(f"{W}/story.mp4", "final.mp4")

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
            "tags": ["قصص اطفال", "قصص قبل النوم", "Bampino kids"],
            "categoryId": "27",
        },
        "status": {"privacyStatus": PRIVACY, "selfDeclaredMadeForKids": True},
    }
    media = MediaFileUpload("final.mp4", mimetype="video/mp4", resumable=True)
    resp = youtube.videos().insert(part="snippet,status", body=body, media_body=media).execute()
    print("Uploaded:", resp["id"], "as", PRIVACY)


main()
