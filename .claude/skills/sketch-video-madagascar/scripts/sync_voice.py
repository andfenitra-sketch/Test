#!/usr/bin/env python3
"""Lay cloned-voice TTS lines onto a generated video, phrase by phrase, in lip sync.

Runs inside the Higgsfield sandbox (faster-whisper, numpy, ffmpeg available).

Inputs
  --vocals   vocals stem of the generated video (from separate_stems), or the video itself
  --tts      one WAV per script line, in order (tts/0.wav tts/1.wav ...)
  --script   script_manifest.json  {"blocks":[{"vo_line": "..."}, ...]}  (same order as --tts)
  --out      output mono WAV (48 kHz) holding only the placed voice
  --duration video duration in seconds

How it works
  1. Whisper (word timestamps) on the video vocals and on every TTS line.
  2. Both word lists are aligned to the authored script tokens (difflib), so a
     mis-heard word ("ébous" for "zébus") still gets a time from its neighbours.
  3. Each script line is cut into phrases at punctuation (, : ; . … ! ?).
     For each phrase: the TTS segment = its first..last word in the TTS take;
     the video window = its first word in the video .. the next phrase's start.
  4. Each TTS phrase is placed at its window start, sped up only if needed
     (factor clamped to 1.0..MAX_TEMPO, never slowed), never overlapping the
     previous phrase.
Prints a placement table; check the "tempo" column (values at the clamp mean the
TTS reads slower than the lips — acceptable up to the clamp).
"""
import argparse, json, re, subprocess, unicodedata, difflib
import numpy as np

SR = 48000
MAX_TEMPO = 1.35
PUNCT = re.compile(r"[,:;.!?…]+$")


def norm(w):
    w = unicodedata.normalize("NFD", w.lower())
    w = "".join(c for c in w if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9%]", "", w)


def tokens_with_breaks(line):
    """Script tokens (normalized) and indices after which a phrase ends."""
    toks, breaks = [], []
    for raw in line.replace("’", "'").split():
        for part in re.split(r"(?<=')", raw):  # j'avais -> j' avais
            n = norm(part)
            if n:
                toks.append(n)
        if PUNCT.search(raw) and toks:
            breaks.append(len(toks) - 1)
    if not breaks or breaks[-1] != len(toks) - 1:
        breaks.append(len(toks) - 1)
    return toks, breaks


def whisper_words(model, path):
    segs, _ = model.transcribe(path, language="fr", word_timestamps=True, vad_filter=False)
    out = []
    for s in segs:
        for w in s.words:
            for part in re.split(r"(?<=')", w.word.strip()):
                n = norm(part)
                if n:
                    out.append((n, w.start, w.end))
    return out


def align(script_toks, heard):
    """Map each script token -> (start, end) using fuzzy sequence alignment."""
    times = [None] * len(script_toks)
    sm = difflib.SequenceMatcher(None, script_toks, [h[0] for h in heard], autojunk=False)
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal" or (tag == "replace" and (i2 - i1) == (j2 - j1)):
            for k in range(i2 - i1):
                times[i1 + k] = (heard[j1 + k][1], heard[j1 + k][2])
        elif tag == "replace" and j2 > j1:  # spread the heard span over the script span
            s, e = heard[j1][1], heard[j2 - 1][2]
            n = i2 - i1
            for k in range(n):
                times[i1 + k] = (s + (e - s) * k / n, s + (e - s) * (k + 1) / n)
    # interpolate gaps
    known = [i for i, t in enumerate(times) if t]
    if not known:
        raise SystemExit("alignment failed: no word matched")
    for i, t in enumerate(times):
        if t is None:
            prev = max([k for k in known if k < i], default=None)
            nxt = min([k for k in known if k > i], default=None)
            if prev is None:
                times[i] = (times[nxt][0], times[nxt][0])
            elif nxt is None:
                times[i] = (times[prev][1], times[prev][1])
            else:
                a, b = times[prev][1], times[nxt][0]
                f = (i - prev) / (nxt - prev)
                times[i] = (a + (b - a) * f, a + (b - a) * f)
    return times


TRIM = ("silenceremove=start_periods=1:start_threshold=-42dB,areverse,"
        "silenceremove=start_periods=1:start_threshold=-42dB,areverse")


