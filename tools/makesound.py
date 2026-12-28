#!/usr/bin/env python3
"""Make sound for the Mindset's Custom Sound Processor (CSP).

  makesound.py tone A4 -o a4.wav            one note
  makesound.py sfx laser --play             a built-in effect (sfx --list)
  makesound.py song tune.txt -o tune.com    a multi-voice song
  makesound.py song tune.mid -o tune.com    ... or a MIDI file
  makesound.py pcm voice.wav -o voice.com   digitized sound (See-Through mode)

The -o extension picks the output: .wav is a preview, .com runs on the Mindset,
.h and .asm are tables of register updates for C and assembly. --play previews on this computer.
Stereo needs the optional Stereo Sound Module, a second sound chip on the right.
"""
import argparse
import math
import os
import random
import shutil
import struct
import subprocess
import tempfile
import wave

import midi
from mindset import FRAME_HZ, Com, ToolError, c_array, c_name, run

RATE = 44100
# The chip's firmware steps every voice once per loop, and envelopes, ramps and
# AM/FM once per 32 loops. The Developers Guide rounds these: it gives mode 1 a
# divisor of 6.5536 (80 cycles), which would play about 22 cents flat.
LOOP_HZ = {1: 800000 / 81, 2: 800000 / 98, 3: 800000 / 80}
DIVISOR = {mode: 65536 / hz for mode, hz in LOOP_HZ.items()}
VOICES = {1: 4, 2: 3, 3: 6}
BIOS_MODE = {1: 1, 2: 2, 3: 4}             # BL for INT EEh / AH=24h
FREQ_AT = [2, 4, 6, 8, 14, 16]             # table byte of each voice's frequency
FREQ_BIT = [2, 3, 4, 5, 10, 11]            # its bit in the update mask
SINE = [round(127 * math.sin(2 * math.pi * i / 256)) for i in range(256)]
RAMP = [i - 128 for i in range(256)]
# Voices take turns on one DAC, for unequal times (firmware cycles per loop), so
# some are louder than others.
SHARE = {1: [c / 81 for c in (16, 27, 15, 23)], 2: [c / 98 for c in (24, 17, 55)],
         3: [c / 80 for c in (8, 14, 12, 12, 12, 22)]}
BALANCE = {mode: [min(SHARE[mode]) / share for share in SHARE[mode]] for mode in (1, 2)}
# Update-mask bit of each table byte. The Developers Guide prints bit 14 for byte 21,
# but BIOS v1.7 copies it with bit 13.
BYTE_BIT = [0, 1, 2, 2, 3, 3, 4, 4, 5, 5, 6, 7, 8, 9, 10, 10, 11, 11, 12, 12, 13, 13,
            14, 14, 15, 15]
SEMITONE = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


class Sound:
    """A CSP mode plus timed register writes: [(frame, update mask, 26 bytes)].

    right holds the same for the Stereo Sound Module, or None without stereo."""

    def __init__(self, mode, events, frames, right=None):
        self.mode, self.events, self.frames, self.right = mode, events, frames, right

    def on(self, side):
        """Move a mono sound to 'left', 'right' or 'both'."""
        if side == "left":
            return self
        return Sound(self.mode, self.events if side == "both" else [], self.frames, self.events)


def count_for(hz, mode):
    """Frequency in Hz -> the CSP's 16-bit frequency count."""
    count = round(hz * DIVISOR[mode])
    if not 0 <= count <= 0x7FFF:
        raise ToolError(f"{hz:.0f} Hz is out of range; mode {mode} reaches "
                        f"{0x7FFF / DIVISOR[mode]:.0f} Hz")
    return count


def pitch(text):
    """'A4', 'C#5', 'Bb3' or a number of Hz -> Hz."""
    try:
        hz = float(text)
        if not math.isfinite(hz):
            raise ToolError(f"bad pitch {text!r}")
        return hz
    except ValueError:
        pass
    try:
        semi = SEMITONE[text[0].upper()]
        rest = text[1:]
        if rest[0] in "#b":
            semi += 1 if rest[0] == "#" else -1
            rest = rest[1:]
        return 440 * 2 ** ((semi - 9) / 12 + int(rest) - 4)
    except (KeyError, IndexError, ValueError):
        raise ToolError(f"bad note {text!r}; write C4, F#5, Bb3 or a frequency in Hz") from None


# ---------------------------------------------------------------- effects

def regs(mode, voice=1, hz=0, vol=0, attack=0, decay=0, am=0, fm=0, ramp=0,
         noise=0, sine_mask=0xFF):
    """Build a 26-byte table with one voice set. Noise and sine_mask need mode 2."""
    r, v = bytearray(26), voice - 1
    struct.pack_into("<H", r, FREQ_AT[v], count_for(hz, mode))
    r[10 + v] = vol
    if attack or decay:
        r[0] |= 1 << (2 * v)
        r[14 + 2 * v], r[15 + 2 * v] = attack, decay
    if am:
        r[1] |= 1 << v
        r[14 + 2 * v] = am
    if fm:
        r[1] |= 0x10 << v
        r[22 + 2 * v] = fm
    if ramp:
        r[1] |= 0x40 << v
        struct.pack_into("<h", r, 22 + 2 * v, ramp)
    if mode == 2:
        r[20] = r[21] = 0xFF
        r[8 + v], r[20 + v] = noise, sine_mask
    return bytes(r)


