# Bampino Kids — 3D preview

This repository's current episode generator is a 2D Pillow-based renderer. The separate
**3D preview** workflow is an isolated proof of concept: it renders two simple 3D
cartoon characters in Blender, generates two Egyptian Arabic character voices with
the free `edge-tts` Python package, and combines the video and dialogue with FFmpeg.

## Run the 3D preview

1. Open the repository's **Actions** tab.
2. Select **3D preview**.
3. Click **Run workflow** and wait for the job to finish.
4. Download the `bampino-3d-preview` artifact from the completed run.

This preview does not change the existing production workflow, does not upload to
YouTube, and does not require the Gemini or YouTube secrets. It needs network access
for installing packages and requesting the two Edge TTS voices. Edge TTS is a
network service and is not an offline voice engine.

## Important limitations

- This is a short technical preview, not yet the full story generator.
- The characters are procedural 3D prototypes, not finished custom production rigs.
- Mouth movement is a timed prototype, not phoneme-accurate lip sync.
- GitHub-hosted runners use CPU rendering here; full-length 3D episodes may be slow
  and can exceed the workflow time limit.
- The original 2D workflow remains unchanged until the 3D preview is tested and the
  production design is agreed.

The next step after a successful preview is to connect generated character dialogue,
per-character voice assignment, and scene data to the 3D renderer, then benchmark
render time before replacing any existing workflow.
