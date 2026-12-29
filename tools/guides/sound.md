# Sound

[← All tools](../README.md)

Notes, sound effects, songs, MIDI files, digitized sound and stereo. New to music on the Mindset? Start with the [Music Guide](../../docs/music-guide.md). Run the commands in the `tools` folder.

`-o` picks the output by extension: `.wav` (preview), `.com` (runs on the Mindset), or `.h` and `.asm` (register table for C and assembly; not for digitized sound).

```bash
./makesound.py tone A4 --seconds 2 -o a4.wav
./makesound.py sfx --list
./makesound.py pcm voice.wav --rate 8000 -o voice.com
```

Digitized sound uses See-Through mode. A `.COM` holds about 8 seconds at 8000 Hz; the fastest rate is 11000. The screen goes blank while it plays.

## Sound playground

Open `playground.html` in a web browser, or choose it on the start page, `start.html`. It works offline, straight from your copy of this folder, or [online](https://thepublicer.github.io/mindset_computer_doc/tools/playground.html).

- **Sound effect**: start from a built-in effect, then change its pitch, volume, slide, wobble and noise. Extra steps change the sound partway through.
- **Song**: type a [song](#song-files) or add notes from the on-screen keyboard.
- **MIDI**: on the *Song* tab, open a `.mid` file or drop it on the page. See [below](#midi-files-in-the-browser).
- **BASIC**: open a `.bas` program the same way to get [its music](#music-from-a-basic-program).

It saves the same `.COM`, `.WAV`, `.ASM` and `.H` files as `makesound.py`, plus `.TXT` songs that `makesound.py song` can read, [`.BAS` programs](#tunes-for-basic) and, for songs, `.MID` files for music programs. The page address holds your current sound, so you can bookmark or share it.

## MIDI files

```bash
./makesound.py song tune.mid --play
./makesound.py song tune.mid -o tune.com
./makesound.py song tune.mid --mode 3 --channels 1,2,4 --transpose 12 -o tune.com
```

The Mindset has four sine voices (`--mode 1`) or six harsher ones without individual volume (`--mode 3`). When a song needs more, the highest and lowest notes are kept, and the tool reports how many others were left out or cut short. Picking the important `--channels` often sounds better. Drums (channel 10), instruments and pitch bends are ignored.

### MIDI files in the browser

The [Sound Playground](#sound-playground) reads MIDI files too, with the same settings: voices, semitones, fade and channels. You hear each change with *Play*, and the picture shows which notes were kept. The saved `.COM` is the same as from `makesound.py`, apart from the title inside it. Only stereo is missing.

**Edit as song text** turns the file into a [song](#song-files) that you can change by hand. *Save .TXT* writes the same text. Three things to know:

- All notes get one volume, because a song has only one.
- It uses `tempo 899.1`, where one beat is 4 frames. That keeps the timing exact, but a quarter note is not one beat.
- For a tune that plays together with sound effects, change `mode 1` to `mode 2` and delete the lines of voice 4, which mode 2 does not have, and of voice 1, which the effects need. Then listen: a voice you delete takes its notes with it.

### Tunes for BASIC

On the *Song* tab, *For BASIC* turns the song or the open MIDI file into a program for the Mindset's own GW-BASIC. *Copy* it into the [BASIC Editor](programming.md#basic-editor-in-the-browser), or use *Save .BAS*: a plain text file that BASIC reads with `LOAD`.

| Program | What it does | Use it for |
| :--- | :--- | :--- |
| All voices, BASIC waits | Plays up to four voices once. `Esc` stops it after the current line | Title screens |
| Melody only, plays during a game | Repeats one voice while your program goes on | Games |

**In your own game**, keep the lines from 9000 on, and call `GOSUB 9000` once. `PLAY OFF` ends the music. Your own `DATA` must be read before that, or use `RESTORE` with a line number after it.

What gets lost:

- **More than four notes at once.** The highest and lowest stay, as in the other files. The melody takes the highest note of a MIDI file, or the first voice of a song. If it picks the wrong ones, turn off channels.
- **Fading**, and the volume of single notes. Each voice has one volume.
- **Small differences in time.** Notes move to the nearest step that BASIC can write. The line next to *Copy* says how far, if it is more than 5 ms.
- **Notes below C2 or above D#8** move by an octave.

Why only one voice during a game? In BASIC, a tune for several voices in the background [comes out wrong](../../docs/basic-guide.md#sound) when more notes are added.

### Music from a BASIC program

Open a `.BAS` file on the *Song* tab, saved by the Mindset or as plain text. You can hear its music, save it as `.MID`, or choose *Edit as song text*.

The page follows the program as BASIC would, with its loops, `DATA`, variables and subroutines, and writes down every `PLAY` and `SOUND`. It draws nothing, and it does not wait. A tune that repeats is written down once.

**Part** lets you choose, if there is more than one:

- *From the start* is what you hear when you run the program and press the space bar.
- *Line 600* and so on are subroutines that make other sounds, such as the effects of a game.

What it cannot do:

- **Sounds that depend on the player.** The page says how many `PLAY` and `SOUND` lines it did not reach. To get those, play the program in the emulator and [record the notes](#record-what-the-mindset-plays).
- **Pauses.** `FOR I=1 TO 1000:NEXT` takes no time here. Rests in `PLAY`, and `SOUND` with volume 0, are kept.
- **Pitches between two notes.** A `SOUND` gets the nearest note, so a slide becomes a scale.
- **Programs saved with `,P`.** Save them without it.

### Record what the Mindset plays

The emulator can write down the notes of any program: games, cartridges, BASIC or machine code. It reads them from the memory of the sound chip, so it does not have to guess them from the sound.

- **In the browser**: open the [Mindset Emulator](https://thepublicer.github.io/mindset_computer_doc/tools/emulator.html), and click **Record notes**. Play, then click **Stop and save**.
- **Mindset_Rust on your computer**: add `--midi tune.mid`. The file is written when you leave. This needs version 0.1.5 or later.

You get a `.mid` file with one channel for each voice. It starts at the first note. With the stereo module, its voices are channels 7 to 9 and 11 to 13, on the right. Open the file in the Sound Playground, or in any music program.

- Noise becomes a snare drum on channel 10, because MIDI has no pitch for it.
- Digitized sound has no notes, so it is left out.
- A slide becomes a row of short notes.
- Fades are not kept. A note gets the volume of its loudest moment.
- The file always says 120 beats per minute, since the chip knows no beat. The notes are at the right time, but not on the bar lines of a music program.

## Stereo

The optional Stereo Sound Module is a second sound chip that plays on the right, so stereo songs have eight voices, or twelve in mode 3.

```bash
./makesound.py song tune.mid --stereo -o tune.com          # follows the MIDI file's panning
./makesound.py pcm music.wav --stereo --rate 10000 -o music.com
./makesound.py sfx siren --side both -o siren.com          # left, right or both
```

In a song file, add a line saying `stereo`; voices 5-8 (7-12 in mode 3) are then on the right. Programs check for the module and play only the left side without it. Stereo digitized sound takes twice the space and reaches 10000 samples per second. The browser playground is mono.

## Song files

```
mode 1            ; 1 = four sine voices, 2 = three, 3 = six ramp-wave voices
tempo 132         ; beats per minute
volume 210        ; 0-255
decay 1 2.0       ; voice 1 fades by 2 volume steps per frame (modes 1 and 2)

1: E4 E4 F4/2 | G4/.5 R/.5 Bb3
2: C4/4
```

A note is `NAME/BEATS`; the length defaults to 1 beat and `R` is a rest. Bars (`|`) are ignored, `;` starts a comment, and repeated lines for a voice continue it. Lengths are rounded to 1/60 second.

**Music and sound effects at the same time** need the same mode, and effects use mode 2. Write such a song with `mode 2`, and leave voice 1 to the effects. [Your Third Game](../../docs/third-game.md#a-tune-and-effects-together) shows a routine that plays both.