def effect(frames, *steps):
    """Rewrite only what changes: every register written makes a small click."""
    events, before = [], None
    for frame, kw in steps:
        table = regs(2, **kw)
        mask = 0xFFFF if before is None else table[0] & 1    # bit 0 restarts the envelope
        for i, bit in enumerate(BYTE_BIT):
            if before is not None and table[i] != before[i]:
                mask |= 1 << bit
        events.append((frame, mask, table))
        before = table
    return Sound(2, events, frames)


SFX = {
    "laser": ("falling zap", lambda: effect(
        22, (0, dict(hz=2400, vol=230, decay=4, attack=30, ramp=-260)))),
    "explosion": ("noise burst with a long tail", lambda: effect(
        100, (0, dict(hz=90, vol=200, attack=60, decay=1, noise=0x0F)))),
    "coin": ("two-note pickup", lambda: effect(
        40, (0, dict(hz=988, vol=200)), (5, dict(hz=1319, vol=220, attack=36, decay=2)))),
    "powerup": ("rising arpeggio", lambda: effect(
        42, *[(i * 6, dict(hz=h, vol=200, sine_mask=0x7F))
              for i, h in enumerate((262, 330, 392, 523, 659, 784))])),
    "siren": ("wailing up and down", lambda: effect(
        150, *[(i * 25, dict(hz=600 if i % 2 == 0 else 1000, vol=190,
                             ramp=25 if i % 2 == 0 else -25)) for i in range(6)])),
    "engine": ("low rumble", lambda: effect(
        120, (0, dict(hz=55, vol=220, fm=12, sine_mask=0x3F, noise=0x01)))),
    "hit": ("short thud", lambda: effect(
        16, (0, dict(hz=140, vol=240, attack=15, decay=6, ramp=-15, noise=0x03)))),
    "warble": ("tremolo alert", lambda: effect(90, (0, dict(hz=880, am=6)))),
}


def tone(hz, seconds, vol):
    frames = max(1, round(seconds * FRAME_HZ))
    return Sound(1, [(0, 0xFFFF, regs(1, hz=hz, vol=vol))], frames)


# ---------------------------------------------------------------- songs

def parse_song(text):
    """See README.md for the format. Returns a Sound."""
    tempo, mode, volume, stereo = 120.0, 1, 200, False
    decay, tracks = {}, {}
    for num, line in enumerate(text.splitlines(), 1):
        line = line.split(";")[0].strip()
        if not line:
            continue
        try:
            if ":" in line.split()[0]:
                head, body = line.split(":", 1)
                tracks.setdefault(int(head), []).extend(
                    (tok, num) for tok in body.split() if tok != "|")
                continue
            key, *args = line.split()
            if key == "tempo":
                tempo = float(args[0])
            elif key == "mode":
                mode = int(args[0])
            elif key == "volume":
                volume = int(args[0])
            elif key == "stereo":
                stereo = True
            elif key == "decay":
                decay[int(args[0])] = float(args[1])
            else:
                raise ToolError(f"line {num}: unknown setting {key!r}")
        except (ValueError, IndexError):
            raise ToolError(f"line {num}: cannot read {line!r}") from None
    if mode not in (1, 2, 3):
        raise ToolError("songs use mode 1 (4 voices), mode 2 (3 voices) or mode 3 (6 voices)")
    if not 0 < tempo < 1000 or not 0 <= volume <= 255:
        raise ToolError("tempo must be 1-999 and volume 0-255")
    if not tracks:
        raise ToolError("the song has no notes")

    notes, end = [], 0
    limit = VOICES[mode] * (2 if stereo else 1)
    for voice, tokens in sorted(tracks.items()):
        if not 1 <= voice <= limit:
            raise ToolError(f"mode {mode} has voices 1-{limit}{' in stereo' * stereo}, not {voice}")
        beat = 0.0
        for tok, num in tokens:
            name, _, length = tok.partition("/")
            try:
                beats = float(length) if length else 1.0
            except ValueError:
                beats = 0
            if not 0 < beats < 10000:
                raise ToolError(f"line {num}: bad length in {tok!r}")
            start = round(beat * 60 / tempo * FRAME_HZ)
            beat += beats
            stop = round(beat * 60 / tempo * FRAME_HZ)
            end = max(end, stop)
            if name.upper() == "R":
                continue
            try:
                count = count_for(pitch(name), mode)
            except ToolError as e:
                raise ToolError(f"line {num}: {e}") from None
            notes.append((voice, start, stop, count, volume, decay.get(voice, 0)))
    return compile_notes(notes, mode, volume, end, stereo)


