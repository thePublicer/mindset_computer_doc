# Music Guide

[← Back to README](../README.md)

How to get music out of a Mindset: type a tune, use a MIDI file, play it in your own game, or write down what another program plays. You do not have to read notes for most of it.

| You want to | Go to |
| :--- | :--- |
| Hear something in one minute | [First Tune](#first-tune) |
| Write a tune yourself, in BASIC | [Four Voices in BASIC](#four-voices-in-basic) |
| Use a MIDI file | [From a MIDI File](#from-a-midi-file) |
| Have music in a game | [Music in a Game](#music-in-a-game) |
| Use more than four voices, or two speakers | [Six, Eight or Twelve Voices](#six-eight-or-twelve-voices) |
| Get the notes out of a game or a BASIC program | [Back to MIDI](#back-to-midi) |

---

## What the Sound Chip Can Do

The Mindset has a chip of its own for sound. It goes on playing by itself, so music costs your program very little time. It works in one of four ways, and all voices share the same one:

| Mode | Voices | Sounds like | Good for |
| :---: | :---: | :--- | :--- |
| 1 | 4 | Soft and pure, like a flute. Each voice has its own volume and can fade | Most music. BASIC's `PLAY` uses it |
| 2 | 3 | The same, and noise on two voices | Games with music and effects |
| 3 | 6 | Harsher, like a cheap organ. One volume for all | Music with many notes |
| 4 | – | Whatever you recorded | Speech, short samples |

There are no instruments. What makes a tune sound like a piano or an organ is only how a note starts and fades.

The sound comes out of the sockets at the back, not from the small beeper inside. [No music?](troubleshooting.md)

---

## First Tune

**Without a Mindset:** open the [Sound Playground](https://thepublicer.github.io/mindset_computer_doc/tools/playground.html), click *Song* and then *Play*. Change a note and play it again.

**In the Mindset's BASIC:**

```basic
10 PLAY "T140 O2 L4 EEFG GFED CCDE E.D8D2"
```

`T140` is the speed: 140 quarter notes in a minute. `O2` is the octave, `L4` makes every note a quarter. A dot makes a note half as long again, and `D8` is a short D. Spaces do not count.

| Write | Meaning |
| :--- | :--- |
| `C D E F G A B` | The notes. `C#` or `C+` is higher by one key, `D-` lower |
| `O2` | Octave 2. Its C is **middle C**, and `O3 A` is 880 Hz |
| `<` `>` | One octave down or up from here on |
| `L8` | All notes are eighths, until the next `L` |
| `C2`, `C16` | Only this note is a half or a sixteenth |
| `P4` | Silence for a quarter |
| `T120` | Speed |
| `V200` | Volume, 0 to 255. [Different with `QS1` to `QS7`](#how-a-note-fades) |
| `ML`, `MN`, `MS` | Notes joined, normal, or short. They sound for all, 7/8 or 3/4 of their time |
| `MB`, `MF` | Play in the background, or wait for the end |
| `QS0` to `QS7` | How a note fades, see below |

---

## Four Voices in BASIC

`PLAY` takes up to four texts, one for each voice:

```basic
10 M$="T140 V255 QS2 O2 L4 EEFG GFED CCDE E.D8D2 EEFG GFED CCDE D.C8C2"
20 B$="T140 V110 O1 L2 CG <G>G CG <G>G CG <G>G CG <G>C"
30 C$="T140 V80 MS O2 L4 P4GP4G P4GP4G P4GP4G P4GP4G P4GP4G P4GP4G P4GP4G P4GP4E"
40 PLAY M$,B$,C$
50 PRINT "DONE"
```

`M$` is the melody, `B$` the bass, and `C$` adds a note on every second beat. That is a good plan for most tunes: melody, bass, and something short in between. The melody fades like a piano (`QS2`), and the other two stay quiet behind it.

- **Every voice has its own speed, octave and volume.** `T140` in the first text does nothing for the second, so write it in each one. `QS` belongs to one voice, too. They also stay for the next `PLAY`.
- **Voice 2 is the loudest.** With the same `V`, it is about 1.7 times as strong as the others. Give the bass or the accompaniment a lower `V` there, or put the melody on it.
- **Begin a new `PLAY` for each part of a long tune.** Voices drift apart a little: here, the bass is 1/30 second late after 12 seconds. A new `PLAY` starts them together.
- **The highest note is `O6 D#`.** Higher ones come out at that pitch.

### How a note fades

`QS` gives a voice its character. We measured a long note at `V255`:

| | You can hear it for | Sounds like |
| :---: | :--- | :--- |
| `QS0` | As long as you wrote | Organ. This is the normal one |
| `QS1` | 0.8 seconds | A soft bell |
| `QS2` | 0.4 seconds | Piano |
| `QS3` | 0.25 seconds | Guitar |
| `QS4` | 0.15 seconds | Plucked string |
| `QS5` | 0.1 seconds | Wood block |
| `QS6`, `QS7` | Less than 0.05 seconds | A click with a pitch, for rhythm |

The names in the last column are only a comparison: all eight are the same pure tone.

> **`V` means something else with `QS1` to `QS7`.** It is where the note starts. From there it swells to **full** loudness, and then it fades. So a small `V` does not make it quieter. `QS1 V10` swells for 0.8 seconds and fades for just as long, like a bowed string. For a quiet voice use `QS0`, with `MS` if it should be short.

More about `PLAY` and `SOUND`, and what goes wrong: [Mindset BASIC Guide](basic-guide.md#sound).

---

## From a MIDI File

1. Open the [Sound Playground](https://thepublicer.github.io/mindset_computer_doc/tools/playground.html), choose *Song*, and drop a `.mid` file on the page.
2. Click *Play*. The picture shows which notes were kept.
3. Too thin or too messy? Turn off channels. **This helps more than anything else.** Keep the melody and the bass, then add one more.
4. Save it:

| Save as | To get |
| :--- | :--- |
| `.COM` | A program that plays it on the Mindset |
| `.BAS` | A program for the Mindset's BASIC, for up to four voices |
| `.ASM`, `.H` | The tune for your own program |
| `.TXT` | The song as text, to change by hand |

**What to expect.** Drums, instruments and pitch bends are ignored. When more notes sound than there are voices, the highest and lowest stay. So piano pieces, hymns, chorales and old game music work well. A pop song with 12 tracks needs your help in step 3.

On the command line, [`makesound.py`](../tools/guides/sound.md#midi-files) does the same:

```bash
tools/makesound.py song tune.mid --channels 1,2,4 -o tune.com
```

---

## Music in a Game

**In BASIC**, let one voice play in the background, and start it again when it ends:

```basic
10 T$="MB T140 O2 L8 CEGEFAGE CEGEFAGE16.P64"
20 CLS:PLAY T$:ON PLAY(1) GOSUB 100:PLAY ON
30 N=N+1:LOCATE 5,5:PRINT N:IF INKEY$="" THEN 30
40 PLAY OFF:END
100 PLAY T$:RETURN
```

Line 30 is your game. Use **one voice only**: with more, notes are cut short and the program gets slow. End the tune with a short rest, `P64`, because the last thing in it gets lost at each repeat. The Sound Playground writes such a program under *For BASIC*, as *Melody only, plays during a game*. [Your Second BASIC Game](second-basic-game.md) uses one.

**In assembly or C**, save the tune as `.ASM` or `.H`. It is a list: at this picture, change these registers. Your game looks at it once for every picture, 60 times a second, and hands the changes to the BIOS.

- **One tone** is a few lines: [assembly](bios-cookbook.md#play-a-tone), [C](c-cookbook.md#play-a-tone).
- **A tune and effects together:** write the song in mode 2 and leave voice 1 to the effects. [Your Third Game](third-game.md#a-tune-and-effects-together) shows how one routine plays both.

---

## Six, Eight or Twelve Voices

| Voices | How | Command |
| :---: | :--- | :--- |
| 6 | Mode 3. Harsher, and all equally loud | `makesound.py song tune.mid --mode 3 -o tune.com` |
| 8 | Mode 1 with the Stereo Module, four on each side | `makesound.py song tune.mid --stereo -o tune.com` |
| 12 | Mode 3 with the Stereo Module | `makesound.py song tune.mid --mode 3 --stereo -o tune.com` |

The Sound Playground can do six, but not stereo. The Stereo Module is a second sound chip in a slot at the back. Few machines have one, so let your program check for it. Programs from `makesound.py` do, and play only the left side without it.

BASIC always has four voices. For more, run a `.COM` program.

---

## Back to MIDI

| From | Do this |
| :--- | :--- |
| A BASIC program | Open the `.BAS` file in the Sound Playground. It follows the program and finds its music. *Save .MID* |
| Any game or program, in the browser | [Mindset Emulator](https://thepublicer.github.io/mindset_computer_doc/tools/emulator.html): *Record notes*, play, *Stop and save* |
| Any program, with Mindset_Rust | Start it with `--midi tune.mid` |

Open the `.mid` file in any music program. Noise becomes a drum, and a slide becomes a row of short notes. [What gets lost](../tools/guides/sound.md#record-what-the-mindset-plays).

> The music of a game belongs to whoever wrote it. Ask before you publish it.

---

## When It Sounds Wrong

| What you hear | Why, and what to do |
| :--- | :--- |
| Nothing | Check the socket and the volume. In BASIC, `V0` stays until the next `V` |
| One voice is much slower | It has no `T` of its own |
| One voice drowns the others | Voice 2 is louder. Lower its `V`, with `QS0`: with the others, [`V` does not make it quieter](#how-a-note-fades) |
| Clicks between notes | Use `MN` and not `ML`, or a `QS` that fades |
| Notes are missing in a MIDI file | Too many at once. Turn off channels, or use mode 3 |
| The top notes are all the same | They are above D#8. Move the tune down one octave |
| A sound is cut off in BASIC | A `PLAY` came right after a `SOUND`. [What to do](basic-guide.md#sound) |
| The whole tune is a little flat | In mode 1 the chip plays about a fifth of a halftone low. You notice it only next to another instrument |

---

## What Has Been Tested

- The BASIC programs on this page were run in Mindset_Rust with Mindset GW-BASIC 2.01. We recorded the notes of the first two and compared them with what is written here, the second one on BIOS 1.07 and 2.10.
- The speed of each voice, the octaves, `ML`, `MN`, `MS`, the loudness of the four voices and the times of `QS0` to `QS7` were measured in such recordings, on BIOS 1.07.
- MIDI files, stereo and recording: see [what was tested](../tools/guides/tested.md).
- **Nothing here was compared with a real Mindset.** Loudness and tone also depend on its analog parts, and those can differ from the emulator.

---

## See Also

- [Start Here: BASIC](basic-start.md): all guides and tools for BASIC, in order
- [Sound tools](../tools/guides/sound.md): everything the Sound Playground and `makesound.py` can do
- [Sound Subsystem](sound-processor.md): the chip and all its registers
- [BASIC Cookbook](basic-cookbook.md#sound-effects): short sound effects
