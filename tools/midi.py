"""Read Standard MIDI Files and fit their notes onto a few sound chip voices."""
import struct

from mindset import ToolError

DRUMS = 9                                  # channel 10, counting from 0


def _varlen(data, pos):
    value = 0
    for _ in range(4):
        byte = data[pos]
        pos += 1
        value = value << 7 | byte & 0x7F
        if byte < 0x80:
            return value, pos
    raise ToolError("damaged MIDI file (bad number)")


def _track_events(data):
    """Yield (tick, status, bytes); tempo changes have status 0x51."""
    pos = tick = status = 0
    while pos < len(data):
        delta, pos = _varlen(data, pos)
        tick += delta
        if data[pos] >= 0x80:
            status = data[pos]
            pos += 1
        if status == 0xFF:
            kind = data[pos]
            size, pos = _varlen(data, pos + 1)
            if kind == 0x2F:
                return
            if kind == 0x51 and size == 3:
                yield tick, 0x51, data[pos:pos + 3]
            pos, status = pos + size, 0
        elif status in (0xF0, 0xF7):
            size, pos = _varlen(data, pos)
            pos, status = pos + size, 0
        elif 0x80 <= status < 0xF0:
            size = 1 if status >> 4 in (0xC, 0xD) else 2
            args = data[pos:pos + size]
            if len(args) < size:
                raise IndexError
            yield tick, status, args
            pos += size
        else:
            raise ToolError("damaged MIDI file (unexpected byte)")


def read_notes(data, channels=None):
    """MIDI file bytes -> ([(start, stop, pitch, loudness, channel, pan)], drum note count).

    Times are in seconds. Pan runs from 0 (left) to 127 (right). channels is a set of 1-16, or None for all but drums."""
    try:
        if data[:4] != b"MThd":
            raise ToolError("not a MIDI file")
        size, _, _, division = struct.unpack(">IHHH", data[4:14])
        pos, events, track = 8 + size, [], 0
        while pos + 8 <= len(data):
            tag, size = struct.unpack(">4sI", data[pos:pos + 8])
            if tag == b"MTrk":
                for i, e in enumerate(_track_events(data[pos + 8:pos + 8 + size])):
                    events.append((e[0], track, i) + e[1:])
                track += 1
            pos += 8 + size
    except (IndexError, struct.error):
        raise ToolError("damaged MIDI file (it ends too soon)") from None
    if not division:
        raise ToolError("damaged MIDI file (no time division)")
    events.sort(key=lambda e: e[:3])       # stable merge of the tracks

    if division & 0x8000:                  # SMPTE: ticks are real time
        fps = 256 - (division >> 8)
        per_tick, fixed = 1 / (fps * max(1, division & 0xFF)), True
    else:
        per_tick, fixed = 0.5 / division, False
    now, last, drums = 0.0, 0, 0
    notes, held, pedal = [], {}, {}
    control = {}                           # (channel, controller) -> value

    def release(key, when):
        for start, loud, pan in held.pop(key, []):
            notes.append((start, when, key[1], loud, key[0] + 1, pan))

    for tick, _, _, status, args in events:
        now += (tick - last) * per_tick
        last = tick
        if status == 0x51:
            if not fixed:
                per_tick = int.from_bytes(args, "big") / 1e6 / division
            continue
        kind, ch = status >> 4, status & 15
        if kind in (8, 9):
            key = (ch, args[0])
            if kind == 9 and args[1]:
                if channels is None and ch == DRUMS:
                    drums += 1
                elif channels is None or ch + 1 in channels:
                    release(key, now)
                    pedal.get(ch, set()).discard(key)
                    loud = args[1] * control.get((ch, 7), 100) * control.get((ch, 11), 127)
                    held[key] = [(now, loud, control.get((ch, 10), 64))]
            elif control.get((ch, 64), 0) >= 64:
                pedal.setdefault(ch, set()).add(key)   # sounds until the pedal lifts
            else:
                release(key, now)
        elif kind == 0xB:
            control[ch, args[0]] = args[1]
            if args[0] == 64 and args[1] < 64:
                for key in pedal.pop(ch, ()):
                    release(key, now)
            elif args[0] in (120, 123):                # all sound / notes off
                for key in [k for k in held if k[0] == ch]:
                    release(key, now)
    for key in list(held):
        release(key, now)
    return sorted(notes), drums


def pick_sides(notes):
    """Notes from read_notes() -> 0 (left) or 1 (right) for each.

    Panned channels go where they belong, and the others are shared out so that both
    sides are busy. A channel never wanders, unless it is the only one: then low
    notes go left and high ones right, as on a piano."""
    count, pan = {}, {}
    for _, _, _, _, ch, p in notes:
        count[ch] = count.get(ch, 0) + 1
        pan[ch] = pan.get(ch, 0) + p - 64
    if len(count) == 1:
        middle = sorted(n[2] for n in notes)[len(notes) // 2]
        return [int(n[2] >= middle) for n in notes]
    side, load = {}, [0, 0]
    for ch in sorted(count, key=lambda c: (abs(pan[c]) <= 8 * count[c], -count[c], c)):
        lean = pan[ch] / count[ch]
        side[ch] = int(lean > 0) if abs(lean) > 8 else int(load[1] < load[0])
        load[side[ch]] += count[ch]
    return [side[n[4]] for n in notes]


def fit_voices(notes, order, sides=None):
    """Share [(start, stop, pitch, loudness)] among voices, listed by preference.

    With sides, order is a pair of lists: each note's own side is tried first.

    When there are too many, the highest and lowest notes (usually the melody and
    bass) win, and the oldest note between them gives way.
    Returns ([(voice, start, stop, pitch, loudness)], dropped, shortened)."""
    out, active = [], {}                   # active: voice -> its note, as a list
    dropped = shortened = 0
    if sides is None:
        order, sides = (order,), [0] * len(notes)
    for (start, stop, pitch, loud), side in sorted(zip(notes, sides),
                                                   key=lambda n: (n[0][0], -n[0][2], -n[0][3])):
        active = {v: n for v, n in active.items() if n[2] > start}
        same = next((v for v, n in active.items() if n[3] == pitch), None)
        if same is not None and active[same][1] == start:
            active[same][2] = max(active[same][2], stop)   # two parts in unison
            continue
        voice = same if same is not None else next(
            (v for part in (order[side:] + order[:side]) for v in part if v not in active), None)
        if voice is None:
            pitches = sorted(n[3] for n in active.values())
            inner = [v for v, n in active.items() if pitches[0] < n[3] < pitches[-1]]
            if pitch > pitches[-1]:        # the old top note is no longer special
                inner += [v for v, n in active.items() if n[3] == pitches[-1]]
            if pitch < pitches[0]:
                inner += [v for v, n in active.items() if n[3] == pitches[0]]
            older = [v for v in inner if active[v][1] < start]
            outer = pitch > pitches[-1] or pitch < pitches[0]
            if not older and not (outer and inner):
                dropped += 1
                continue
            voice = min(older or inner, key=lambda v: active[v][1])
        if voice in active:
            if active[voice][1] == start:
                out.remove(active[voice])
                dropped += 1
            else:
                active[voice][2] = start
                shortened += same is None
        note = [voice, start, stop, pitch, loud]
        active[voice] = note
        out.append(note)
    return [tuple(n) for n in out], dropped, shortened
