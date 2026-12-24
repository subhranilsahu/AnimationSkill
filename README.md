# PastelAnime

A Claude Code skill. Give it a story video; it makes a new hand-drawn 2D film, about 8 minutes or as long as the story needs, with its own drawings, Hindi voices and English captions. Drawings are moved, turned at joints or replaced, never bent, and a checker proves it on every film.

## Install
```bash
mkdir -p ~/.claude/skills/PastelAnime && curl -L https://github.com/subhranilsahu/AnimationSkill/archive/refs/heads/main.tar.gz | tar xz --strip-components=1 -C ~/.claude/skills/PastelAnime
```
```bash
bash ~/.claude/skills/PastelAnime/scripts/setup.sh
```
Then type `/PastelAnime` in Claude Code. It asks for the video, uses the saved characters, asks before it makes a new one, sends a scene-by-scene summary with the length, and renders.

Needs: Python 3.10+, ffmpeg, a local [VoiceStudio](references/story-sound.md) server for voices and transcripts, and ChatGPT in your own browser for new drawings.

## Inside
- `SKILL.md`: the workflow and the rules
- `library/`: the saved characters, ready cut out, and one theme picture ([overview](library/characters.jpg))
- `scripts/`: `intake` (study a video), `cast` (characters), `drawings` (layers), `voice`, `sound`, `cel` (animation and render), `check` (quality)
- `examples/demo/`: a small complete film
