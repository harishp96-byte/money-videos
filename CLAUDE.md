# Working notes

- Before writing video code, reuse what is already here (`pipeline/`, `assets/`) or an existing GitHub
  project with a suitable licence. This saves Claude usage.
- Talking reel template: `pipeline/reels/baarish_boy.py`.
- 3D character work: `.claude/skills/3d-animator` (MIT, from github.com/studioigor/3d-animator-skill).
- Use short, simple English with the owner; he works from a phone and tablet.

# Added skills (16 Dec 2026)
- `.claude/skills/`: ffmpeg-skill (cuts, captions, 9:16, loudness), shorts (long video to shorts), ghost-editor (talking-head reels), hyperframes-* (HTML to video), kinetic-typography, audiogram, youtube-intro-outro, threejs-*.
- Heavy rendering still runs on GitHub Actions only.
- hyperframes-hyperframes sends a usage note and reads a sign-in file. Run `npx hyperframes telemetry disable` and say no to it.
- ghost-editor's `zernio` skill posts to social media. Never post without the owner's yes.
- Village videos: start with `.claude/skills/village-camera` (camera moves, stills to film).
- Voice cloning (18 Dec 2026): `.claude/skills/voxcpm-voice-cloning` (VoxCPM2, Apache-2.0). Needs a GPU, so use Colab. Hindi yes, Tamil no. Pin torch 2.8. Real audio test still pending.
