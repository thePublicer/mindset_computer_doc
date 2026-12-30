#!/usr/bin/env python3
"""Turn saved GW-BASIC programs into text, and text into programs.

  basic.py saturn.bas                   show a program
  basic.py saturn.bas -o saturn.txt     save it as text to edit
  basic.py game.txt -o game.bas         make a program for LOAD and RUN
  basic.py game.txt                     only look for mistakes

Knows the words of Mindset GW-BASIC, such as OBJECT and COLLISION, which other GW-BASICs lack.
Text files are UTF-8. Every line starts with its line number, as in a listing.
"""
import argparse
import os
import re
from fractions import Fraction

from mindset import ToolError, run

# Every word and its token. Two-byte tokens start with FA (Mindset's own), FD, FE or FF.
WORDS = """
81 END FOR NEXT DATA INPUT DIM READ LET GOTO RUN IF RESTORE GOSUB RETURN REM STOP PRINT CLEAR LIST
NEW ON WAIT DEF POKE CONT
9C OUT LPRINT LLIST
A0 WIDTH ELSE TRON TROFF SWAP ERASE EDIT ERROR RESUME DELETE AUTO RENUM DEFSTR DEFINT DEFSNG DEFDBL
LINE WHILE WEND CALL
B7 WRITE OPTION RANDOMIZE OPEN CLOSE LOAD MERGE SAVE COLOR CLS MOTOR BSAVE BLOAD SOUND BEEP PSET
PRESET SCREEN KEY LOCATE
CC TO THEN TAB( STEP USR FN SPC( NOT ERL ERR STRING$ USING INSTR ' VARPTR CSRLIN POINT OFF INKEY$
E6 > = < + - * / ^ AND OR XOR EQV IMP MOD \\
FA81 OBJECT ACTIVATE DEACTIVATE START COLLISION CLIP ARRIVAL
FD81 CVI CVS CVD MKI$ MKS$ MKD$
FE81 FILES FIELD SYSTEM NAME LSET RSET KILL PUT GET RESET COMMON CHAIN DATE$ TIME$ PAINT COM CIRCLE
DRAW PLAY TIMER ERDEV IOCTL CHDIR MKDIR RMDIR SHELL ENVIRON VIEW WINDOW PMAP PALETTE LCOPY CALLS
FF81 LEFT$ RIGHT$ MID$ SGN INT ABS SQR RND SIN LOG EXP COS TAN ATN FRE INP POS LEN STR$ VAL ASC CHR$
PEEK SPACE$ OCT$ HEX$ LPOS CINT CSNG CDBL FIX PEN STICK STRIG EOF LOC LOF
"""
TOKENS = {}
for _line in re.split(r"\n(?=[0-9A-F]{2,4} )", WORDS.strip()):
    _code, *_words = _line.split()
    for _i, _word in enumerate(_words):
        TOKENS[_word] = (int(_code, 16) + _i).to_bytes(len(_code) // 2, "big")
NAMES = {token: word for word, token in TOKENS.items()}
# words after which numbers are line numbers
JUMPS = {"GOTO", "GOSUB", "THEN", "ELSE", "RESTORE", "RETURN", "RESUME", "RUN", "LIST", "LLIST",
         "DELETE", "AUTO", "RENUM", "EDIT", "ERL"}
BASE = 0x1919                   # where Mindset BASIC keeps the first line; it does not matter for LOAD
LONGEST = 255


# --- numbers in Microsoft's old floating-point format ---

def to_float(value, size):
    """A number as 4 or 8 bytes."""
    if not value:
        return bytes(size)
    bits, exponent = size * 8 - 8, 128
    while value >= 1:
        value, exponent = value / 2, exponent + 1
    while value < Fraction(1, 2):
        value, exponent = value * 2, exponent - 1
    mantissa = int(value * (1 << bits) + Fraction(1, 2))
    if mantissa >> bits:
        mantissa, exponent = mantissa >> 1, exponent + 1
    if exponent > 255:
        raise ToolError("number too large")
    if exponent < 1:
        return bytes(size)
    return (mantissa - (1 << bits - 1)).to_bytes(size - 1, "little") + bytes([exponent])


def from_float(data):
    """4 or 8 bytes as text, the way LIST shows them."""
    digits, letter, mark = (7, "E", "!") if len(data) == 4 else (16, "D", "#")
    if not data[-1]:
        return "0" + mark
    bits = len(data) * 8 - 8
    mantissa = int.from_bytes(data[:-1], "little") | 1 << bits - 1
    value = Fraction(mantissa) * Fraction(2) ** (data[-1] - 128 - bits)
    power = 0                                   # value = 0.ddddddd x 10^power
    while value >= Fraction(10) ** power:
        power += 1
    while value < Fraction(10) ** (power - 1):
        power -= 1
    number = int(value * Fraction(10) ** (digits - power) + Fraction(1, 2))
    if number == 10 ** digits:
        number, power = number // 10, power + 1
    text = str(number).rstrip("0")
    if 0 < power <= digits:
        whole, part = text[:power].ljust(power, "0"), text[power:]
        text = whole + ("." + part if part else "")
        return text if part and mark == "!" else text + mark
    if power <= 0 and len(text) - power <= digits:
        text = "." + "0" * -power + text
        return text if mark == "!" else text + mark
    return f"{text[0]}{'.' + text[1:] if text[1:] else ''}{letter}{power - 1:+03d}"


# --- program to text ---

def list_line(body):
    """One line of a saved program as text (bytes)."""
    out, pos = b"", 0

    def take(count):
        nonlocal pos
        if pos + count > len(body):
            raise ToolError("damaged program: a line ends in the middle of a number")
        pos += count
        return body[pos - count:pos]
    while pos < len(body):
        c = take(1)[0]
        if c == 0x22:
            end = body.find(b'"', pos)
            end = len(body) if end < 0 else end + 1
            out += b'"' + take(end - pos)
        elif c == 0x3A and body[pos:pos + 2] == b"\x8F\xD9":            # :REM' is shown as '
            out += b"'" + body[pos + 2:]
            break
        elif c == 0x3A and body[pos:pos + 1] == b"\xA1":                # and :ELSE as ELSE
            pass
        elif c == 0x8F:
            out += b"REM" + body[pos:]
            break
        elif c == 0x84:
            end, quoted = pos, False
            while end < len(body) and (quoted or body[end] != 0x3A):
                quoted ^= body[end] == 0x22
                end += 1
            out += b"DATA" + take(end - pos)
        elif c == 0x0B:
            out += b"&O%o" % int.from_bytes(take(2), "little")
        elif c == 0x0C:
            out += b"&H%X" % int.from_bytes(take(2), "little")
        elif c in (0x0D, 0x0E):
            out += b"%d" % int.from_bytes(take(2), "little")
        elif c == 0x0F:
            out += b"%d" % take(1)[0]
        elif 0x11 <= c <= 0x1B:
            out += b"%d" % (c - 0x11)
        elif c == 0x1C:
            out += b"%d" % int.from_bytes(take(2), "little", signed=True)
        elif c in (0x1D, 0x1F):
            out += from_float(take(4 if c == 0x1D else 8)).encode()
        elif c < 0x80:
            out += bytes([c])
        else:
            token = bytes([c]) + (take(1) if c >= 0xFA else b"")
            if token not in NAMES:
                raise ToolError(f"unknown word: token {token.hex().upper()}")
            word = NAMES[token].encode()
            out += word
            if token not in (TOKENS["FN"], TOKENS["USR"]) and word[-1:].isalpha():
                follows = body[pos:pos + 2]                             # ?A is shown as PRINT A
                follows = NAMES.get(follows, NAMES.get(follows[:1], follows.decode("cp437")))
                if follows[:1].isascii() and (follows[:1].isalnum() or "\x0B" <= follows[:1] <= "\x1F"):
                    out += b" "
            if token == TOKENS["WHILE"] and body[pos:pos + 1] == TOKENS["+"]:
                pos += 1
    return out


def program_lines(data):
    """The (number, body) of each line in a saved program."""
    if data[:1] == b"\xFE":
        raise ToolError("this program was saved with ,P (protected). Save it without P")
    if data[:1] != b"\xFF":
        raise ToolError("not a saved GW-BASIC program")
    pos, lines = 1, []
    while data[pos:pos + 2] != b"\0\0":
        number, end = int.from_bytes(data[pos + 2:pos + 4], "little"), pos + 4
        while end < len(data) and data[end]:
            end += 1 + {0x0B: 2, 0x0C: 2, 0x0D: 2, 0x0E: 2, 0x0F: 1, 0x1C: 2, 0x1D: 4, 0x1F: 8}.get(
                data[end], 0)
        if end >= len(data):
            raise ToolError("damaged program: it ends too early")
        lines.append((number, data[pos + 4:end]))
        pos = end + 1
    return lines


def to_text(data):
    lines = []
    for number, body in program_lines(data):
        try:
            lines.append(b"%d " % number + list_line(body))
        except ToolError as e:
            raise ToolError(f"line {number}: {e}") from None
    return lines


# --- text to program ---

NAME = re.compile(rb"[A-Z][A-Z0-9.]*(?:[$%!#]|(?: +[0-9.]+)*)")     # digits after a name stay text
# BASIC skips spaces inside a number, so 1 000 is 1000
NUMBER = re.compile(rb"((?:\d|\.| +(?=[\d.]))*)(?: *(?!ELSE)([ED]) *([+-]? *(?:\d| +(?=\d))*)|([%!#]))?")
WORD_LIST = sorted((w for w in TOKENS if w[0].isalpha()), key=len, reverse=True)


def number_token(text):
    """Pack the number that starts this text; returns (bytes, characters used)."""
    m = NUMBER.match(text)
    digits, letter, power, mark = (part and part.replace(b" ", b"") for part in m.groups())
    used, mark = m.end(), mark or b""
    if digits.count(b"."):                      # 1.2.3 is 1.2 followed by .3
        first = re.match(rb"[^.]*\.[^.]*", m[1])
        if first.end() < len(m[1]):
            digits, letter, mark, used = first[0].replace(b" ", b""), None, b"", first.end()
    whole = b"." not in digits and not letter
    if whole and mark in (b"", b"%") and int(digits) <= 32767:
        value = int(digits)
        if value < 10:
            return bytes([0x11 + value]), used
        if value <= 255:
            return bytes([0x0F, value]), used
        return b"\x1C" + value.to_bytes(2, "little"), used
    before, _, after = digits.partition(b".")
    value = Fraction(int(before + after or b"0"), 10 ** len(after))
    if letter:
        power = int(power if power.strip(b"+-") else b"0")
        value *= Fraction(10) ** max(-1000, min(1000, power))   # far beyond every number of BASIC
    double = mark == b"#" or letter == b"D" or (
        mark != b"!" and len((before + after).lstrip(b"0")) > 7)
    return (b"\x1F" + to_float(value, 8) if double else b"\x1D" + to_float(value, 4)), used


def pack_line(text):
    """One line of text, without its number, as BASIC stores it."""
    out, pos, jump = b"", 0, False
    upper = text.upper()
    while pos < len(text):
        c = upper[pos:pos + 1]
        if c == b'"':
            end = text.find(b'"', pos + 1)
            end = len(text) if end < 0 else end + 1
            out, pos = out + text[pos:end], end
        elif c == b"'":
            return out + b":" + TOKENS["REM"] + TOKENS["'"] + text[pos + 1:]
        elif c == b"?":
            out, pos, jump = out + TOKENS["PRINT"], pos + 1, False
        elif jump and c.isdigit():
            m = re.match(rb"\d(?:\d| +(?=\d))*", text[pos:])
            target = int(m[0].replace(b" ", b""))
            if target > 65529:
                raise ToolError(f"line number {target} is too large")
            out, pos = out + b"\x0E" + target.to_bytes(2, "little"), pos + m.end()
        elif c.isdigit() or (c == b"." and not jump):
            data, used = number_token(upper[pos:])
            out, pos = out + data, pos + used
        elif c == b"&":
            m = re.match(rb"&(?:H([0-9A-F]*)|O?([0-7]*))", upper[pos:])
            if m[1] is None and upper[pos + m.end():pos + m.end() + 1] in (b"8", b"9"):
                raise ToolError("a number after & is octal: digits 0 to 7 only")
            value = int(m[1] or b"0", 16) if m[1] is not None else int(m[2] or b"0", 8)
            if value > 0xFFFF:
                raise ToolError(f"{m[0].decode()} is too large")
            out += (b"\x0C" if m[1] is not None else b"\x0B") + value.to_bytes(2, "little")
            pos += m.end()
        elif c.isalpha():
            go = re.match(rb"GO +(TO|SUB)(?![A-Z0-9.])", upper[pos:])
            word = find_word(upper[pos:])
            if go:
                word, used = "GO" + go[1].decode(), go.end()
            elif word:
                used = len(word)
            else:
                used = NAME.match(upper[pos:]).end()
                out, pos, jump = out + upper[pos:pos + used], pos + used, False
                continue
            pos += used
            if word == "REM":
                return out + TOKENS[word] + text[pos:]
            if word == "ELSE":
                out += b":"
            out += TOKENS[word]
            if word == "WHILE":
                out += TOKENS["+"]
            if word == "DATA":
                end, quoted = pos, False
                while end < len(text) and (quoted or text[end] != 0x3A):
                    quoted ^= text[end] == 0x22
                    end += 1
                out, pos = out + text[pos:end], end
            jump = word in JUMPS
        else:
            token = TOKENS.get(c.decode("latin-1"))
            out, pos = out + (token or c), pos + 1
            jump = jump and (token is not None or c in b" ,.")
    return out


def find_word(text):
    for word in WORD_LIST:
        if text.startswith(word.encode()):
            after = text[len(word):len(word) + 1]
            if word in ("FN", "USR") or word[-1] in "$(" or not (after.isalnum() or after == b"."):
                return word
    return None


def parse(text):
    """Split a text into {line number: line}."""
    lines, last = {}, None
    for count, line in enumerate(re.split(rb"\r\n|\n|\r", text.partition(b"\x1A")[0]), 1):
        if not line.strip():
            continue
        m = re.match(rb"[ \t]*(\d+) ?(.*)$", line, re.S)
        if not m:
            raise ToolError(f"row {count} does not start with a line number: "
                            f"{line[:30].decode('cp437')}")
        number = int(m[1])
        if number > 65529:
            raise ToolError(f"line number {number} is too large. The highest is 65529")
        if number in lines:
            raise ToolError(f"line {number} is there twice")
        if len(m[1]) + 1 + len(m[2]) > LONGEST:
            raise ToolError(f"line {number} is too long: at most {LONGEST} characters")
        lines[number] = m[2]
        last = number
    if last is None:
        raise ToolError("there is no program in this file")
    return dict(sorted(lines.items()))


# --- looking for mistakes ---

MODES = {1: 4, 2: 2, 3: 2, 4: 16, 5: 4, 6: 4, 7: 2}             # SCREEN and its colors
OTHER = """PCOPY LOCK UNLOCK EXTERR SUB FUNCTION DO LOOP SELECT CASE SLEEP CONST REDIM DECLARE SHARED STATIC TYPE
EXIT ELSEIF ENDIF""".split()                                    # words of later BASICs
NOTES = {"E+": "F", "E#": "F", "B+": "C", "B#": "C", "C-": "B", "F-": "E"}
READS = {0x201: "the joystick port always reads the same. Use STICK and STRIG", 0x21: "port 21h always reads 0",
         0x40: "port 40h always reads 0. Use TIMER", 0x3BA: "port 3BAh always reads 0",
         0x3DA: "port 3DAh does not wait for the screen: it changes with every read"}


def tokens(body):
    """A line as BASIC stores it, in parts: (kind, value), where kind is word, name, number, string or sign."""
    out, pos = [], 0
    while pos < len(body):
        c, size = body[pos], 1
        if c == 0x22:
            end = body.find(b'"', pos + 1)
            size = (len(body) if end < 0 else end) + 1 - pos
            out.append(("string", body[pos + 1:pos + size - (end >= 0)].decode("cp437")))
        elif c in (0x8F, 0x84):                 # REM, and DATA up to the next colon
            if c == 0x8F:
                break
            quoted = False
            while pos + size < len(body) and (quoted or body[pos + size] != 0x3A):
                quoted ^= body[pos + size] == 0x22
                size += 1
            out.append(("word", "DATA"))
        elif c in (0x0B, 0x0C, 0x0D, 0x0E, 0x1C):
            out.append(("number", int.from_bytes(body[pos + 1:pos + 3], "little")))
            size = 3
        elif c == 0x0F:
            out.append(("number", body[pos + 1]))
            size = 2
        elif 0x11 <= c <= 0x1B:
            out.append(("number", c - 0x11))
        elif c in (0x1D, 0x1F):                 # with a fraction, or large: no rule needs its value
            size = 5 if c == 0x1D else 9
            out.append(("number", None))
        elif c >= 0x80:
            size = 2 if c >= 0xFA else 1
            out.append(("word", NAMES[body[pos:pos + size]]))
        elif 0x41 <= c <= 0x5A:
            name = re.match(rb"[A-Z][A-Z0-9.]*[$%!#]?", body[pos:])[0]
            size = len(name)
            out.append(("name", name.decode()))
        elif c != 0x20:
            out.append(("sign", chr(c)))
        pos += size
    return out


def statements(body):
    """The parts between colons. What follows THEN and ELSE is a statement of its own."""
    out = [[]]
    for token in tokens(body):
        if token == ("sign", ":"):
            out.append([])
        elif token in (("word", "THEN"), ("word", "ELSE")):
            out += [[token], []]
        else:
            out[-1].append(token)
    return [s for s in out if s]


def pieces(statement):
    """What stands between the commas, leaving those in brackets alone."""
    out, depth = [[]], 0
    for kind, value in statement:
        depth += (value in ("(", "TAB(", "SPC(")) - (value == ")") if kind != "string" else 0
        if (kind, value, depth) == ("sign", ",", 0):
            out.append([])
        else:
            out[-1].append((kind, value))
    return out


def look(program):
    """Mistakes that show without running it. program: {line number: body}. Returns [(line, text)]."""
    found, code = [], [(n, s) for n, body in program.items() for s in statements(body)]
    word = lambda s, i, *names: len(s) > i and s[i][0] == "word" and s[i][1] in names
    sign = lambda s, i, *signs: len(s) > i and s[i][0] in ("sign", "word") and s[i][1] in signs
    number = lambda s, i: s[i][1] if len(s) > i and s[i][0] == "number" else None
    name = lambda s, i: s[i][1] if len(s) > i and s[i][0] == "name" else None
    simple = lambda s: name(s, 1 if word(s, 0, "LET") else 0) if sign(s, 2 if word(s, 0, "LET") else 1, "=") else None

    screens = [number(s, 1) for _, s in code if word(s, 0, "SCREEN")]
    drawn = {m for m in screens if m != 0}
    mode = drawn.pop() if None not in screens and len(drawn) == 1 else None
    switched = {s[0][1] for _, s in code if word(s, 1, "ON") and s[0][0] == "word"}
    dims = any(word(s, 0, "DIM") for _, s in code)      # without one it may be a part of a program
    asked = [number(s, i + 2) for _, s in code for i in range(len(s)) if word(s, i, "STICK")]
    asleep = bool(asked) and 0 not in asked and None not in asked   # only STICK(0) looks at the joystick
    sticks = {}                                 # variables that only STICK gives a value
    for _, s in code:
        if simple(s):
            at = 3 if word(s, 0, "LET") else 2
            sticks[simple(s)] = sticks.get(simple(s), True) and word(s, at, "STICK") and len(s) == at + 4
        for i in range(len(s)):
            if name(s, i) and (word(s, 0, "INPUT", "READ", "FOR", "SWAP") or word(s, 1, "INPUT")):
                sticks[name(s, i)] = False
    loops = [name(s, 1) for _, s in code if word(s, 0, "FOR")]
    nexts = [v for _, s in code if word(s, 0, "NEXT") for v in ([n for k, n in s if k == "name"] or [None])]
    whiles, wends = ([n for n, s in code if word(s, 0, w)] for w in ("WHILE", "WEND"))
    seen, segment, poked, screen = set(), False, False, False
    pointers = {simple(s) for _, s in code if simple(s) and any(t == ("word", "VARPTR") for t in s)}
    fresh = {}                                  # pointer: the names since then that BASIC had not seen before
    previous = None

    for i, (n, s) in enumerate(code):
        last = code[i + 1:i + 2] == [] or code[i + 1][0] != n
        say = lambda text: found.append((n, text))
        depth = sum((v in ("(", "TAB(", "SPC(")) - (v == ")") for k, v in s if k != "string")
        if depth:
            say(f"a {')' if depth > 0 else '('} is missing")
        first = name(s, 0)
        if first:
            i, level = 1, 0
            if sign(s, 1, "("):
                while i < len(s):
                    level += (s[i][1] in ("(", "TAB(", "SPC(")) - (s[i][1] == ")") if s[i][0] != "string" else 0
                    i += 1
                    if not level:
                        break
            glued = next((w for w in WORD_LIST if first.startswith(w) and len(w) > 2), None)
            if first in OTHER:
                say(f"Mindset BASIC has no {first}")
            elif not sign(s, i, "=") and not (depth and sign(s, 1, "(")):
                say(f"{first} is no word of BASIC" + (f". Put a space after {glued}" if glued else ""))
            elif first.startswith("FOR") and any(t == ("word", "TO") for t in s):
                say(f"{first} is no word of BASIC. Put a space after FOR")
        if s[0][0] == "word" and sign(s, 1, "=") and s[0][1] not in ("DATE$", "TIME$"):
            say(f"{s[0][1]} is a word of BASIC. A variable needs another name")

        if word(s, 0, "SCREEN"):
            screen = True
            if (number(s, 1) or 0) > 7:
                say("SCREEN goes from 0 to 7")
        if word(s, 0, "DIM") and word(s, 1, "OBJECT") and screens and not screen:
            say("set the SCREEN before DIM OBJECT. The size of the picture depends on it")
        for i in range(len(s)):
            sticky = word(s, i, "STICK") and sign(s, i + 1, "(") and sign(s, i + 3, ")")
            if sticky and asleep:
                say("read STICK(0) first. Only that one looks at the joystick")
            if sticky or sticks.get(name(s, i)):
                left, start = i - 1, i + 4 if sticky else i + 1
                right = start
                while sign(s, right, "<", ">", "="):
                    right += 1
                while left >= 0 and sign(s, left, "<", ">", "="):
                    left -= 1
                if (right > start and (number(s, right) or 0) > 1
                        or 0 <= left < i - 1 and (number(s, left) or 0) > 1):
                    say("STICK gives -1, 0 or 1 here, not the large numbers of a PC")
            if word(s, i, "INP") and sign(s, i + 1, "(") and number(s, i + 2) in READS:
                say(READS[number(s, i + 2)])
            if word(s, i, "OBJECT") and (number(s, i + 1) or 0) > 16:
                say("objects have the numbers 1 to 16")
        if word(s, 0, "WAIT") and number(s, 1) == 0x3DA:
            say(READS[0x3DA])

        parts = pieces(s)
        spot = {"LINE": 1, "PSET": 1, "PRESET": 1, "PAINT": 1, "CIRCLE": 2}.get(s[0][1]) if s[0][0] == "word" else None
        if spot and mode in MODES and len(parts) > spot and not word(s, 1, "INPUT"):
            color = parts[spot]
            if len(color) == 1 and (number(color, 0) or 0) >= MODES[mode]:
                say(f"color {number(color, 0)} is too high: SCREEN {mode} has 0 to {MODES[mode] - 1}")
        if word(s, 0, "PLAY"):
            if len(parts) > 4:
                say("PLAY has only four voices")
            for kind, text in s:
                bad = kind == "string" and re.search(r"[EB][+#]|[CF]-", re.sub(r"X[^;]*;", "", text.upper().replace(" ", "")))
                if bad:
                    say(f"PLAY refuses {bad[0]}. Write {NOTES[bad[0]]}")
        if word(s, 0, "SOUND") and "PLAY" in switched:
            say("SOUND waits until the music ends, and with PLAY ON it never does. Use PLAY for the noise too")
        if word(s, 0, "ON") and word(s, 1, "ARRIVAL", "COLLISION", "CLIP", "PLAY", "TIMER") and s[1][1] not in switched:
            say(f"this does nothing without {s[1][1]} ON")

        if word(s, 0, "DEF") and name(s, 1) == "SEG":
            segment, poked = sign(s, 2, "="), False
        if word(s, 0, "POKE") and number(s, 1) == 0x774:
            poked = True
        if word(s, 0, "BLOAD"):
            if segment and not poked:
                say("BLOAD hangs here without POKE &H774,1 before it")
            poked = False

        if word(s, 0, "FOR") and name(s, 1) not in nexts and None not in nexts:
            say(f"FOR {name(s, 1) or '?'} has no NEXT")
        if word(s, 0, "NEXT"):
            for v in [v for k, v in s if k == "name"]:
                if v not in loops:
                    say(f"NEXT {v} has no FOR")
            if len(s) == 1 and not loops:
                say("NEXT has no FOR")
        if word(s, 0, "WHILE", "WEND") and len(whiles) != len(wends) and n == max(whiles + wends):
            say(f"every WHILE needs its WEND: there are {len(whiles)} WHILE and {len(wends)} WEND")
            whiles = wends = []

        names = [v for k, v in s if k == "name"]
        called = name(s, 1) if word(s, 0, "CALL") else None
        for made in fresh.values():
            made += [v for v in names if v not in seen and v != "SEG"]
        seen.update(names)
        if called in pointers:
            at = fresh.get(called)
            if at is None or at[0] not in (n, previous):
                say(f"take the address again right before CALL: {called}=VARPTR(...). BASIC moves its arrays")
            elif len(at) > 1 and dims:
                say(f"{at[1]} is new here, and BASIC then moves its arrays. Use it once before {called}=VARPTR(...)")
        if simple(s) in pointers:
            fresh[simple(s)] = [n]
        if last:
            previous = n
    return found


def to_program(text):
    """Returns the saved program and a list of warnings."""
    out, warnings, lines, bodies = b"\xFF", [], parse(text), {}
    for number, line in lines.items():
        try:
            body = pack_line(line)
        except ToolError as e:
            raise ToolError(f"line {number}: {e}") from None
        following = BASE + len(out) - 1 + 4 + len(body) + 1
        out += (following & 0xFFFF).to_bytes(2, "little") + number.to_bytes(2, "little") + body + b"\0"
        bodies[number] = body
    mistakes = look(bodies)
    for number, body in bodies.items():
        warnings += [f"line {number} uses line {target}, which does not exist" for target in targets(body) if target not in lines]
        warnings += [f"line {number}: {text}" for n, text in mistakes if n == number]
    return out + b"\0\0\x1A", warnings


def targets(body):
    """The line numbers that a line jumps to. ON ERROR GOTO 0 and the like switch something off."""
    pos, found = 0, []
    while pos < len(body):
        c = body[pos]
        if c == 0x22:
            end = body.find(b'"', pos + 1)
            pos = len(body) if end < 0 else end + 1
            continue
        if c in (0x8F, 0x84):
            break
        if c == 0x0E:
            found.append(int.from_bytes(body[pos + 1:pos + 3], "little"))
        pos += 1 + {0x0B: 2, 0x0C: 2, 0x0D: 2, 0x0E: 2, 0x0F: 1, 0x1C: 2, 0x1D: 4, 0x1F: 8}.get(c, 0)
    return [n for n in found if n]


def save(path, data, force):
    if os.path.exists(path) and not force:
        raise ToolError(f"{path} already exists; use --force to replace it")
    with open(path, "wb") as f:
        f.write(data)
    print(f"wrote {path} ({len(data)} bytes)")


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("file", help="a saved program or a text")
    p.add_argument("-o", "--output", help=".bas for a program, anything else for text")
    p.add_argument("--force", action="store_true", help="replace an existing file")
    a = p.parse_args()
    with open(a.file, "rb") as f:
        data = f.read()
    if data[:1] in (b"\xFF", b"\xFE"):
        program, warnings = data, []
    else:
        try:
            data = data.removeprefix(b"\xEF\xBB\xBF").decode("utf-8").encode("cp437")
        except UnicodeDecodeError:
            pass                                # already in the Mindset's own characters
        except UnicodeEncodeError as e:
            raise ToolError(f"the Mindset has no character for {e.object[e.start]!r}") from None
        program, warnings = to_program(data)
    lines = to_text(program)
    for warning in warnings:
        print("warning:", warning)
    if not a.output:
        if data is program:
            print("\n".join(line.decode("cp437") for line in lines))
        else:
            print(f"{len(lines)} lines, {len(program)} bytes as a program")
    elif a.output.lower().endswith(".bas"):
        save(a.output, program, a.force)
    else:
        save(a.output, ("\n".join(line.decode("cp437") for line in lines) + "\n").encode(), a.force)


if __name__ == "__main__":
    run(main)
