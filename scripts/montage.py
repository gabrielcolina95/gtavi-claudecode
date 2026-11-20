"""Montage Short (tips / "what happens if" format): several moments, our own text, red arrows, no streamer face.

Each segment crops a 4:5 window of the source (game only), shows it in the middle of a 1080x1920 frame over a
blurred copy, and gets its own captions and an optional arrow. A title stays on top the whole clip.
Words between *asterisks* turn red. Audio is muted by default (add a licensed sound in the app when uploading).

usage: python montage.py spec.json out.mp4

spec.json:
{"title": "esto pasa si *encestas* en gta 6", "audio": "mute" | "keep",
 "segments": [{"src": "video.mp4", "start": 186, "end": 198.5,
               "x": 0.62, "y": 0.15, "h": 0.85,            # crop window, fractions of the source (width follows 4:5)
               "texts": [[0, 4.5, "cada canasta que metes"], [4.5, 12.5, "te da *+2%* de enfoque"]],
               "arrow": [5, 12.5, 0.80, 0.90],              # t0, t1 (segment time), target x, y (source fractions)
               "blur": [[0.89, 0.46, 0.11, 0.12]]}]}        # boxes to blur (stream overlays), source fractions
"""
import json, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from common import ffprobe, run, tool

W, H = 1080, 1920
FW, FH = 1080, 1350            # foreground 4:5
FY = (H - FH) // 2             # foreground top
EMOJI = re.compile("[\U0001F000-\U0001FAFF☀-➿⬀-⯿️‍]")


def t(s):
    h, r = divmod(max(s, 0), 3600); m, sec = divmod(r, 60)
    return f"{int(h)}:{int(m):02d}:{sec:05.2f}"


def txt(s):
    s = EMOJI.sub("", s).replace("{", "(").replace("}", ")")
    return re.sub(r"\*(.+?)\*", r"{\\c&H0000FF&}\1{\\c&HFFFFFF&}", s)


def segment(seg, i, work):
    p = ffprobe(seg["src"]); v = next(s for s in p["streams"] if s.get("codec_type") == "video")
    sw, sh = int(v["width"]), int(v["height"])
    ch = int(sh * seg.get("h", 0.85)) // 2 * 2
    cw = int(ch * FW / FH) // 2 * 2
    cx = min(int(sw * seg["x"]), sw - cw) // 2 * 2
    cy = min(int(sh * seg.get("y", 0.15)), sh - ch) // 2 * 2
    pre = ""
    for k, (bx, by, bw, bh) in enumerate(seg.get("blur", [])):
        bw_, bh_ = int(sw * bw) // 2 * 2, int(sh * bh) // 2 * 2
        pre += (f"[src]split[s{k}][b{k}];[b{k}]crop={bw_}:{bh_}:{int(sw * bx)}:{int(sh * by)},boxblur=20:2[bb{k}];"
                f"[s{k}][bb{k}]overlay={int(sw * bx)}:{int(sh * by)}[src];")
    fg = (f"[0:v]setpts=PTS-STARTPTS[src];{pre}[src]split[a][b];"
          f"[a]scale=-2:{H},crop={W}:{H},boxblur=30:3,eq=brightness=-0.15[bg];"
          f"[b]crop={cw}:{ch}:{cx}:{cy},scale={FW}:{FH}[fg];[bg][fg]overlay=0:{FY},fps=30,setsar=1[v]")
    out = work / f"seg{i}.mp4"
    run([tool("ffmpeg"), "-y", "-v", "error", "-ss", str(seg["start"]), "-to", str(seg["end"]), "-i", seg["src"],
         "-filter_complex", fg, "-map", "[v]", "-map", "0:a?", "-c:v", "libx264", "-preset", "fast", "-crf", "18",
         "-c:a", "aac", "-ar", "48000", "-ac", "2", str(out)])
    # map an arrow target from source fractions to output pixels
    to_out = lambda fx, fy: ((fx * sw - cx) / cw * FW, FY + (fy * sh - cy) / ch * FH)
    return out, seg["end"] - seg["start"], to_out


def ass(spec, segs):
    hdr = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Title,Arial Black,72,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,7,0,8,60,60,110,1
Style: Cap,Arial Black,78,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,7,0,5,60,60,0,1
Style: Arrow,Arial,20,&H000000FF,&H000000FF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,4,0,7,0,0,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    ev, off = [], 0.0
    total = sum(d for _, d, _ in segs)
    ev.append(f"Dialogue: 0,{t(0)},{t(total)},Title,,0,0,0,,{txt(spec['title'])}")
    for seg, (_, dur, to_out) in zip(spec["segments"], segs):
        for a, b, s in seg.get("texts", []):
            ev.append(f"Dialogue: 1,{t(off + a)},{t(off + min(b, dur))},Cap,,0,0,0,,{{\\pos({W // 2},{FY + 330})}}{txt(s)}")
        if seg.get("arrow"):
            a, b, fx, fy = seg["arrow"]
            x, y = to_out(fx, fy)
            x, y = int(min(max(x, 70), W - 70)), int(y - 30)
            # downward arrow whose tip sits just above the target
            shape = "m -22 -150 l 22 -150 l 22 -70 l 60 -70 l 0 0 l -60 -70 l -22 -70"
            ev.append(f"Dialogue: 2,{t(off + a)},{t(off + min(b, dur))},Arrow,,0,0,0,,{{\\pos({x},{y})\\p1}}{shape}{{\\p0}}")
        off += dur
    return hdr + "\n".join(ev) + "\n", total


def main():
    spec_path, out = Path(sys.argv[1]), Path(sys.argv[2])
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    work = out.parent / (out.stem + "_work"); work.mkdir(parents=True, exist_ok=True)
    segs = [segment(s, i, work) for i, s in enumerate(spec["segments"])]
    lst = work / "list.txt"
    lst.write_text("".join(f"file '{p.resolve().as_posix()}'\n" for p, _, _ in segs), encoding="utf-8")
    joined = work / "joined.mp4"
    run([tool("ffmpeg"), "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(joined)])
    a, total = ass(spec, segs)
    sub = work / "text.ass"; sub.write_text(a, encoding="utf-8")
    subp = str(sub.resolve()).replace("\\", "/").replace(":", "\\:")
    audio = ["-map", "0:a", "-c:a", "aac", "-b:a", "192k"] if spec.get("audio") == "keep" else \
            ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-map", "1:a", "-shortest", "-c:a", "aac"]
    cmd = [tool("ffmpeg"), "-y", "-v", "error", "-i", str(joined)]
    if spec.get("audio") != "keep":
        cmd += audio[:4]; audio = audio[4:]
    cmd += ["-vf", f"subtitles='{subp}'", "-map", "0:v", *audio, "-c:v", "libx264", "-preset", "medium", "-crf", "18",
            "-pix_fmt", "yuv420p", "-t", f"{total:.2f}", str(out)]
    run(cmd)
    print(f"{out}  ({total:.1f} s)")


if __name__ == "__main__":
    main()
