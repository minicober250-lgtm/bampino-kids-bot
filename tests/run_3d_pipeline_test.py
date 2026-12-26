import os
import sys

# Running this file as "python tests/run_3d_pipeline_test.py" puts tests/
# rather than the repository root on sys.path. The production modules live
# one directory above, so add that directory explicitly before importing main.
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import main as mn

kinds = ["fox", "panda", "duck"]
story = {
    "title": "مغامرة الزهرة الملونة",
    "description": "يتعلم الأصدقاء التعاون ومساعدة بعضهم.",
    "characters": [
        {"id": "c0", "name": "فلفول", "gender": "boy"},
        {"id": "c1", "name": "لولو", "gender": "girl"},
        {"id": "c2", "name": "بطبوط", "gender": "boy"},
    ],
    "intro": [
        {"who": "c0", "text": "أهلاً يا أصدقاء! أنا فلفول.", "emotion": "happy", "action": "wave"},
        {"who": "c1", "text": "وأنا لولو! تعالوا نكتشف الحديقة.", "emotion": "happy", "action": "wave"},
    ],
    "scenes": [
        {"setting": "garden", "mood": "day", "lines": [
            {"who": "c0", "text": "يا لولو، شايفة الزهرة الجميلة دي؟", "emotion": "happy", "action": "none"},
            {"who": "c1", "text": "أيوه! محتاجة شوية مية.", "emotion": "happy", "action": "none"},
        ]},
        {"setting": "forest", "mood": "rain", "lines": [
            {"who": "c2", "text": "أنا جبت المية! يلا نساعدها سوا.", "emotion": "happy", "action": "jump"},
            {"who": "c0", "text": "لما نتعاون، كل حاجة تبقى أسهل!", "emotion": "happy", "action": "jump"},
        ]},
    ],
    "outro": [
        {"who": "c1", "text": "اتعلمنا إن التعاون بيخلينا أقوى.", "emotion": "happy", "action": "none"},
        {"who": "c2", "text": "باي يا أصدقاء! نشوفكم في مغامرة جديدة.", "emotion": "happy", "action": "wave"},
    ],
}

os.makedirs("work", exist_ok=True)
# Keep CI integration runs fast while exercising the same Blender scene/timeline pipeline.
os.environ.setdefault("BAMPINO_3D_RENDER_FPS", "4")
os.environ.setdefault("BAMPINO_3D_RENDER_WIDTH", "320")
os.environ.setdefault("BAMPINO_3D_RENDER_HEIGHT", "180")
duration, cast = mn.build_video(story, kinds, "work/pipeline-3d-test.mp4", renderer="blender3d")
if not os.path.isfile("work/pipeline-3d-test.mp4") or os.path.getsize("work/pipeline-3d-test.mp4") < 10000:
    raise SystemExit("3D pipeline did not produce a valid video")
print("3D pipeline test complete:", round(duration, 1), "seconds")
print("Cast:", [c["name"] + " (" + c["species"] + ")" for c in cast])