def ff(args_in, af, data=None):
    raw = subprocess.run(["ffmpeg", "-v", "error", *args_in, "-af", af, "-ac", "1", "-ar", str(SR),
                          "-f", "f32le", "-"], input=data, capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32)


def load(path, a, b):
    """Phrase a..b of a TTS take, with its edge silences removed (Whisper word ends run long).
    Falls back to the untrimmed cut when trimming eats the phrase (short or quiet words like « toi »)."""
    raw = ff(["-i", path], f"atrim={max(a,0):.3f}:{b:.3f},asetpts=N/SR/TB")
    cut = ff(["-i", path], f"atrim={max(a,0):.3f}:{b:.3f},asetpts=N/SR/TB,{TRIM}")
    return cut if len(cut) >= 0.4 * len(raw) else raw


def speed(x, tempo):
    if tempo <= 1.0001 or len(x) == 0:
        return x
    return ff(["-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-"], f"atempo={tempo:.4f}", x.tobytes())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--vocals", required=True)
    ap.add_argument("--tts", nargs="+", required=True)
    ap.add_argument("--script", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--duration", type=float, required=True)
    ap.add_argument("--model", default="medium")
    args = ap.parse_args()

    lines = [b["vo_line"] for b in json.load(open(args.script))["blocks"]]
    if len(lines) != len(args.tts):
        raise SystemExit(f"{len(lines)} script lines but {len(args.tts)} TTS files")

    from faster_whisper import WhisperModel
    model = WhisperModel(args.model, device="cpu", compute_type="int8")

    # whole-script alignment against the video
    all_toks, line_ranges, phrase_ends = [], [], []
    for line in lines:
        t, br = tokens_with_breaks(line)
        line_ranges.append((len(all_toks), len(all_toks) + len(t)))
        phrase_ends.append([len(all_toks) + b for b in br])
        all_toks += t
    vid_times = align(all_toks, whisper_words(model, args.vocals))

    phrases = []  # (tts_idx, tts_a, tts_b, win_start, win_end)
    for li, line in enumerate(lines):
        lo, hi = line_ranges[li]
        ltoks = all_toks[lo:hi]
        tts_times = align(ltoks, whisper_words(model, args.tts[li]))
        start = lo
        for end in phrase_ends[li]:
            a = tts_times[start - lo][0] - 0.04
            b = tts_times[end - lo][1] + 0.06
            phrases.append([li, a, b, vid_times[start][0], None, " ".join(all_toks[start:end + 1])])
            start = end + 1
    for k, p in enumerate(phrases):
        nxt = phrases[k + 1][3] if k + 1 < len(phrases) else args.duration
        p[4] = max(nxt - 0.05, p[3] + 0.2)

    out = np.zeros(int(SR * (args.duration + 0.5)), np.float32)
    prev_end = 0.0
    print(f"{'line':>4} {'start':>6} {'end':>6} {'win_end':>7} {'tempo':>5}  phrase")
    for k, (li, a, b, ws, we, text) in enumerate(phrases):
        st = max(ws, prev_end + 0.04)
        x = load(args.tts[li], a, b)
        dur = len(x) / SR
        last = k == len(phrases) - 1
        cap = 1.5 if last else MAX_TEMPO  # the last words must not be cut by the video end
        room = (args.duration - 0.08 - st) if last else (we - st)
        tempo = min(max(dur / max(room, 0.05), 1.0), cap)
        x = speed(x, tempo)
        i = int(st * SR)
        n = min(len(x), len(out) - i)
        if n > 0:
            out[i:i + n] += x[:n]
        prev_end = st + len(x) / SR
        print(f"{li:>4} {st:6.2f} {prev_end:6.2f} {we:7.2f} {tempo:5.2f}  {text}")
    out = out[: int(SR * args.duration)]
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-",
                    "-af", "loudnorm=I=-16:TP=-1.5:LRA=11", "-ar", str(SR), args.out],
                   input=out.tobytes(), check=True)
    if prev_end > args.duration + 0.05:
        print(f"WARNING: voice runs {prev_end - args.duration:.2f}s past the video end")


if __name__ == "__main__":
    main()
