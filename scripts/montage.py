"""Montage Short (tips / "what happens if" format): several moments, our own text, red arrows, no streamer face.

Each segment crops a 4:5 window of the source (game only), shows it in the middle of a 1080x1920 frame over a
blurred copy, and gets its own captions and an optional arrow. A title stays on top the whole clip.
Words between *asterisks* turn red. Silent unless the spec gives "voice" and/or "music" (see audio()).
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
Comparisons: "verdict": "same" (green circle with =) or "diff" (red circle with a crossed =) pops in on the seam
between the two panels at "verdict_at" seconds into the segment (default 1).
"cap_fs" makes a segment's "texts" bigger (absolute size, e.g. 180); "cap_y" moves them.
"erase": same boxes as "blur", but filled from the surrounding pixels first (burned-in streamer captions).
"duel": the same stat round over full-screen cinematics, "top" clip first then "bottom" (each number pops in with
its game's clip; "y"/"h" crop trailer letterbox bars; "soften"/"dim" set the blur and darkening).
Stat comparisons (sales, scores): no "head"; each panel gets "big": "*3,790* MDD" (huge, pops in over the clip, top
first) and "logo" (corner); the segment's "heading" ("PRIMER DÍA") sits big in the top band, "vs": true puts a red VS
on the seam; top-level "big_fs" (number size, default 150), "big_gap" (px from the seam to each number, mirrored,
default 230) and "vs_fs".
Per-game headings instead: "top"/"bottom" get "head": {"name": "GTA V", "note": "rompes el vidrio", "mark": "x"}
(mark: check, x, same, diff; optional "logo": a PNG shown on the right of the band); each panel then gets a text band above it; "pop": false skips the pop-in animation.
Title card: {"layout": "intro", "src": ..., "start": ..., "end": ..., "text": "line 1\nline *2*"} (clip blurred behind).
"soften"/"dim" set its blur (default 10) and darkening (-0.2); "fs" makes the title bigger (e.g. 220).
"title" at the top level is optional (kept on top for the whole clip).
"transition": "zoom" at the top level: zoom-punch + flash between segments (the title card flies out into the first one);
a segment with "transition": false gets a plain cut. "eq" on a stack panel (e.g. "gamma=1.5") lifts a dark clip.

Ranking / compilation Shorts ("top 5 fails", "top 5 bugs"): one "fit" segment per moment (the whole 16:9 frame over a
blurred copy) and "source_audio": true at the top level so each clip keeps its own sound.
- Keep every moment whole: set-up, the fail/bug, the reaction. Never start after the thing happened.
- "heading": "*#5*" with "head_big": 250 at the top level: just the number, big and centered above the clip.
- Under the clip either captions or "logo": "gta6.png" (game logo instead of text). Captions, when the streamer talks,
  say exactly what they say, timed with scripts/final_words.py on the render (never from the raw clips).
- "erase" (+ the same "blur" box) wipes burned-in stream captions; "crop": [x, y, w, h] keeps only the game picture of
  a re-edited vertical Short (drops its titles, logos, face cam); "audio": false mutes a clip (someone else's voice).
- "norm": true on each clip levels it on its own, "level": true at the top level evens the whole mix; music as a bed,
  e.g. NCS funk/phonk (what GTA TikToks use), "music": {"src": ..., "start": <the drop>, "lufs": -24}.
- With a "voice" narration and "source_audio", the clips' sound becomes a bed under the voice like the music
  ("source_lufs", default -24; -26 when clips are loud), so the narration stays clear. "eq" on a fit segment
  (e.g. "contrast=1.25:saturation=1.3") lifts a washed-out clip.
- Close comparisons and evolutions with an outro card: {"layout": "intro", "outro": true, "text": "¿CUÁL\\nPREFIERES?",
  "versus": ["GTA IV", "GTA V", "GTA VI"], "logos": [...]} (two or three games) plus a voice line.
"""
import json, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from common import ffprobe, run, tool