def midi_song(data, mode=1, volume=230, fade=1.0, transpose=0, channels=None, stereo=False):
    """MIDI file bytes -> (Sound, one-line report)."""
    found, drums = midi.read_notes(data, channels)
    if not found:
        raise ToolError("no notes to play" + (" (only drums)" if drums else ""))
    first = found[0][0]
    loudest = max(n[3] for n in found) or 1
    timed = [(round((a - first) * FRAME_HZ), round((b - first) * FRAME_HZ), p + transpose, v)
             for a, b, p, v, _, _ in found]
    # Mode 3 voices share the DAC unevenly: 1 is the quietest, 6 the loudest.
    order, sides = (1, 2, 3, 4) if mode == 1 else (3, 4, 5, 2, 6, 1), None
    if stereo:
        order, sides = [order, [v + VOICES[mode] for v in order]], midi.pick_sides(found)
    fitted, dropped, shortened = midi.fit_voices(
        [(a, max(b, a + 2), p, v) for a, b, p, v in timed], order, sides)
    notes = []
    for voice, start, stop, key, loud in fitted:
        hz = 440 * 2 ** ((key - 69) / 12)
        while hz * DIVISOR[mode] > 0x7FFF:     # too high for the chip: drop octaves
            hz /= 2
        notes.append((voice, start, stop, count_for(hz, mode),
                      max(1, round(volume * loud / loudest)), fade))
    report = f"{len(found)} notes on {VOICES[mode] * (2 if stereo else 1)} voices"
    for n, what in ((dropped, "left out"), (shortened, "cut short"), (drums, "drum hits skipped")):
        if n:
            report += f", {n} {what}"
    return compile_notes(notes, mode, volume, max(n[2] for n in notes), stereo), report


def compile_notes(notes, mode, volume, end, stereo=False):
    """[(voice, start, stop, count, volume, fade)] in frames -> Sound.

    In stereo, voices after the first chip's belong to the Stereo Sound Module.

    If the result is too big for a .COM file, fades get coarser steps."""
    lead = SWELL * 2 if mode == 3 else 0
    if end + 2 * lead > 0xFFFE:
        raise ToolError("song is too long (limit is about 18 minutes)")
    left = [n for n in notes if n[0] <= VOICES[mode]]
    right = [(n[0] - VOICES[mode], *n[1:]) for n in notes if n[0] > VOICES[mode]]
    for every in (3, 6, 12, 24, 0x10000):
        sound = Sound(mode, note_events(left, mode, volume, end, every, lead), end + 2 * lead,
                      note_events(right, mode, volume, end, every, lead) if stereo else None)
        if sum(map(len, pack_events(sound))) < Com.MAX - 1000:
            break
    return sound


SWELL = 16                                 # volume steps at each end of a mode 3 song


def note_events(notes, mode, volume, end, every, lead):
    writes = {}                            # frame -> {("f"|"v", voice): value}
    if mode == 3:
        # Idle ramp voices rest at one end of the DAC's range, so switching the shared
        # volume at once makes a loud pop. Swell it in and out instead.
        for i in range(SWELL + 1):
            writes.setdefault(i * 2, {})[("v", 1)] = volume * i // SWELL
            writes.setdefault(lead + end + i * 2, {})[("v", 1)] = volume * (SWELL - i) // SWELL
    by_voice = {}
    for note in sorted(notes, key=lambda n: n[1]):
        mine = by_voice.setdefault(note[0], [])
        if mine and mine[-1][1] == note[1]:
            mine.pop()                     # too short to be heard
        mine.append(note)
    for voice, mine in by_voice.items():
        following = [n[1] for n in mine[1:]] + [end + 1]
        for (_, start, stop, count, loud, fade), after in zip(mine, following):
            off = min(max(stop, start + 2), after) - 1   # a silent frame between notes
            writes.setdefault(lead + start, {})[("f", voice)] = count
            if mode != 3:
                # The fade is written as volume steps. Restarting a hardware
                # envelope would mean rewriting the enable bits all voices share.
                loud, fade, last = loud * BALANCE[mode][voice - 1], fade * BALANCE[mode][voice - 1], None
                for f in range(start, max(off, start + 1), every):
                    vol = max(0, round(loud - fade * (f - start)))
                    if vol != last:
                        writes.setdefault(lead + f, {})[("v", voice)] = last = vol
            if off > start:
                writes.setdefault(lead + off, {})[("v" if mode != 3 else "f", voice)] = 0

    table, events = bytearray(26), []
    if mode == 2:
        table[20:22] = b"\xFF\xFF"          # voices 1 and 2 play plain sine waves
    for frame in sorted(writes):
        mask = 0
        for (kind, voice), value in writes[frame].items():
            v = voice - 1
            if kind == "f":
                struct.pack_into("<H", table, FREQ_AT[v], value)
                mask |= 1 << FREQ_BIT[v]
            else:
                table[10 + v] = value
                mask |= 1 << (6 + v)
        events.append((frame, mask if events else 0xFFFF, bytes(table)))
    return events


