"""Montage Short (tips / "what happens if" format): several moments, our own text, red arrows, no streamer face.

Each segment crops a 4:5 window of the source (game only), shows it in the middle of a 1080x1920 frame over a
blurred copy, and gets its own captions and an optional arrow. A title stays on top the whole clip.
Words between *asterisks* turn red. Output is silent on purpose (add a licensed sound in the app when uploading).
Layouts per segment: "window" (default, 4:5 window over a blurred copy), "fill" (full-screen 9:16 crop: use with clean
sources), "stack" (two sources, e.g. GTA V on top and GTA VI below, with "top"/"bottom" sub-specs and "labels").

usage: python montage.py spec.json out.mp4

spec.json:
{"title": "esto pasa si *encestas* en gta 6",
 "segments": [{"layout": "stack", "labels": ["gta 5", "gta 6"], "texts": [[0, 6, "robar un coche"]],
               "top": {"src": "gta5.mp4", "start": 10, "end": 16}, "bottom": {"src": "gta6.mp4", "start": 300, "end": 306}},
              {"src": "video.mp4", "start": 186, "end": 198.5,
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


def size(src):
    v = next(s for s in ffprobe(src)["streams"] if s.get("codec_type") == "video")
    return int(v["width"]), int(v["height"])


def window(seg, sw, sh, aspect, h_default):
    """Crop window (cw, ch, cx, cy) of a given aspect (w/h) inside the source."""
    ch = int(sh * seg.get("h", h_default)) // 2 * 2
    cw = int(ch * aspect) // 2 * 2
    if cw > sw:
        cw = sw // 2 * 2; ch = int(cw / aspect) // 2 * 2
    cx = max(0, min(int(sw * seg.get("x", 0.5) - (cw / 2 if "x" not in seg else 0)), sw - cw)) // 2 * 2
    cy = max(0, min(int(sh * seg.get("y", (1 - ch / sh) / 2)), sh - ch)) // 2 * 2
    return cw, ch, cx, cy


def blurs(seg, sw, sh, label="src"):
    pre = ""
    for k, (bx, by, bw, bh) in enumerate(seg.get("blur", [])):
        bw_, bh_ = int(sw * bw) // 2 * 2, int(sh * bh) // 2 * 2
        pre += (f"[{label}]split[{label}s{k}][{label}b{k}];[{label}b{k}]crop={bw_}:{bh_}:{int(sw * bx)}:{int(sh * by)},boxblur=20:2[{label}bb{k}];"
                f"[{label}s{k}][{label}bb{k}]overlay={int(sw * bx)}:{int(sh * by)}[{label}];")
    return pre


def encode(inputs, fg, out, dur):
    cmd = [tool("ffmpeg"), "-y", "-v", "error"]
    for src, a, b in inputs:
        cmd += ["-ss", str(a), "-t", f"{b - a:.3f}", "-i", src]
    # -t on the output too: overlays fed by a generated background must never run past the segment
    run(cmd + ["-filter_complex", fg, "-map", "[v]", "-an", "-t", f"{dur:.3f}",
               "-c:v", "libx264", "-preset", "fast", "-crf", "18", str(out)])


def segment(seg, i, work):
    """Render one segment. Layouts: "window" (4:5 window over blurred copy, default), "fill" (full 9:16 crop),
    "stack" (two sources stacked, e.g. GTA V on top and GTA VI below). Returns (file, seconds, info)."""
    out = work / f"seg{i}.mp4"
    layout = seg.get("layout", "window")
    if layout == "stack":
        PH, PY = 800, (170, 970)                   # panel height and tops
        dur = min(seg["top"]["end"] - seg["top"]["start"], seg["bottom"]["end"] - seg["bottom"]["start"])
        parts, fg = [], ""
        for k, key in enumerate(("top", "bottom")):
            s = seg[key]; sw, sh = size(s["src"])
            cw, ch, cx, cy = window(s, sw, sh, W / PH, 1.0)
            parts.append((s["src"], s["start"], s["start"] + dur))
            fg += f"[{k}:v]setpts=PTS-STARTPTS[p{k}];{blurs(s, sw, sh, f'p{k}')}[p{k}]crop={cw}:{ch}:{cx}:{cy},scale={W}:{PH},setsar=1[q{k}];"
        fg += (f"color=black:s={W}x{H}:r=30:d={dur:.2f}[bg];[bg][q0]overlay=0:{PY[0]}:shortest=1[t];"
               f"[t][q1]overlay=0:{PY[1]}:shortest=1,fps=30,setsar=1[v]")
        encode(parts, fg, out, dur)
        labels = seg.get("labels") or ["", ""]
        return out, dur, {"cap_y": PY[1] - 2, "labels": [(labels[j], PY[j] + 20) for j in (0, 1)]}
    sw, sh = size(seg["src"])
    pre = blurs(seg, sw, sh)
    if layout == "fill":
        cw, ch, cx, cy = window(seg, sw, sh, W / H, 1.0)
        fg = f"[0:v]setpts=PTS-STARTPTS[src];{pre}[src]crop={cw}:{ch}:{cx}:{cy},scale={W}:{H},fps=30,setsar=1[v]"
        oy, oh, cap_y = 0, H, 760
    else:
        cw, ch, cx, cy = window(seg, sw, sh, FW / FH, 0.85)
        fg = (f"[0:v]setpts=PTS-STARTPTS[src];{pre}[src]split[a][b];"
              f"[a]scale=-2:{H},crop={W}:{H},boxblur=30:3,eq=brightness=-0.15[bg];"
              f"[b]crop={cw}:{ch}:{cx}:{cy},scale={FW}:{FH}[fg];[bg][fg]overlay=0:{FY},fps=30,setsar=1[v]")
        oy, oh, cap_y = FY, FH, FY + 330
    encode([(seg["src"], seg["start"], seg["end"])], fg, out, seg["end"] - seg["start"])
    # map an arrow target from source fractions to output pixels
    to_out = lambda fx, fy: ((fx * sw - cx) / cw * W, oy + (fy * sh - cy) / ch * oh)
    return out, seg["end"] - seg["start"], {"cap_y": cap_y, "to_out": to_out}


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
Style: Label,Arial Black,64,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,6,0,7,40,40,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    ev, off = [], 0.0
    total = sum(d for _, d, _ in segs)
    ev.append(f"Dialogue: 0,{t(0)},{t(total)},Title,,0,0,0,,{txt(spec['title'])}")
    for seg, (_, dur, info) in zip(spec["segments"], segs):
        for label, ly in info.get("labels", []):
            if label:
                ev.append(f"Dialogue: 1,{t(off)},{t(off + dur)},Label,,0,0,0,,{{\\pos(40,{ly})}}{txt(label)}")
        for a, b, s in seg.get("texts", []):
            cy = seg.get("cap_y", info["cap_y"])  # per-segment override, e.g. to keep the text clear of an arrow
            ev.append(f"Dialogue: 1,{t(off + a)},{t(off + min(b, dur))},Cap,,0,0,0,,{{\\pos({W // 2},{cy})}}{txt(s)}")
        if seg.get("arrow") and "to_out" in info:
            a, b, fx, fy = seg["arrow"]
            x, y = info["to_out"](fx, fy)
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
    # always silent: a licensed sound is added in the app when uploading
    cmd = [tool("ffmpeg"), "-y", "-v", "error", "-i", str(joined), "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo",
           "-vf", f"subtitles='{subp}'", "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "medium", "-crf", "18",
           "-pix_fmt", "yuv420p", "-c:a", "aac", "-t", f"{total:.2f}", str(out)]
    run(cmd)
    print(f"{out}  ({total:.1f} s)")


if __name__ == "__main__":
    main()
