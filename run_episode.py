import os, sys, time
import requests

_orig_post = requests.post


def _post(*args, **kwargs):
    kwargs["timeout"] = 420
    for _ in range(4):
        try:
            return _orig_post(*args, **kwargs)
        except requests.exceptions.RequestException as e:
            print("request error:", repr(e), flush=True)
            time.sleep(15)
    return _orig_post(*args, **kwargs)


requests.post = _post

import episode as ep
import main as mn


def main():
    kinds = ep.pick_cast()
    print("Cast:", kinds)
    story = mn.get_story(kinds)
    print("Title:", story["title"])
    # Production is intentionally 3D-only: if Blender fails, do not fall back
    # to the old 2D renderer or upload a 2D episode.
    renderer = os.environ.get("VIDEO_RENDERER", "blender3d")
    if renderer != "blender3d":
        raise SystemExit("Production upload is restricted to the Blender 3D renderer")
    total, cast = mn.build_video(story, kinds, "final.mp4", renderer=renderer)
    print("Video length: %.0f seconds" % total, [c["name"] for c in cast], flush=True)
    for attempt in range(2):
        try:
            ep.upload(story, "final.mp4")
            return
        except Exception as e:
            content = getattr(e, "content", b"")
            if isinstance(content, bytes):
                content = content.decode("utf-8", "replace")
            status = getattr(getattr(e, "resp", None), "status", "?")
            print("UPLOAD ERROR", status, "->", " ".join(str(content).split())[:700], flush=True)
            if attempt == 0:
                time.sleep(90)
    sys.exit(1)


if __name__ == "__main__":
    main()