# ---------------------------------------------------------------- preview synth

def render(sound):
    """Approximate the CSP in software. Returns 16-bit samples at RATE."""
    mode, nv = sound.mode, VOICES[sound.mode]
    rng = random.Random(1984)              # repeatable noise
    r = bytearray(26)
    freq, vol, stage = [0] * nv, [0] * nv, [0] * nv   # stage: 0 hold, 1 attack, 2 decay
    phase, amph, fmph = [0.0] * nv, [0] * nv, [0] * nv
    share, step = SHARE[mode], 32 / LOOP_HZ[mode]
    noise = 0
    next_step = next_noise = 0.0
    todo, out = list(sound.events), []
    table = RAMP if mode == 3 else SINE
    for n in range(int(sound.frames / FRAME_HZ * RATE)):
        t = n / RATE
        while todo and todo[0][0] / FRAME_HZ <= t:
            _, mask, new = todo.pop(0)
            r[:] = new
            for v in range(nv):
                if mask >> FREQ_BIT[v] & 1:
                    freq[v] = struct.unpack_from("<H", r, FREQ_AT[v])[0]
                if mode != 3:
                    if mask >> (6 + v) & 1:
                        vol[v] = r[10 + v]
                    if mask & 1:
                        stage[v] = r[0] >> (2 * v) & 1
        if t >= next_step:
            next_step += step
            for v in range(nv):
                if mode != 3:
                    amph[v] = (amph[v] + r[14 + 2 * v]) & 0xFF
                    if v < 2:
                        fmph[v] = (fmph[v] + r[22 + 2 * v]) & 0xFF
                if mode != 3 and stage[v]:
                    new = vol[v] + (r[14 + 2 * v] if stage[v] == 1 else -r[15 + 2 * v] - 1)
                    if 0 <= new <= 255:
                        vol[v] = new
                    else:
                        stage[v] = 2 if stage[v] == 1 else 0
                if mode != 3 and v < 2 and r[1] >> (6 + v) & 1:
                    freq[v] = (freq[v] + struct.unpack_from("<h", r, 22 + 2 * v)[0]) & 0xFFFF
        if t >= next_noise:
            next_noise += 0.0001
            noise = rng.randrange(256)
        total = 0
        for v in range(nv):
            count, loud, index_mask = freq[v], r[10] if mode == 3 else vol[v], 0xFF
            if mode != 3:
                if r[1] >> v & 1:          # AM peaks at half volume
                    loud = (SINE[amph[v]] + 128) / 2
                if v < 2:
                    if r[1] >> (4 + v) & 1:
                        count = count & 0xFF00 | (SINE[fmph[v]] + 128)
                    if mode == 2:
                        count ^= (noise & r[8 + v]) << 8
                        index_mask = r[20 + v]
            if count > 0x7FFF:             # counts above 7FFFh fold back down
                count = 0x10000 - count
            if not count:                  # frequency 0 is a silent voice
                continue
            phase[v] = (phase[v] + count / DIVISOR[mode] / RATE) % 1.0
            total += table[int(phase[v] * 256) & index_mask] * loud * share[v]
        out.append(int(total))
    return out


def preview(sound):
    """Samples to play: a list, or a (left, right) pair in stereo."""
    if sound.right is None:
        return render(sound)
    return render(sound), render(Sound(sound.mode, sound.right, sound.frames))


