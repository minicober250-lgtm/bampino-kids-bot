import os, json, random, subprocess, asyncio, urllib.parse, time
import requests
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.8-flash")
PRIVACY = os.environ.get("PRIVACY", "private")
W = "work"
os.makedirs(W, exist_ok=True)

TOPICS = [
    "telling the truth", "sharing toys with friends", "keeping clean",
    "respecting parents and elders", "helping others", "being brave",
    "being patient", "saying thank you", "working together",
    "saying sorry", "being kind to animals", "tidying up your room",
]
HEROES = [
    "a little rabbit named Bampino", "a small bear named Dubdoub",
    "a cheerful kitten named Mimi", "a curious little elephant named Fifi",
    "a friendly puppy named Rex",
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
            "no brand names. Exactly 14 scenes. Each scene narration is 3 short Arabic "
        "sentences. The last scene states the moral clearly. "
        "Write a short children's story in simple, warm Arabic for ages 3 to 6. "
        f"Moral theme: {topic}. Main character: {hero}, plus one or two friends. "
        "Rules: gentle and friendly, no violence, no scary scenes, no politics, "
        "no brand names. Exactly 6 scenes. Each scene narration is 2 short Arabic "
        "sentences. The last scene states the moral clearly. "
        "Return ONLY JSON in this shape: "
        '{"title": "Arabic title", "description": "Arabic description with the moral", '
        '"characters_look": "English description of how the characters look, to keep them consistent", '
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


def make_image(prompt, path, seed):
    q = urllib.parse.quote(STYLE + prompt)
    url = f"https://image.pollinations.ai/prompt/{q}?width=1280&height=720&nologo=true&seed={seed}"
    for _ in range(3):
        try:
            r = requests.get(url, timeout=120)
            if r.ok and r.headers.get("content-type", "").startswith("image"):
                with open(path, "wb") as f:
                    f.write(r.content)
                return
        except Exception as e:
            print("image error:", e)
        time.sleep(8)
    print("Image failed, using a plain color background")
    run(["ffmpeg", "-y", "-f", "lavfi", "-i", "color=c=0xFFD166:s=1280x720",
         "-frames:v", "1", path])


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


def main():
    story = get_story()
    print("Title:", story["title"])
    look = story.get("characters_look", "")
    seed = random.randint(1, 99999)
    names = []
    for i, s in enumerate(story["scenes"]):
        img, aud, clip = f"{W}/s{i}.jpg", f"{W}/s{i}.mp3", f"c{i}.mp4"
        make_image(f"{look}. {s['image_prompt']}", img, seed)
        make_audio(s["narration"], aud)
        d = duration(aud) + 0.7
        run(["ffmpeg", "-y", "-loop", "1", "-framerate", "25", "-i", img, "-i", aud,
             "-t", f"{d:.2f}", "-vf", "scale=1280:720,format=yuv420p", "-af", "apad",
             "-c:v", "libx264", "-c:a", "aac", "-ar", "44100", "-ac", "2",
             f"{W}/{clip}"])
        names.append(clip)
    with open(f"{W}/list.txt", "w") as f:
        for n in names:
            f.write(f"file '{n}'\n")
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", f"{W}/list.txt",
         "-c", "copy", "final.mp4"])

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
