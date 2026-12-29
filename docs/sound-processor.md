# Sound Subsystem (CSP & Stereo Module)

[← Back to README](../README.md)

The Mindset Personal Computer features a dedicated **Custom Sound Processor (CSP)** built around an **Intel `i8042` (UPI-41A)** microcontroller running at **12.000 MHz** driving an 8-bit **multiplying R-2R digital-to-analog converter (DAC)** and analog low-pass reconstruction filter.

An optional plug-in **Stereo Sound Module** (rear expansion **Slot 0**, I/O `0x8080–0x80BF`, Module ID **`0x13`**) adds a **second identical `i8042` CSP** running the exact same 2 KB firmware ROM (`253006-001.u16`) concurrently on the second stereo channel — doubling polyphony from up to 6 voices (mono) to **up to 12 voices (stereo)**.

---

## Hardware Architecture

| Parameter | On-Board CSP | Optional Stereo Sound Module |
| :--- | :--- | :--- |
| **Processor** | Intel `i8042` (UPI-41A) | Intel `i8042` (UPI-41A) |
| **Clock Frequency** | `12.000 MHz` (dedicated 12 MHz XTAL) | `12.000 MHz` |
| **Firmware ROM** | 2 KB (`253006-001.u16`, CRC32 `7bea5edd`) | Identical 2 KB ROM (`253006-001.u16`) |
| **I/O Base Address** | `0x82A0–0x82A3` (`+0` Data, `+2` Status/Cmd) | Slot 0 `0x8080–0x80BF` (`+0` Data, `+2` Status/Cmd; returns `0x13` when `module_id_mode = 1`) |
| **DAC Output** | `P1` = 8-bit unsigned waveform (`0x80` center)<br/>`P2` = 8-bit unsigned volume (`0x00..0xFF`)<br/>Multiplying DAC: `s8(P1 - 0x80) × u8(P2)` | Identical multiplying DAC driving the right/stereo channel |
| **Analog Filter** | Multi-pole analog low-pass reconstruction filter suppressing the ~9.6 kHz time-division-multiplexed (TDM) voice-switching carrier | Identical reconstruction filter |

### How Multiplying-DAC TDM Synthesis Works

