"""Cut each scene to its narration slot, join, add the voice. Usage: python3 edit.py desktop|mobile"""
import subprocess, sys
from pathlib import Path

MODE = sys.argv[1]
RAW = Path(f"/home/claude/demo/raw/{MODE}")
OUT = Path("/home/claude/demo/out"); OUT.mkdir(exist_ok=True)
SLOTS = [("s1_hero", 0, 3.2), ("s2_add", 3.2, 12.5), ("s3_journey", 12.5, 24.3), ("s4_incident", 24.3, 34.1),
         ("s5_fix", 34.1, 42.5), ("s6_status", 42.5, 47.7), ("s7_outro", 47.7, 53.7)]
W, H = (1280, 720) if MODE == "desktop" else (540, 960)


def dur(f):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(f)]))


parts = []
for name, a, b in SLOTS:
    f = RAW / f"{name}.webm"
    t0 = float((RAW / f"{name}.t0").read_text())
    have, want = dur(f) - t0 - 0.15, b - a
    speed = max(1.0, have / want)
    seg = OUT / f"{MODE}_{name}.mp4"
    vf = f"setpts=PTS/{speed:.4f},fps=30,scale={W}:{H}:flags=lanczos,tpad=stop_mode=clone:stop_duration=2,trim=duration={want:.3f},setsar=1"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t0:.3f}", "-i", str(f), "-vf", vf, "-an",
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-pix_fmt", "yuv420p", str(seg)], check=True)
    parts.append(seg)
    print(f"{name}: {have:.1f}s -> {want:.1f}s (x{speed:.2f})")

lst = OUT / f"{MODE}.txt"
lst.write_text("".join(f"file '{p}'\n" for p in parts))
final = OUT / f"oncontrol-demo-{MODE}.mp4"
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-i", "/home/claude/demo/voice.mp3",
                "-filter_complex", "[1:a]apad=pad_dur=1.2,afade=t=out:st=52.9:d=0.8[a];[0:v]fade=t=in:st=0:d=0.3,fade=t=out:st=53.2:d=0.5[v]",
                "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-preset", "veryfast", "-crf", "24", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-b:a", "96k", "-movflags", "+faststart", "-shortest", str(final)], check=True)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", "26", "-i", str(final), "-frames:v", "1", "-q:v", "4", str(OUT / f"poster-{MODE}.jpg")], check=True)
print(final, f"{final.stat().st_size / 1e6:.1f} MB", f"{dur(final):.1f}s")
