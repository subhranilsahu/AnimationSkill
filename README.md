# AnimationSkill

A Claude Code skill. Give it a story video; it makes a new five-minute hand-drawn 2D film with its own drawings, Hindi voices and English captions. Drawings are moved, turned at joints or replaced, never bent, and a checker proves it on every film.

## Install
```bash
mkdir -p ~/.claude/skills/AnimationSkill && curl -L https://github.com/subhranilsahu/AnimationSkill/archive/refs/heads/main.tar.gz | tar xz --strip-components=1 -C ~/.claude/skills/AnimationSkill
```
```bash
bash ~/.claude/skills/AnimationSkill/scripts/setup.sh
```
Then type `/AnimationSkill` in Claude Code. It asks for the video, then for pictures, sends a five-minute summary, makes any new character with you, and renders.

Needs: Python 3.10+, ffmpeg, a local [VoiceStudio](references/story-sound.md) server for voices and transcripts, and ChatGPT in your own browser for new drawings.

## Inside
- `SKILL.md`: the workflow and the rules
- `library/`: 72 characters and 27 places, scenes and props, ready cut out ([overview](library/characters.jpg))
- `scripts/`: `intake` (study a video), `cast` (characters), `drawings` (layers), `voice`, `sound`, `cel` (animation and render), `check` (quality)
- `examples/demo/`: a small complete film