def write_wav(path, samples, rate=RATE):
    stereo = isinstance(samples, tuple)
    if stereo:
        samples = [v for pair in zip(*samples) for v in pair]
    with wave.open(path, "wb") as w:
        w.setnchannels(2 if stereo else 1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(struct.pack(f"<{len(samples)}h", *samples))


# ---------------------------------------------------------------- Mindset programs

NO_MODULE = "No Stereo Sound Module: left side only."


def find_module(c):
    """Stereo programs: leave 3 (both chips) in [chips], or 1 if there is no module."""
    c.b(0xB4, 0x27, 0xCD, 0xEE, 0x3C, 0x02, 0x74).rel("found")     # Stereo Module Check
    c.b(0xC6, 0x06).w("chips").b(1)
    c.b(0xB4, 0x09, 0xBA).w("warning").b(0xCD, 0x21)
    return c.label("found")


def silence(c, stereo=False):
    """Clear every CSP register."""
    if stereo:
        c.b(0x0E, 0x07, 0xBE).w("zeros").b(0xBB, 0xFF, 0xFF, 0x89, 0xD9)
        return c.b(0xB4, 0x25, 0xA0).w("chips").b(0xCD, 0xEE)
    c.b(0x0E, 0x07, 0xBE).w("zeros").b(0xBB, 0xFF, 0xFF, 0x31, 0xC9)
    return c.b(0xB8, 0x01, 0x25, 0xCD, 0xEE)


def merged(sound):
    """Stereo events: [(frame, left mask, right mask, both tables as 52 bytes)]."""
    sides = [{f: (m, t) for f, m, t in events} for events in (sound.events, sound.right)]
    now, out = [bytes(26), bytes(26)], []
    for frame in sorted({*sides[0], *sides[1]}):
        masks = [0, 0]
        for i, side in enumerate(sides):
            if frame in side:
                masks[i], now[i] = side[frame]
        out.append((frame, *masks, now[0] + now[1]))
    return out


def pack_events(sound):
    """Each event as: frame, update mask (two in stereo), n, then n (table offset, new
    value) pairs."""
    if sound.right is not None:
        before = bytes(52)
        for frame, left, right, table in merged(sound):
            changes = [(i, v) for i, v in enumerate(table) if v != before[i]]
            yield (struct.pack("<HHHB", frame, left, right, len(changes))
                   + bytes(b for pair in changes for b in pair))
            before = table
        return
    before = bytes(26)
    for frame, mask, table in sound.events:
        changes = [(i, v) for i, v in enumerate(table) if v != before[i]]
        yield (struct.pack("<HHB", frame, mask, len(changes))
               + bytes(b for pair in changes for b in pair))
        before = table


def sound_com(sound, title):
    c, stereo = Com(), sound.right is not None
    c.b(0xFC).print_msg().hook_frames()           # cld
    if stereo:
        find_module(c)
        c.b(0xB4, 0x24, 0xA0).w("chips").b(0xB3, BIOS_MODE[sound.mode], 0xCD, 0xEE)
    else:
        c.b(0xB8, 0x01, 0x24, 0xB3, BIOS_MODE[sound.mode], 0xCD, 0xEE)  # Set Sound Mode
    silence(c, stereo)
    c.b(0xC7, 0x06).w("frames").w(0)
    c.b(0xBE).w("events")                         # mov si,events
    c.label("next").b(0x8B, 0x3C)                 # mov di,[si]     ; frame it is due
    c.label("wait").b(0xB4, 0x01, 0xCD, 0x16)     # key pressed?
    c.b(0x75).rel("key")
    c.b(0x39, 0x3E).w("frames").b(0x72).rel("wait")
    if stereo:
        c.b(0xAD, 0xAD, 0x89, 0xC2, 0xAD, 0x89, 0xC5)  # dx = left mask / bp = right mask
        c.b(0x09, 0xD0, 0x74).rel("done")         # or ax,dx: two empty masks end the list
        c.b(0xAC, 0x30, 0xE4, 0x89, 0xC1)
    else:
        c.b(0xAD, 0xAD, 0x85, 0xC0)               # lodsw x2 / test ax,ax
        c.b(0x74).rel("done")                     # an empty mask ends the list
        c.b(0x89, 0xC2, 0xAC, 0x30, 0xE4, 0x89, 0xC1)  # dx = mask / lodsb / cx = count
    c.b(0x31, 0xDB, 0xE3).rel("send")             # xor bx,bx / jcxz
    c.label("patch").b(0xAD, 0x88, 0xC3)          # lodsw / mov bl,al
    c.b(0x88, 0xA7).w("table").b(0xE2).rel("patch")  # mov [table+bx],ah / loop
    c.label("send").b(0x56, 0xBE).w("table")      # push si / mov si,table
    c.b(0x0E, 0x07, 0x89, 0xD3)                   # es = cs / mov bx,dx  (cx is 0)
    if stereo:
        c.b(0x89, 0xE9, 0xB4, 0x25, 0xA0).w("chips").b(0xCD, 0xEE)      # cx = bp
    else:
        c.b(0xB8, 0x01, 0x25, 0xCD, 0xEE)         # Set Sound Registers
    c.b(0x5E, 0xEB).rel("next")                   # pop si / jmp next
    c.label("key").b(0xB4, 0x00, 0xCD, 0x16)
    c.label("done")
    silence(c, stereo).unhook_frames().exit().frame_isr()
    c.message(f"{title} - press any key to stop")
    if stereo:
        c.label("chips").b(3).label("warning").data(NO_MODULE.encode() + b"\r\n$")
    size = 52 if stereo else 26
    c.label("zeros").data(bytes(size)).label("table").data(bytes(size)).label("events")
    c.data(b"".join(pack_events(sound)))
    return c.data(struct.pack("<HHH" if stereo else "<HH", sound.frames, *[0] * (1 + stereo))).build()


def pcm_com(samples, rate, title, stereo=False):
    """See-Through player. It times itself: a binary search finds the delay that
    makes four display frames last the right number of samples. Stereo samples
    alternate left and right."""
    c = Com()

    def chips(ah, *rest):
        if stereo:
            c.b(0xB4, ah, 0xA0).w("chips").b(*rest, 0xCD, 0xEE)
        else:
            c.b(0xB8, 0x01, ah, *rest, 0xCD, 0xEE)
    # The BIOS redraws text screens every frame, which would chop up the sound, so
    # play from the 640x200 graphics mode and then restore the old mode.
    c.b(0xFC, 0xB4, 0x0F, 0xCD, 0x10, 0xA2).w("vmode")
    c.b(0xB8, 0x06, 0x00, 0xCD, 0x10).print_msg().hook_frames()
    if stereo:
        find_module(c)
    chips(0x24, 0xB3, 0x08)                            # mode 4, See-Through
    c.label("cal").b(0xA1).w("bit").b(0x01, 0x06).w("delay")
    c.b(0xC7, 0x06).w("frames").w(0)
    c.label("sync").b(0x83, 0x3E).w("frames").b(0, 0x74).rel("sync")
    c.b(0xBE, 0x00, 0x01).call("run")
    c.b(0x81, 0x3E).w("count").w(round(rate * 4 / FRAME_HZ))
    c.b(0x73).rel("keep")                              # still fast enough: keep the delay
    c.b(0xA1).w("bit").b(0x29, 0x06).w("delay")
    c.label("keep").b(0xD1, 0x2E).w("bit")
    c.b(0x83, 0x3E).w("bit").b(0x08, 0x75).rel("cal")  # 12 steps, down to 1/16 turn
    c.b(0xC7, 0x06).w("masks").w(0x00FF)               # pass real samples through
    c.b(0xC7, 0x06).w("limit").w(0xFFFF)
    c.b(0xC7, 0x06).w("stop").w("end")
    c.b(0xBE).w("samples").call("run")
    chips(0x26, 0xBB, 0x80, 0x80)                      # center the DAC
    chips(0x24, 0xB3, 0x01)                            # back to Music mode
    silence(c, stereo).unhook_frames()
    c.b(0xB4, 0x00, 0xA0).w("vmode").b(0xCD, 0x10).exit()
    # run: play from ds:si until [stop] or until [limit] frames have gone by
    c.label("run").b(0xC7, 0x06).w("count").w(0)
    c.label("one").b(0xAC, 0x22, 0x06).w("masks").b(0x0A, 0x06).w("ormask")
    if stereo:
        c.b(0x88, 0xC3, 0xAC, 0x22, 0x06).w("masks").b(0x0A, 0x06).w("ormask")
        c.b(0x88, 0xC7, 0x56)                          # bl = left / bh = right / push si
    else:
        c.b(0x88, 0xC3, 0x88, 0xC7, 0x56)              # bl = bh = al / push si
    chips(0x26)                                        # Sound Data
    c.b(0x5E)                                          # pop si
    # The delay's low byte is a fraction: it carries one extra turn now and then.
    c.b(0xA1).w("delay").b(0x00, 0x06).w("frac")       # ax = delay / add [frac],al
    c.b(0x88, 0xE1, 0xB5, 0x00, 0x83, 0xD1, 0x01)      # cl = ah / ch = 0 / adc cx,1
    c.b(0xE2, 0xFE)                                    # loop $
    c.b(0xFF, 0x06).w("count")
    c.b(0x3B, 0x36).w("stop").b(0x73).rel("ret")
    c.b(0xA1).w("limit").b(0x39, 0x06).w("frames").b(0x72).rel("one")
    c.label("ret").b(0xC3).frame_isr()
    c.label("vmode").b(3).label("frac").b(0).label("bit").w(0x8000).label("delay").w(0).label("count").w(0)
    c.label("masks").b(0x00).label("ormask").b(0x80)   # calibrate on silence
    c.label("limit").w(5).label("stop").w(0xFFFF)
    c.message(title).label("zeros").data(bytes(52 if stereo else 26))
    if stereo:
        c.label("chips").b(3).label("warning").data(NO_MODULE.encode() + b"\r\n$")
    return c.label("samples").data(samples).label("end").build()


def sound_header(sound, name):
    flat = b"".join(struct.pack("<HH", f, m) + t for f, m, t in sound.events)
    guard = name.upper() + "_H"
    if sound.right is not None:
        both = merged(sound)
        flat = b"".join(struct.pack("<HHH", f, m, n) + t for f, m, n, t in both)
        return (f"/* Stereo CSP register writes for {name}, made by makesound.py.\n"
                f" * Check that INT EEh/27h returns AL=2, then INT EEh/24h with AL=3, "
                f"BL={BIOS_MODE[sound.mode]}.\n"
                f" * For each 58-byte event {{ frame, left mask, right mask, regs[52] }}, wait for the\n"
                f" * 60 Hz frame and call INT EEh/25h with AL=3, BX=left mask, CX=right mask,\n"
                f" * ES:SI -> regs. Silence both chips at the end frame. */\n"
                f"#ifndef {guard}\n#define {guard}\n"
                f"#define {name.upper()}_EVENTS {len(both)}\n"
                f"#define {name.upper()}_END_FRAME {sound.frames}u\n"
                f"static const " + c_array(name, flat, per_line=16) + "#endif\n")
    return (f"/* CSP register writes for {name}, made by makesound.py.\n"
            f" * INT EEh/24h first, with AL=1, BL={BIOS_MODE[sound.mode]}. Then, for each 30-byte event\n"
            f" * {{ frame, mask, regs[26] }}, wait for the 60 Hz frame and call INT EEh/25h\n"
            f" * with AL=1, BX=mask, CX=0, ES:SI -> regs. Silence it at the end frame. */\n"
            f"#ifndef {guard}\n#define {guard}\n"
            f"#define {name.upper()}_EVENTS {len(sound.events)}\n"
            f"#define {name.upper()}_END_FRAME {sound.frames}u\n"
            f"static const " + c_array(name, flat, per_line=15) + "#endif\n")


def sound_asm(sound, name):
    """The events of sound_header as assembly, with a label at the end."""
    stereo = sound.right is not None
    events = merged(sound) if stereo else sound.events
    about = ("wait for the 60 Hz frame and call INT EEh/25h with AL=3, BX=left mask, CX=right mask,\n"
             "; ES:SI -> registers. Check first that INT EEh/27h returns AL=2.\n" if stereo else
             "wait for the 60 Hz frame and call INT EEh/25h with AL=1, BX=mask, CX=0,\n; ES:SI -> registers.\n")

    def line(kind, digits, values):
        return f"        {kind}      " + ",".join(f"0x{v:0{digits}X}" for v in values) + "\n"
    out = [f"; {'Stereo ' * stereo}CSP register writes for {name}, made by makesound.py.\n"
           f"; INT EEh/24h first, with AL={3 if stereo else 1}, BL={BIOS_MODE[sound.mode]}. Then, for each "
           f"{58 if stereo else 30}-byte event\n"
           f"; (frame, {'left mask, right mask, 52' if stereo else 'mask, 26'} registers), {about}"
           f"; {name}_end holds the frame at which to silence it, or to start again.\n"
           f"{name}_events equ {len(events)}\n{name}_end_frame equ {sound.frames}\n{name}_data:\n"]
    for *words, table in events:
        out.append(line("dw", 4, words))
        out += [line("db", 2, table[i:i + 26]) for i in range(0, len(table), 26)]
    return "".join(out) + f"{name}_end:\n" + line("dw", 4, [sound.frames])


# ---------------------------------------------------------------- PCM input

def load_wav(path, rate, stereo=False):
    """Any 8/16-bit PCM WAV -> unsigned 8-bit samples at rate: mono, or left and right."""
    try:
        with wave.open(path, "rb") as w:
            ch, width, src = w.getnchannels(), w.getsampwidth(), w.getframerate()
            raw = w.readframes(w.getnframes())
    except (wave.Error, EOFError) as e:
        raise ToolError(f"{path}: {e or 'not a WAV file'}") from None
    if width == 1:
        vals = [(b - 128) * 256 for b in raw]
    elif width == 2:
        vals = list(struct.unpack(f"<{len(raw) // 2}h", raw))
    else:
        raise ToolError(f"{path}: use 8- or 16-bit PCM")
    if stereo:
        if ch != 2:
            raise ToolError(f"{path}: --stereo needs a WAV with two channels, not {ch}")
        out = bytearray(b for pair in zip(resample(vals[::2], src, rate, path),
                                          resample(vals[1::2], src, rate, path)) for b in pair)
        return bytes(out)
    return resample([sum(vals[i:i + ch]) / ch for i in range(0, len(vals) - ch + 1, ch)],
                    src, rate, path)


def resample(mono, src, rate, path):
    if not mono:
        raise ToolError(f"{path}: no audio")
    out, ratio = bytearray(), src / rate
    for i in range(max(1, int(len(mono) / ratio))):
        a = int(i * ratio)                 # averaging the span is a crude low-pass
        span = mono[a:max(a + 1, int((i + 1) * ratio))]
        out.append(min(255, max(0, round(sum(span) / len(span) / 256) + 128)))
    return bytes(out)


# ---------------------------------------------------------------- command line

def play(path):
    for cmd in (["afplay"], ["aplay", "-q"], ["paplay"], ["ffplay", "-nodisp", "-autoexit"]):
        if shutil.which(cmd[0]):
            subprocess.run(cmd + [path], check=False)
            return
    raise ToolError("no audio player found; write a .wav with -o instead")


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("tone", help="one note")
    s.add_argument("pitch", help="A4, C#5 or Hz")
    s.add_argument("--seconds", type=float, default=1.0)
    s.add_argument("--volume", type=int, default=200, help="0-255")
    s.add_argument("--side", choices=("left", "right", "both"), default="left",
                   help="which speaker, with the Stereo Sound Module (default left)")
    s = sub.add_parser("sfx", help="built-in sound effect")
    s.add_argument("name", nargs="?", choices=sorted(SFX))
    s.add_argument("--list", action="store_true")
    s.add_argument("--side", choices=("left", "right", "both"), default="left",
                   help="which speaker, with the Stereo Sound Module (default left)")
    s = sub.add_parser("song", help="play a song or MIDI file")
    s.add_argument("file", help="a song file (see README.md) or .mid")
    g = s.add_argument_group("MIDI files only")
    g.add_argument("--mode", type=int, choices=(1, 3), default=1,
                   help="1: four sine voices, 3: six harsher ones (default 1)")
    g.add_argument("--stereo", action="store_true",
                   help="use the Stereo Sound Module too, for twice the voices")
    g.add_argument("--channels", metavar="LIST", help="only these, such as 1,2,4 (default: "
                   "all but the drums on 10)")
    g.add_argument("--transpose", type=int, default=0, metavar="N", help="semitones up or down")
    g.add_argument("--fade", type=float, default=1.0, metavar="N",
                   help="volume lost per frame while a note is held, mode 1 (default 1)")
    s = sub.add_parser("pcm", help="convert a WAV for See-Through mode")
    s.add_argument("file")
    s.add_argument("--rate", type=int, default=8000, help="samples per second (default 8000)")
    s.add_argument("--stereo", action="store_true",
                   help="keep a stereo WAV's two channels, for the Stereo Sound Module")
    for s in sub.choices.values():
        s.add_argument("-o", "--output", metavar="FILE", help=".wav, .com, .h or .asm")
        s.add_argument("--play", action="store_true", help="play a preview now")
    a = p.parse_args()

    if a.cmd == "sfx" and (a.list or not a.name):
        for name, (about, _) in SFX.items():
            print(f"{name:10} {about}")
        return
    if not a.output and not a.play:
        raise ToolError("nothing to do: add -o FILE or --play")
    kind = os.path.splitext(a.output or "")[1].lower()
    if a.output and kind not in (".wav", ".com", ".h", ".asm"):
        raise ToolError("output must end in .wav, .com, .h or .asm")
    name = a.name if a.cmd == "sfx" else a.pitch if a.cmd == "tone" else \
        os.path.splitext(os.path.basename(a.file))[0]

    if a.cmd == "pcm":
        if kind == ".asm":
            raise ToolError("digitized sound can be saved as .wav, .com or .h")
        top = 10000 if a.stereo else 11000    # the CPU cannot keep up beyond this
        if not 2000 <= a.rate <= top:
            raise ToolError(f"--rate must be 2000-{top}" + " in stereo" * a.stereo)
        data, rate = load_wav(a.file, a.rate, a.stereo), a.rate
        com = lambda: pcm_com(data, rate, name, a.stereo)
        header = lambda: (f"/* {rate} Hz unsigned 8-bit samples for CSP See-Through mode"
                          + (", left and right in turn" if a.stereo else "") + " */\n"
                          "static const " + c_array(c_name(name), data))
        scaled = [(b - 128) * 128 for b in data]   # half-volume scale
        samples = lambda: (scaled[::2], scaled[1::2]) if a.stereo else scaled
    else:
        if a.cmd == "tone":
            if not 0 < a.seconds <= 1000 or not 0 <= a.volume <= 255:
                raise ToolError("--seconds must be 0-1000 and --volume 0-255")
            sound = tone(pitch(a.pitch), a.seconds, a.volume).on(a.side)
        elif a.cmd == "sfx":
            sound = SFX[a.name][1]().on(a.side)
        else:
            with open(a.file, "rb") as f:
                data = f.read()
            if a.file.lower().endswith((".mid", ".midi")) or data[:4] == b"MThd":
                try:
                    chans = {int(c) for c in a.channels.split(",")} if a.channels else None
                except ValueError:
                    raise ToolError("--channels takes numbers such as 1,2,4") from None
                if not 0 <= a.fade <= 255:
                    raise ToolError("--fade must be 0-255")
                sound, report = midi_song(data, a.mode, fade=a.fade, transpose=a.transpose,
                                          channels=chans, stereo=a.stereo)
                print(report)
            else:
                try:
                    sound = parse_song(data.decode("utf-8"))
                except UnicodeDecodeError:
                    raise ToolError(f"{a.file} is not a song or MIDI file") from None
        rate = RATE
        com = lambda: sound_com(sound, name)
        header = lambda: sound_header(sound, c_name(name))
        samples = lambda: preview(sound)

    if kind == ".wav":
        write_wav(a.output, samples(), rate)
    elif kind == ".com":
        blob = com()
        with open(a.output, "wb") as f:
            f.write(blob)
    elif kind == ".h":
        with open(a.output, "w", encoding="ascii") as f:
            f.write(header())
    elif kind == ".asm":
        with open(a.output, "w", encoding="ascii") as f:
            f.write(sound_asm(sound, c_name(name)))
    if a.output:
        print(f"wrote {a.output} ({os.path.getsize(a.output)} bytes)")
    if a.play:
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "preview.wav")
            write_wav(path, samples(), rate)
            play(path)


if __name__ == "__main__":
    run(main)