Rather than summing digital voices in software, the `i8042` firmware time-division-multiplexes (TDM) active voices directly onto `P1` (waveform sample from its internal 256-byte sine lookup table) and `P2` (that voice's linear 8-bit volume) at a high switching rate (~9.6 kHz for 4 voices). The hardware multiplying DAC forms `signed(P1 - 0x80) × unsigned(P2)` (`-32640..+32385`), and the analog reconstruction low-pass filter smooths the TDM carrier into clean, warm multi-voice audio.

---

## CSP Operating Modes

The CSP firmware provides **four operating modes**, selected via `INT EEh / AH = 24h` (`SET SOUND MODE`):

| Mode | `BL` Value | Name | Polyphony | Waveforms & Capabilities |
| :---: | :---: | :--- | :---: | :--- |
| **1** | `1` (`0x01`) | **Music** | **4 voices** | Pure 256-byte sine wave; per-voice Volume, Attack/Decay, and AM; FM & Frequency Ramping on Voices 1 & 2 |
| **2** | `2` (`0x02`) | **Sound Effects / Music** | **3 voices** | All Mode 1 features + **Sine Table Address Mask** (custom waveforms) and **10 kHz LFSR Noise Mask** distortion on Voices 1 & 2 |
| **3** | `4` (`0x04`) | **Max Voice** | **6 voices** | Ramped waveform; single shared volume register for all 6 voices; no modulation |
| **4** | `8` (`0x08`) | **See-Through** | Direct DAC | CPU streams 8-bit PCM directly to the D/A converter (fixed half-volume scale); usable for digitized speech & PCM playback |

> **See-Through Timing Note:** Calling `INT EEh / AH = 26h` (`SOUND DATA`) takes ~22 µs per sample. For sample intervals shorter than 50 µs (e.g., speech playback > 20 kHz), write samples directly to the CSP input data port (`base + 2` per the *Developers Guide*, using the CSP base address returned by `GET MODULE ID TABLE`, `INT EEh / AH = 20h`).

---

## Synthesis Controls & Formulas

### Frequency Control (16-Bit Pitch)

Each voice uses a 16-bit frequency count (`0x0000–0x7FFF`). Values above `0x7FFF` fold back downward in pitch (`0x0000` and `0xFFFF` are the lowest/silent pitches).

| Mode | Frequency Formula (Hz) |
| :---: | :--- |
| **Mode 1** (Music, 4 voices) | $\text{Pitch (Hz)} = \dfrac{\text{Frequency Count}}{6.5536}$ |
| **Mode 2** (SFX/Music, 3 voices) | $\text{Pitch (Hz)} = \dfrac{\text{Frequency Count}}{8.0282}$ |
| **Mode 3** (Max Voice, 6 voices) | $\text{Pitch (Hz)} = \dfrac{\text{Frequency Count}}{6.5536}$ |

### Volume, Attack/Decay, AM, FM & Ramping

- **Volume**: 8-bit linear (`0x00` = silent, `0xFF` = maximum).
- **Attack / Decay Envelopes** (Modes 1 & 2): Every **3.2 ms**, the CSP adds the voice's Attack register to volume until overflow, then switches to Decay and subtracts the Decay register every 3.2 ms until underflow, holding at that level. Attack/Decay auto-disables when complete and must be re-enabled in Modulation Control Register #1 for each new note. *(Mutually exclusive with AM on the same voice.)*
- **Amplitude Modulation (AM)** (Modes 1 & 2): Modulates voice volume with a low-frequency sine wave (`0x00–0x7F`; overrides Volume register; peaks at half maximum volume down to 0):
  $$\text{Modulating Frequency (Hz)} = \frac{\text{AM Frequency Value}}{0.8192}$$
- **Frequency Modulation (FM)** (Modes 1 & 2, Voices 1 & 2): Varies the low byte (`0x00–0xFF`) of the voice's 16-bit frequency count with a sine wave using the same formula (`FM Value / 0.8192`). *(Mutually exclusive with FM Frequency Ramping on the same voice.)*
- **FM Frequency Ramping** (Modes 1 & 2, Voices 1 & 2): Adds a signed 16-bit ramp count to the voice's 16-bit frequency count every **3.2 ms** (bouncing/folding at `0x7FFF` and `0x0000` if left enabled).
- **Sine Table Address Mask** (Mode 2, Voices 1 & 2): Logically ANDs the 8-bit sine-table phase index before lookup. `0xFF` = pure sine wave; `0x3F` ≈ ramp wave at 4× base frequency.
- **Noise Mask** (Mode 2, Voices 1 & 2): ANDs an internal ~10 kHz random byte with the voice's 8-bit Noise Mask, then XORs the result into the high byte of the voice's frequency control register for explosions, percussion, and band-limited noise.

---

### Measured Firmware Behavior

These come from running the real firmware (`253006-001.u16`) in the [Mindset_Rust](https://github.com/thePublicer/Mindset_Rust) emulator. They refine the *Developers Guide* figures above and have not been checked on original hardware.

- **Mode 1 plays about 22 cents flat** with the guide's divisor. Its loop takes 81 cycles, not 80, so the divisor is `6.6355`. Modes 2 and 3 match the guide.
- **Updates come every 32 loops**: 3.2 ms in mode 1 but **3.9 ms in mode 2**, so frequency ramps and envelopes run slower there.
- **Decay subtracts the register value plus one** per update (measured in mode 2).
- **Voices are not equally loud**, because they hold the shared DAC for different times. Approximate share of each loop, in cycles:

| Mode | Loop | V1 | V2 | V3 | V4 | V5 | V6 |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **1** | 81 | 16 | 27 | 15 | 23 | — | — |
| **2** | 98 | 24 | 17 | 55 | — | — | — |
| **3** | 80 | 8 | 14 | 12 | 12 | 12 | 22 |

- **Register writes click**, so update only the registers that change. In mode 3, raise and lower the volume gradually: idle voices rest at one end of the DAC's range.
- **See-Through playback needs a graphics mode.** In character modes the BIOS redraws the screen every frame, which interrupts the samples. `SOUND DATA` then keeps up to about 11,000 samples per second, or 10,000 with separate left and right samples.

---

## CSP 26-Byte Register Table

Each CSP has **26 internal 8-bit registers** updated via `INT EEh / AH = 25h` (`SET SOUND REGISTERS`). A 16-bit bitmask in `BX` (on-board CSP) and/or `CX` (stereo CSP) selects which registers are copied from the table at `ES:SI` (26 bytes for one CSP, or 52 contiguous bytes when updating both).

| Table Byte | `BX`/`CX` Bit | Register Function |
| :---: | :---: | :--- |
| `0` | `0` | **Modulation Control Register #1** (Attack/Decay enables: bit 0=V1, bit 2=V2, bit 4=V3, bit 6=V4; odd bits must be `0`) |
| `1` | `1` | **Modulation Control Register #2** (bit 0–3=V1–V4 AM enable; bit 4–5=V1–V2 FM enable; bit 6–7=V1–V2 FM ramp enable) |
| `2` | `2` | Voice 1 frequency **low byte** |
| `3` | `2` | Voice 1 frequency **high byte** |
| `4` | `3` | Voice 2 frequency **low byte** |
| `5` | `3` | Voice 2 frequency **high byte** |
| `6` | `4` | Voice 3 frequency **low byte** |
| `7` | `4` | Voice 3 frequency **high byte** |
| `8` | `5` | Voice 4 frequency **low byte** *(Mode 1/3)* — or **Voice 1 Noise Mask** *(Mode 2)* |
| `9` | `5` | Voice 4 frequency **high byte** *(Mode 1/3)* — or **Voice 2 Noise Mask** *(Mode 2)* |
| `10` | `6` | Voice 1 volume *(Mode 1/2)* — or **Global volume** *(Mode 3)* |
| `11` | `7` | Voice 2 volume |
| `12` | `8` | Voice 3 volume |
| `13` | `9` | Voice 4 volume *(Mode 1)* |
| `14` | `10` | Voice 1 Attack rate / Voice 1 AM frequency *(Mode 1/2)* — or Voice 5 freq low *(Mode 3)* |
| `15` | `10` | Voice 1 Decay rate *(Mode 1/2)* — or Voice 5 freq high *(Mode 3)* |
| `16` | `11` | Voice 2 Attack rate / Voice 2 AM frequency *(Mode 1/2)* — or Voice 6 freq low *(Mode 3)* |
| `17` | `11` | Voice 2 Decay rate *(Mode 1/2)* — or Voice 6 freq high *(Mode 3)* |
| `18` | `12` | Voice 3 Attack rate / Voice 3 AM frequency *(Mode 1/2)* |
| `19` | `12` | Voice 3 Decay rate *(Mode 1/2)* |
| `20` | `13` | Voice 4 Attack rate / Voice 4 AM frequency *(Mode 1)* — or **Voice 1 Sine Address Mask** *(Mode 2)* |
| `21` | `13` † | Voice 4 Decay rate *(Mode 1)* — or **Voice 2 Sine Address Mask** *(Mode 2)* |
| `22` | `14` | Voice 1 FM ramp low byte / Voice 1 FM frequency |
| `23` | `14` | Voice 1 FM ramp high byte |
| `24` | `15` | Voice 2 FM ramp low byte / Voice 2 FM frequency |
| `25` | `15` | Voice 2 FM ramp high byte |

> † The *Developers Guide* prints bit `14` for byte `21`, but BIOS v1.7 copies it with bit `13` (checked on the real BIOS in [Mindset_Rust](https://github.com/thePublicer/Mindset_Rust)).

> **Note:** When updating the Stereo Module alone (`AL = 2`), `ES:SI` still points to the start of the 52-byte buffer (the BIOS indexes `+26` bytes into `ES:SI` for the stereo CSP's registers).

---

## ROM BIOS Sound Commands (`INT EEh`)

Processor selection in `AL`: **`1`** = On-board CSP, **`2`** = Stereo Module CSP, **`3`** = Both CSPs.

| `AH` | Command | Inputs | Outputs |
| :---: | :--- | :--- | :--- |
| **`24h`** | **Set Sound Mode** | `AL` = CSP select (`1`, `2`, `3`); `BL` = mode (`1`, `2`, `4`, `8`) | None |
| **`25h`** | **Set Sound Registers** | `AL` = CSP select; `BX` = on-board update bitmask; `CX` = stereo update bitmask; `ES:SI` → 26- or 52-byte register table | None |
| **`26h`** | **Sound Data** *(Mode 4)* | `AL` = CSP select; `BL` = on-board DAC byte; `BH` = stereo DAC byte | None |
| **`27h`** | **Stereo Module Check** | None | `AL = 2` if Stereo Sound Module is present, `0` if absent |

---

## System Beeper

Independent of the CSP, the Mindset also includes a simple internal system beeper (used for `CTRL-G` / `BEL`, keyboard buffer full, and alerts when no TV/external speaker is attached), controlled via `INT EEh`:
- `AH = 36h`: Enable/Disable Beeper (`AL = 1` enable, `0` disable)
- `AH = 37h`: Check Beeper Enable (`AL = 1` enabled, `0` disabled)
- `AH = 38h`: Set Beeper On/Off (`AL = 1` on, `0` off — only sounds if enabled)

---

## See Also

- [Music Guide](music-guide.md): tunes in BASIC, MIDI files, and music in a game
- [Hardware Architecture](hardware-architecture.md)
- [ROM BIOS Reference](bios-reference.md)