W, H = 1080, 1920
FW, FH = 1080, 1350            # foreground 4:5
FY = (H - FH) // 2             # foreground top
INTRO_X = (270, 810)           # title card "versus": centers of the left and right names / logos
INTRO_VS_Y, INTRO_LOGO_Y, INTRO_LOGO_H = 960, 1060, 300
LOGO_Y, LOGO_H = 18, 200       # "window" layout: logo in the top blurred band; "year" goes right under it
# mark drawings, centered on their position: circle, "=", "crossed =", check and x
CIRCLE = "m 58 0 b 90 0 116 26 116 58 b 116 90 90 116 58 116 b 26 116 0 90 0 58 b 0 26 26 0 58 0"
EQUAL = "m 0 0 l 64 0 l 64 16 l 0 16 m 0 32 l 64 32 l 64 48 l 0 48"
SLASH = " m 40 -14 l 54 -10 l 24 62 l 10 58"
CHECK = "m 0 30 l 14 16 l 28 30 l 58 0 l 72 14 l 28 58"
XMARK = "m 0 10 l 10 0 l 30 20 l 50 0 l 60 10 l 40 30 l 60 50 l 50 60 l 30 40 l 10 60 l 0 50 l 20 30"
MARKS = {"same": ("&H00B000&", EQUAL), "diff": ("&H0000E0&", EQUAL + SLASH),
         "check": ("&H00B000&", CHECK), "x": ("&H0000E0&", XMARK)}


def pop(scale=100):
    """ASS tags: grow from nothing, overshoot a little, settle at `scale` %."""
    big = round(scale * 1.15)
    return rf"\fscx0\fscy0\t(0,160,\fscx{big}\fscy{big})\t(160,260,\fscx{scale}\fscy{scale})"


def mark(layer, a, b, x, y, kind, scale=100, animate=True):
    """Two events: a colored circle and a white glyph (check, x, = or crossed =), centered on (x, y)."""
    color, glyph = MARKS[kind]
    tags = pop(scale) if animate else rf"\fscx{scale}\fscy{scale}"
    return [f"Dialogue: {layer},{t(a)},{t(b)},Badge,,0,0,0,,{{\\an5\\pos({x},{y})\\1c{color}{tags}\\p1}}{CIRCLE}{{\\p0}}",
            f"Dialogue: {layer + 1},{t(a)},{t(b)},Badge,,0,0,0,,{{\\an5\\pos({x},{y})\\bord0{tags}\\p1}}{glyph}{{\\p0}}"]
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
    # "erase": boxes filled from their surroundings (delogo), for burned-in text that still shows through a blur
    for bx, by, bw, bh in seg.get("erase", []):
        pre += f"[{label}]delogo=x={int(sw * bx)}:y={int(sh * by)}:w={int(sw * bw)}:h={int(sh * bh)}[{label}];"
    for k, (bx, by, bw, bh) in enumerate(seg.get("blur", [])):
        bw_, bh_ = int(sw * bw) // 2 * 2, int(sh * bh) // 2 * 2
        pre += (f"[{label}]split[{label}s{k}][{label}b{k}];[{label}b{k}]crop={bw_}:{bh_}:{int(sw * bx)}:{int(sh * by)},boxblur=20:2[{label}bb{k}];"
                f"[{label}s{k}][{label}bb{k}]overlay={int(sw * bx)}:{int(sh * by)}[{label}];")
    return pre


def encode(inputs, fg, out, dur, keep_audio=False, speed=1.0, norm=False):
    cmd = [tool("ffmpeg"), "-y", "-v", "error"]
    for src, a, b in inputs:
        cmd += ["-loop", "1", "-i", src] if a is None else ["-ss", str(a), "-t", f"{b - a:.3f}", "-i", src]  # a None: still image
    if keep_audio:   # the clip's own sound (streamer voice, game), slowed with the picture when "speed" is set
        amap = ["-map", "0:a", "-af", "aresample=48000" + (f",atempo={speed}" if speed != 1.0 else "")
                + (",loudnorm=I=-18:TP=-2:LRA=11,aresample=48000" if norm else "")]   # "norm": level each clip on its own
    else:            # silence, so every segment has an audio track and the concat stays in sync
        cmd += ["-f", "lavfi", "-t", f"{dur:.3f}", "-i", "anullsrc=r=48000:cl=stereo"]
        amap = ["-map", f"{len(inputs)}:a"]
    # -t on the output too: overlays fed by a generated background must never run past the segment
    run(cmd + ["-filter_complex", fg, "-map", "[v]"] + amap + ["-t", f"{dur:.3f}",
               "-c:v", "libx264", "-preset", "fast", "-crf", "18", "-c:a", "aac", "-ar", "48000", "-ac", "2", str(out)])


