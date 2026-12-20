import sys, time
import episode as ep
import main as mn


def main():
    kinds = ep.pick_cast()
    print("Cast:", kinds)
    story = mn.get_story(kinds)
    print("Title:", story["title"])
    total, cast = mn.build_video(story, kinds, "final.mp4")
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
