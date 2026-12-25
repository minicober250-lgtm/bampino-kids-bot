# Bampino Kids — 3D preview

This repository already generates dialogue-only Egyptian-Arabic stories with a
changing cast, assigns a voice to each character, creates a separate audio file for
each spoken line, and tracks the speaking character and mouth animation timing.
The current production renderer is 2D (Pillow). The separate **3D preview** workflow
is an isolated proof of concept: it renders two procedural 3D cartoon characters in
Blender, generates two Egyptian Arabic character voices with the free `edge-tts`
package, and combines the video and dialogue with FFmpeg.

## Run the 3D preview

1. Open the repository's **Actions** tab.
2. Select **3D preview**.
3. Click **Run workflow** and wait for the job to finish.
4. Download the `bampino-3d-preview` artifact from the completed run.

The workflow checks Python syntax, verifies that both voice files were created,
checks the rendered video stream with FFprobe, and verifies the final MP4 before
uploading it as an artifact.

This preview does not change the existing production workflow, does not upload to
YouTube, and does not require the Gemini or YouTube secrets. It needs network access
for installing packages and requesting the two Edge TTS voices. Edge TTS is a
network service and is not an offline voice engine.

## Important limitations

- This is a short technical preview, not yet the full story generator.
- The preview currently uses two fixed characters and a sample dialogue, rather
  than the story and cast generated for each episode.
- The characters are procedural 3D prototypes, not finished custom production rigs.
- Mouth movement is a timed prototype, not phoneme-accurate lip sync.
- GitHub-hosted runners use CPU rendering here; full-length 3D episodes may be slow
  and can exceed the workflow time limit.
- The original 2D workflow remains unchanged until the 3D preview is tested and the
  production design is agreed.

## Planned integration

The next implementation stage is to pass the existing episode data into Blender
instead of using the fixed sample. The integration needs to preserve the generated
character IDs, species, names, and genders; use the existing per-character voice
assignment; create a timed speaking track for every dialogue line; and drive each
3D character's mouth and gestures from that track. Scene settings and moods should
also come from the generated episode. The old 2D workflow must remain available as
a fallback until a complete 3D episode has rendered and passed review.