def segment(seg, i, work):
    """Render one segment. Layouts: "window" (4:5 window over blurred copy, default), "fill" (full 9:16 crop),
    "stack" (two sources stacked, e.g. GTA V on top and GTA VI below). Returns (file, seconds, info)."""
    out = work / f"seg{i}.mp4"
    layout = seg.get("layout", "window")
    if layout == "intro":
        # title card: the clip fills the frame, blurred and darkened, with a big title on top (drawn in ass())
        sw, sh = size(seg["src"]); cw, ch, cx, cy = window(seg, sw, sh, W / H, 1.0)
        dur = seg["end"] - seg["start"]
        fg = (f"[0:v]setpts=PTS-STARTPTS,crop={cw}:{ch}:{cx}:{cy},scale={W}:{H},boxblur={seg.get('soften', 10)}:2,"
              f"eq=brightness={seg.get('dim', -0.2)},fps=30,setsar=1[v]")
        inputs = [(seg["src"], seg["start"], seg["end"])]
        # "logos": [left, right] under the two names of "versus"; they fade in and fade out with the title
        logos = seg.get("logos", [])
        xs, lh = (INTRO_X, INTRO_LOGO_H) if len(logos) < 3 else ((190, 540, 890), 210)   # 3 games: IV, V, VI
        lw = 480 if len(logos) < 3 else 320   # wide logos (e.g. Red Dead Redemption 2) shrink to fit, centered in the box
        for k, logo in enumerate(logos):
            inputs.append((logo, None, None))
            fg = fg[:-3] + (f"[i{k}];[{k + 1}:v]scale={lw}:{lh}:force_original_aspect_ratio=decrease,format=rgba,"
                            f"fade=t=in:st=0.1:d=0.25:alpha=1,"
                            + ("" if seg.get("outro") else f"fade=t=out:st={dur - 0.22:.2f}:d=0.22:alpha=1,") + f"null[g{k}];"
                            f"[i{k}][g{k}]overlay={xs[k]}-w/2:{INTRO_LOGO_Y}+({lh}-h)/2:shortest=1[v]")
        encode(inputs, fg, out, dur)
        return out, dur, {"cap_y": H // 2}
    if layout == "duel":
        # one round of a stat comparison over full-screen cinematics: "top" plays first (e.g. a GTA V trailer shot),
        # then "bottom" (GTA VI); each 9:16 crop is blurred a little and darkened so the big numbers read
        da = seg["top"]["end"] - seg["top"]["start"]
        dur = da + seg["bottom"]["end"] - seg["bottom"]["start"]
        parts, fg = [], ""
        for k, key in enumerate(("top", "bottom")):
            s = seg[key]; sw, sh = size(s["src"])
            cw, ch, cx, cy = window(s, sw, sh, W / H, 1.0)   # "y"/"h" skip letterbox bars, "x" picks the subject
            parts.append((s["src"], s["start"], s["end"]))
            fg += (f"[{k}:v]setpts=PTS-STARTPTS,crop={cw}:{ch}:{cx}:{cy},scale={W}:{H},boxblur={seg.get('soften', 2)}:1,"
                   f"eq=brightness={seg.get('dim', -0.12)},fps=30,setsar=1[q{k}];")
        fg += "[q0][q1]concat=n=2:v=1:a=0[v]"
        for k, key in enumerate(("top", "bottom")):   # the playing game's logo, top-left under the heading
            if seg[key].get("logo"):
                n = len(parts); parts.append((seg[key]["logo"], None, None))
                on = f"lt(t,{da:.2f})" if k == 0 else f"gte(t,{da:.2f})"
                fg = fg[:-3] + (f"[w{k}];[{n}:v]scale=340:150:force_original_aspect_ratio=decrease,format=rgba[l{k}];"
                                f"[w{k}][l{k}]overlay=30:290:enable='{on}':shortest=1[v]")
        encode(parts, fg, out, dur)
        return out, dur, {"cap_y": H // 2, "stack": ((300, H // 2), 800), "switch": da}   # heading at y 150
    if layout == "stack":
        heads = "head" in seg["top"] or "head" in seg["bottom"]
        # with per-game headings: a 160 px text band above each panel; otherwise panels touch and labels sit inside
        PH, PY = (760, (160, 1080)) if heads else (800, (170, 970))
        dur = min(seg["top"]["end"] - seg["top"]["start"], seg["bottom"]["end"] - seg["bottom"]["start"])
        parts, fg = [], ""
        for k, key in enumerate(("top", "bottom")):
            s = seg[key]; sw, sh = size(s["src"])
            cw, ch, cx, cy = window(s, sw, sh, W / PH, 1.0)
            parts.append((s["src"], s["start"], s["start"] + dur))
            eq = f"eq={s['eq']}," if s.get("eq") else ""   # e.g. "brightness=0.05:gamma=1.5" to lift a night clip
            fg += f"[{k}:v]setpts=PTS-STARTPTS[p{k}];{blurs(s, sw, sh, f'p{k}')}[p{k}]crop={cw}:{ch}:{cx}:{cy},scale={W}:{PH},{eq}setsar=1[q{k}];"
        fg += (f"color=black:s={W}x{H}:r=30:d={dur:.2f}[bg];[bg][q0]overlay=0:{PY[0]}:shortest=1[t];"
               f"[t][q1]overlay=0:{PY[1]}:shortest=1,fps=30,setsar=1[v]")
        # game logo on the right of each heading band ("head": {"logo": "gta5.png"}), up to 136 px tall and 400 px wide
        # without headings a panel's own "logo" sits in its top-left corner (stat comparisons, see "big")
        for k, key in enumerate(("top", "bottom")):
            logo = seg[key].get("head", {}).get("logo") if heads else seg[key].get("logo")
            if logo:
                n = len(parts); parts.append((logo, None, None))
                box, pos = (("400:136", f"W-w-24:{PY[k] - 160 + 12}+(136-h)/2") if heads
                            else ("340:150", f"24:{PY[k] + 24}"))
                fg = fg[:-3] + (f"[w{k}];[{n}:v]scale={box}:force_original_aspect_ratio=decrease,format=rgba[l{k}];"
                                f"[w{k}][l{k}]overlay={pos}:shortest=1[v]")
        encode(parts, fg, out, dur)
        labels = seg.get("labels") or ["", ""]
        info = {"cap_y": PY[1] - 2, "labels": [(labels[j], PY[j] + 20) for j in (0, 1)]}
        if heads:
            info["bands"] = [PY[0] - 160, PY[1] - 160]
        else:
            info["stack"] = (PY, PH)
        return out, dur, info
    sw, sh = size(seg["src"])
    pre = blurs(seg, sw, sh)
    speed = seg.get("speed", 1.0)   # e.g. 0.65 = slow motion, to keep a short moment on screen while the voice explains it
    pts, dur = f"(PTS-STARTPTS)/{speed}", (seg["end"] - seg["start"]) / speed
    if layout == "fit":
        z = seg.get("zoom", 1.0)   # >1 crops the sides a little to make the picture bigger
        crop = ""
        if seg.get("crop"):        # [x, y, w, h] source fractions: keep only the game picture of a re-edited short
            cx, cy, cw_, ch_ = seg["crop"]
            crop = f"[src]crop={int(sw * cw_) // 2 * 2}:{int(sh * ch_) // 2 * 2}:{int(sw * cx)}:{int(sh * cy)}[src];"
            sw, sh = int(sw * cw_) // 2 * 2, int(sh * ch_) // 2 * 2
        fw, fh = int(W * z) // 2 * 2, int(W * z * sh / sw) // 2 * 2
        if fh > H - 560:           # tall (vertical) source: shrink so the heading and captions still fit
            fh = (H - 560) // 2 * 2; fw = int(fh * sw / sh) // 2 * 2
        oy = (H - fh) // 2
        fg = (f"[0:v]setpts={pts}[src];{pre}{crop}[src]split[a][b];"
              f"[a]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},boxblur=30:3,eq=brightness=-0.3[bg];"
              f"[b]scale={fw}:{fh},crop={min(fw, W)}:{fh}" + (f",eq={seg['eq']}" if seg.get("eq") else "") +
              f"[fg];[bg][fg]overlay=(W-w)/2:{oy},fps=30,setsar=1[v]")
        inputs = [(seg["src"], seg["start"], seg["end"])]
        if seg.get("logo"):   # game logo centered in the blurred band under the clip (instead of captions)
            inputs.append((seg["logo"], None, None))
            lh = min(260, (H - oy - fh) - 120) // 2 * 2
            fg = fg[:-3] + f"[w];[1:v]scale=-2:{lh},format=rgba[lg];[w][lg]overlay=(W-w)/2:{oy + fh + (H - oy - fh - lh) // 2}:shortest=1[v]"
        encode(inputs, fg, out, dur, keep_audio=seg.get("audio", True), speed=speed, norm=seg.get("norm", False))
        return out, dur, {"cap_y": oy + fh + 120, "head_y": oy - 115}
    if layout == "fill":
        cw, ch, cx, cy = window(seg, sw, sh, W / H, 1.0)
        fg = f"[0:v]setpts={pts}[src];{pre}[src]crop={cw}:{ch}:{cx}:{cy},scale={W}:{H},fps=30,setsar=1[v]"
        oy, oh, cap_y = 0, H, 760
    else:
        cw, ch, cx, cy = window(seg, sw, sh, FW / FH, 0.85)
        fg = (f"[0:v]setpts={pts}[src];{pre}[src]split[a][b];"
              f"[a]scale=-2:{H},crop={W}:{H},boxblur=30:3,eq=brightness=-0.15[bg];"
              f"[b]crop={cw}:{ch}:{cx}:{cy},scale={FW}:{FH}{',eq=' + seg['eq'] if seg.get('eq') else ''}[fg];"
              f"[bg][fg]overlay=0:{FY},fps=30,setsar=1[v]")
        oy, oh, cap_y = FY, FH, FY + 330
    inputs = [(seg["src"], seg["start"], seg["end"])]
    if seg.get("logo"):   # game logo centered in the blurred band on top (gta2025 "every GTA" format)
        inputs.append((seg["logo"], None, None))
        fg = fg[:-3] + f"[w];[1:v]scale=-2:{LOGO_H},format=rgba[lg];[w][lg]overlay=(W-w)/2:{LOGO_Y}:shortest=1[v]"
    encode(inputs, fg, out, dur, keep_audio=seg.get("audio", False), speed=speed)
    # map an arrow target from source fractions to output pixels
    to_out = lambda fx, fy: ((fx * sw - cx) / cw * W, oy + (fy * sh - cy) / ch * oh)
    return out, dur, {"cap_y": cap_y, "to_out": to_out}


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
Style: Badge,Arial,20,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,5,0,5,0,0,0,1
Style: Intro,Arial Black,132,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,9,0,5,50,50,0,1
Style: Head,Arial Black,92,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,7,0,5,40,40,0,1
Style: Year,Arial Black,50,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,4,0,8,0,0,0,1
Style: Note,Arial Black,54,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,5,0,7,40,40,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    if spec.get("font"):  # e.g. "Anton" (heavy condensed caps, what most competitors use); drawings keep Arial
        k = spec.get("font_scale", 1.0)   # condensed fonts look small at Arial Black sizes
        hdr = re.sub(r"Arial Black,(\d+)", lambda m: f"{spec['font']},{round(int(m.group(1)) * k)}", hdr)
    ev, off = [], 0.0
    total = sum(d for _, d, _ in segs)
    if spec.get("title"):  # optional: a title kept on top for the whole clip
        ev.append(f"Dialogue: 0,{t(0)},{t(total)},Title,,0,0,0,,{txt(spec['title'])}")
    for seg, (_, dur, info) in zip(spec["segments"], segs):
        if seg.get("layout") == "intro":
            body = "\\N".join(txt(line) for line in seg.get("text", "").split("\n"))
            # with a transition the title flies at the camera and fades as the cut zooms in
            # "outro": true = closing card in the same format; it stays up instead of flying out
            out = rf"\t({int(dur * 1000) - 220},{int(dur * 1000)},\fscx260\fscy260\alpha&HFF&)" if spec.get("transition") and not seg.get("outro") else ""
            vs = seg.get("versus")   # ["GTA V", "GTA VI"]: two names with a red VS between, logos below (see segment())
            y = (INTRO_VS_Y - 330) if vs else H // 2
            fsz = f"\\fs{seg['fs']}" if seg.get("fs") else ""   # "fs": bigger title (absolute size, e.g. 220)
            ev.append(f"Dialogue: 5,{t(off)},{t(off + dur)},Intro,,0,0,0,,{{\\an5\\pos({W // 2},{y}){fsz}{pop()}{out}}}{body}")
            if vs:
                names = (((INTRO_X[0], vs[0]), (W // 2, "*VS*"), (INTRO_X[1], vs[1])) if len(vs) == 2
                         else tuple(zip((190, 540, 890), vs)))   # 3 names: no VS, smaller
                fs = "" if len(vs) == 2 else "\\fs110"
                for x, name in names:
                    ev.append(f"Dialogue: 5,{t(off)},{t(off + dur)},Intro,,0,0,0,,{{\\an5\\pos({x},{INTRO_VS_Y}){fs}{pop()}{out}}}{txt(name)}")
        for j, key in enumerate(("top", "bottom")):
            h = seg[key].get("head") if isinstance(seg.get(key), dict) else None
            if not h or "bands" not in info:
                continue
            yb = info["bands"][j]
            at = off + h.get("at", 0.6 + 0.8 * j)   # top mark pops first, then the bottom one
            if h.get("mark") in MARKS:
                ev += mark(3, at, off + dur, 82, yb + 56, h["mark"], 80, seg.get("pop", True))
            ev.append(f"Dialogue: 1,{t(off)},{t(off + dur)},Label,,0,0,0,,{{\\an7\\pos(150,{yb + 20})}}{txt(h.get('name', ''))}")
            ev.append(f"Dialogue: 1,{t(off)},{t(off + dur)},Note,,0,0,0,,{{\\an7\\pos(40,{yb + 100})}}{txt(h.get('note', ''))}")
        for label, ly in ([] if "bands" in info else info.get("labels", [])):
            if label:
                ev.append(f"Dialogue: 1,{t(off)},{t(off + dur)},Label,,0,0,0,,{{\\pos(40,{ly})}}{txt(label)}")
        if "stack" in info:   # stat comparison: round name big on top, each panel's "big" number pops in over it
            py, ph = info["stack"]
            if seg.get("heading"):
                ev.append(f"Dialogue: 4,{t(off)},{t(off + dur)},Head,,0,0,0,,{{\\an5\\pos({W // 2},{py[0] // 2})"
                          f"\\fs{spec.get('head_big', 130)}\\bord10{pop()}}}{txt(seg['heading'])}")
            for j, key in enumerate(("top", "bottom")):
                if seg[key].get("big"):
                    # mirrored around the seam: the top number sits "big_gap" px above it, the bottom one as far below
                    at = off + seg[key].get("big_at", (0.4 + 1.0 * j) if "switch" not in info
                                            else (0.3 if j == 0 else info["switch"] + 0.3))   # duel: with its clip
                    fs, gap = spec.get("big_fs", 150), spec.get("big_gap", 230)
                    y = py[1] - gap if j == 0 else py[1] + gap
                    first, *rest = seg[key]["big"].split("\n")   # "*235* MILL.\nen total": a smaller line under it
                    ev.append(f"Dialogue: 4,{t(at)},{t(off + dur)},Head,,0,0,0,,{{\\an5\\pos({W // 2},{y})"
                              f"\\fs{fs}\\bord12{pop()}}}{txt(first)}")
                    for r in rest:
                        y += fs * 3 // 4
                        ev.append(f"Dialogue: 4,{t(at)},{t(off + dur)},Head,,0,0,0,,{{\\an5\\pos({W // 2},{y})"
                                  f"\\fs{fs * 55 // 100}\\bord9{pop()}}}{txt(r)}")
            if seg.get("vs"):
                ev.append(f"Dialogue: 5,{t(off)},{t(off + dur)},Head,,0,0,0,,{{\\an5\\pos({W // 2},{py[1]})\\fs{spec.get('vs_fs', 110)}\\bord10}}{txt('*VS*')}")
        if seg.get("heading") and "head_y" in info:   # e.g. "*#1* JUANSGUARNIZO" over a "fit" clip
            hy, fs = info['head_y'], ""
            if spec.get("head_big"):   # big number centered in the band above the clip, e.g. "*#5*"
                hy, fs = (info['head_y'] + 115) // 2, f"\\fs{spec['head_big']}\\bord10"
            ev.append(f"Dialogue: 4,{t(off)},{t(off + dur)},Head,,0,0,0,,{{\\an5\\pos({W // 2},{hy}){fs}{pop()}}}{txt(seg['heading'])}")
        if seg.get("year"):
            ev.append(f"Dialogue: 1,{t(off)},{t(off + dur)},Year,,0,0,0,,{{\\an8\\pos({W // 2},{LOGO_Y + LOGO_H + 2})}}{txt(str(seg['year']))}")
        for a, b, s in seg.get("texts", []):
            cy = seg.get("cap_y", info["cap_y"])  # per-segment override, e.g. to keep the text clear of an arrow
            cx = (W - 190) // 2 if seg.get("verdict") else W // 2  # leave room for the verdict badge on the right
            anim = pop() if spec.get("cap_pop") else ""   # each phrase pops in, like the viral edits
            cfs = f"\\fs{seg['cap_fs']}" if seg.get("cap_fs") else ""   # "cap_fs": bigger captions (absolute size)
            ev.append(f"Dialogue: 1,{t(off + a)},{t(off + min(b, dur))},Cap,,0,0,0,,{{\\pos({cx},{cy}){cfs}{anim}}}{txt(s)}")
        if seg.get("arrow") and "to_out" in info:
            a, b, fx, fy = seg["arrow"]
            x, y = info["to_out"](fx, fy)
            x, y = int(min(max(x, 70), W - 70)), int(y - 30)
            # downward arrow whose tip sits just above the target
            shape = "m -22 -150 l 22 -150 l 22 -70 l 60 -70 l 0 0 l -60 -70 l -22 -70"
            ev.append(f"Dialogue: 2,{t(off + a)},{t(off + min(b, dur))},Arrow,,0,0,0,,{{\\pos({x},{y})\\p1}}{shape}{{\\p0}}")
        if seg.get("verdict") in MARKS:
            x, y = seg.get("verdict_pos", (W - 100, info["cap_y"] if "labels" in info else 330))
            ev += mark(3, off + seg.get("verdict_at", 1.0), off + dur, x, y, seg["verdict"])
        off += dur
    return hdr + "\n".join(ev) + "\n", total


def transition(spec, segs):
    """Zoom-punch cut at every segment boundary: the outgoing clip zooms in, a white flash and a short blur hide the
    cut, the incoming clip starts zoomed and settles. The cut after an intro card hits harder. Lengths stay the same."""
    cuts, off, S = [], 0.0, spec["segments"]
    for i, (_, dur, _) in enumerate(segs[:-1]):
        off += dur
        if S[i + 1].get("transition", True):     # "transition": false on a segment = plain cut into it
            cuts.append((off, 0.45 if S[i].get("layout") == "intro" else 0.25))
    if not cuts:
        return ""
    zoom = "+".join(f"{k}*(between(it,{c - 0.18:.3f},{c:.3f})*pow((it-{c - 0.18:.3f})/0.18,2)"
                    f"+between(it,{c:.3f},{c + 0.3:.3f})*pow(1-(it-{c:.3f})/0.3,2))" for c, k in cuts)
    flash = "+".join(f"0.45*max(0,1-abs(t-{c:.3f})/0.1)" for c, _ in cuts)
    blur = "+".join(f"between(t,{c - 0.07:.3f},{c + 0.1:.3f})" for c, _ in cuts)
    return (f"zoompan=z='1+{zoom}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s={W}x{H}:fps=30,"
            f"setpts=N/30/TB,"   # zoompan's own timestamps collide and the mp4 muxer drops frames (video drifts ahead of audio)
            f"eq=brightness='{flash}':eval=frame,gblur=sigma=10:enable='{blur}',")


def audio(spec, total):
    """Extra ffmpeg inputs and the audio graph ending in [ao].
    "voice": [[at_seconds, "line.wav"], ...] stock-TTS narration lines placed on the timeline.
    "music": {"src": "track.mp3", "start": 44.3, "lufs": -30} a licensed track cut to fit, faded in/out, ducked under
    the voice. Voice and music are leveled separately (voice -14 LUFS, music "lufs", default -30: a bed, well under
    the voice) so the music never gets pushed up in the gaps. Neither given: silent track."""
    voice, music, src = spec.get("voice", []), spec.get("music"), spec.get("source_audio")
    if not voice and not music:
        return [], ("[0:a]loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[ao]" if src else "[0:a]volume=0[ao]")
    ins, parts, n = [], [], 1
    if music:
        ins += ["-ss", str(music.get("start", 0)), "-t", f"{total:.2f}", "-i", music["src"]]
        parts.append(f"[{n}:a]loudnorm=I={music.get('lufs', -30)}:TP=-6:LRA=11,aresample=48000,afade=t=in:d=0.3,"
                     f"afade=t=out:st={total - 1.2:.2f}:d=1.2[m]"); n += 1
    for at, f in voice:
        ins += ["-i", f]
        ms = int(at * 1000)
        parts.append(f"[{n}:a]aresample=48000,aformat=channel_layouts=stereo,adelay={ms}|{ms}[v{n}]"); n += 1
    nv = len(voice)
    lvl = "dynaudnorm=f=400:g=21:p=0.9:m=8," if spec.get("level") else ""   # "level": even out loud and quiet clips
    # with a narration the clips' own sound is a bed under it ("source_lufs", default -24), ducked like the music;
    # without one it is the main track
    bed_src = bool(src and voice)
    speech = [f"[v{k}]" for k in range(n - nv, n)] + (["[0:a]"] if src and not voice else [])
    if speech:
        parts.append("".join(speech) + f"amix=inputs={len(speech)}:normalize=0,{'' if voice else lvl}"
                     f"loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000,apad=whole_dur={total:.2f}[vx]")
    if bed_src:
        parts.append(f"[0:a]{lvl}loudnorm=I={spec.get('source_lufs', -24)}:TP=-4:LRA=11,aresample=48000,"
                     f"apad=whole_dur={total:.2f}[sb]")
    beds = (["[m]"] if music else []) + (["[sb]"] if bed_src else [])
    bed = None
    if len(beds) == 2:
        parts.append("[m][sb]amix=inputs=2:normalize=0[bd]"); bed = "[bd]"
    elif beds:
        bed = beds[0]
    if bed and speech:   # duck the bed (music and/or the clips' sound) while the voice talks
        parts += ["[vx]asplit[va][vs]", f"{bed}[vs]sidechaincompress=threshold=0.02:ratio=6:attack=15:release=350[md]",
                  "[md][va]amix=inputs=2:normalize=0[mx]"]
    last = "[mx]" if bed and speech else (bed or "[vx]")
    parts.append(f"{last}alimiter=limit=0.89,aresample=48000[ao]")
    return ins, ";".join(parts)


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
    fonts = (":fontsdir='" + str(Path(spec["fontsdir"]).resolve()).replace("\\", "/").replace(":", "\\:") + "'") if spec.get("fontsdir") else ""
    vf = (transition(spec, segs) if spec.get("transition") else "") + f"subtitles='{subp}'{fonts}"
    ins, af = audio(spec, total)
    # -reinit_filter 0: segments differ in color tags, and a filter re-init at each cut restarts zoompan's clock,
    # which made the muxer drop frames and the picture run ahead of the sound
    cmd = [tool("ffmpeg"), "-y", "-v", "error", "-reinit_filter", "0", "-i", str(joined)] + ins + [
           "-filter_complex", f"[0:v]{vf}[vo];{af}", "-map", "[vo]", "-map", "[ao]", "-c:v", "libx264", "-preset", "medium",
           "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-t", f"{total:.2f}", str(out)]
    run(cmd)
    print(f"{out}  ({total:.1f} s)")


if __name__ == "__main__":
    main()
