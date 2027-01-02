# System Configuration, NVRAM & Real-Time Clock

[← Back to README](../README.md)

The Mindset stores its user settings, real-time clock (RTC), and wake-up alarm inside **32 bytes of internal RAM** in the System Controller MCU (**Intel `i8042`** at `7.159091 MHz`, I/O ports `0x8280–0x8283`). Unlike later PC/AT machines, the Mindset has **no CMOS battery** — instead, the power supply keeps the `i8042` alive on a **trickle charge** as long as the power cord stays plugged into the wall.

---

## Opening System Configuration

Press **`Alt + Sys Config`** on a real Mindset keyboard (or **`Alt + F11`** in `Mindset_Rust`) to open the built-in ROM **Mindset System Configuration** screen. From there you can change:

- **Program Load Priority** — the order in which the BIOS tries Cartridge 1, Cartridge 2, and Floppy Disk `A:` at startup
- **Display Type** — TV vs. Monitor (BIOS 1.07 only; BIOS 2.10 on Mindset II removes this choice)
- **Screen Position** — horizontal (`X`) and vertical (`Y`) offset of the active picture within the border
- **System Beeper** — enable or disable the internal beeper
- **Time, Date, and Wake-Up Alarm**

> **Unplugging resets settings:** Because there is no battery, unplugging the Mindset (or losing wall power) erases the 32 bytes in the `i8042`. On the next power-on, the BIOS detects bit 5 of byte `0x1D` = `0`, reports **`Power Fail`**, marks the clock invalid, and reloads the factory defaults (`0x34` configuration byte, `0x6D` screen position).

---

## Complete 32-Byte NVRAM & RTC Map

The 32 bytes live in `i8042` internal `RAM[0x20–0x3F]` (offsets `0x00–0x1F` in a 32-byte `.nvram` file). There is **no checksum**.

| `i8042` RAM | `.nvram` Offset | `i8042` Cmd | Contents / Default |
| :---: | :---: | :---: | :--- |
| `0x21` | `0x01` | `0x81` | **Clock Status**: bit `0` = `1` means clock is not set / invalid |
| `0x22` | `0x02` | `0x82` | **Seconds** (binary `0–59`) |
| `0x23` | `0x03` | `0x83` | **Minutes** (binary `0–59`) |
| `0x24` | `0x04` | `0x84` | **Hours** (binary `0–23`, 24-hour clock) |
| `0x25` | `0x05` | `0x85` | **Day of Week** (`1–7`, `1` = Sunday) |
| `0x26` | `0x06` | `0x86` | **Day of Month** (`1–31`) |
| `0x27` | `0x07` | `0x87` | **Month** (`1–12`) |
| `0x28` | `0x08` | `0x88` | **Year** (`0–99`, e.g., `84` = 1984) |
| `0x29–0x2B` | `0x09–0x0B` | `0x89–0x8B` | **Alarm Time**: seconds (`0x09`), minutes (`0x0A`), hours (`0x0B`) |
| `0x3D` | `0x1D` | `0x9D` | **System Configuration Byte** (default **`0x34`**) |
| `0x3E` | `0x1E` | `0x9E` | **Default Screen Position** (default **`0x6D`**; high nibble = `Y`, low nibble = `X`) |

### System Configuration Byte (`0x1D`, Default `0x34`)

| Bits | Meaning |
| :---: | :--- |
| **`1:0`** | **Cartridge 1 (Left) boot priority**: `0` = 1st, `1` = 2nd, `2` = 3rd, `3` = never |
| **`3:2`** | **Cartridge 2 (Right) boot priority**: `0` = 1st, `1` = 2nd, `2` = 3rd, `3` = never *(floppy disk gets the remaining turn)* |
| **`4`** | **Display type**: `1` = TV, `0` = Monitor *(ignored / not offered in BIOS 2.10)* |
| **`5`** | **Settings valid**: `1` = valid; `0` = triggers `Power Fail` and reloads factory defaults |
| **`6`** | **Beeper enable**: `1` = on, `0` = muted |
| **`7`** | Unused by BIOS 1.07 / 2.10 |

*(Default `0x34` = `0011_0100b`: Cart 1 = 1st, Cart 2 = 2nd, Disk = 3rd, TV mode, settings valid, beeper off.)*

### Default Screen Position (`0x1E`, Default `0x6D`)

- High nibble (`bits 7:4`) = **Y offset** (`0–15`), low nibble (`bits 3:0`) = **X offset** (`0–15`).
- The factory default `0x6D` (`Y = 6, X = 13`) shifts the picture noticeably right of center in `Mindset_Rust` (where true center is `0x77`), likely tuned for 1984 NTSC televisions.
- Programs can also adjust screen position at runtime with `INT EEh / AH = 03h` (*Set Screen Position*) and read it with `AH = 04h`.

---

## Editing `.nvram` Files for Emulators

Use [`tools/nvram.py`](../tools/guides/bios-and-testing.md#saved-settings) to inspect or edit a 32-byte `.nvram` file without navigating the System Configuration screen:

```bash
python3 tools/nvram.py mindset.nvram
```

This is especially handy for setting boot order (e.g., booting directly from Cartridge 1 or Floppy `A:`), switching TV vs. Monitor mode, or centering the screen to `0x77`.

---

## Timed Wake-Up & Software Power-Off

The System `i8042` controls the main power relay on `P2[2]`:

- **Software Power-Off:** Calling **`INT EEh / AH = 21h`** (*Set Power Off*) switches off the main power supply while keeping the `i8042` trickle charge active.
- **Timed Wake-Up:** Setting an alarm time (`INT EEh / AH = 11h`) and enabling wake-up (`INT EEh / AH = 08h`, bit 1 = `1`) lets the `i8042` turn the Mindset back on automatically at the scheduled time.
- **Rear Module Wake-Up:** A rear expansion module (such as a modem receiving a ring) can also wake the Mindset by pulling its wake-up pin low (pin 31 on Mindset's schematics; the *Developers Guide* says pin 7).

---

## Programming the RTC & Alarm (`INT EEh`, `AH = 08h–12h`)

| `AH` | Function | Parameters / Return Values |
| :---: | :--- | :--- |
| `08h` | **Enable Wake-Up / Alarm** | `AL` bit 1 = wake-up enable (not tried), bit 2 = alarm IRQ enable |
| `09h` | **Get Wake-Up / Alarm Status** | Out: `AL` = current enable flags |
| `0Ah` | **Set Clock Status** | `AL` = `0` valid, `1` invalid |
| `0Bh` | **Get Clock Status** | Out: `AH` = `0` valid, `1` invalid (power fail) |
| `0Ch` | **Read Time** | Out: `CL` = hour (`0–23`), `BH` = min (`0–59`), `BL` = sec (`0–59`) |
| `0Dh` | **Set Time** | In: `CL` = hour, `BH` = min, `BL` = sec |
| `0Eh` | **Read Date** | Out: `CH` = year (`0–99`), `CL` = month (`1–12`), `BH` = day (`1–31`), `BL` = weekday (`1–7`) |
| `0Fh` | **Set Date** | In: `CH` = year, `CL` = month, `BH` = day, `BL` = weekday |
| `10h` | **Read Alarm** | Out: `CL` = hour, `BH` = min, `BL` = sec |
| `11h` | **Set Alarm** | In: `CL` = hour, `BH` = min, `BL` = sec |
| `12h` | **Set Alarm ISR** | `ES:BX` = `FAR` callback (`0000:0000` disables) |

### Example: Registering an RTC Alarm Callback (Assembly)

> **Calling Convention Warning:** The BIOS invokes your alarm handler with a **`FAR CALL`**, so it **must return with `RETF`** (not `IRET`), and you **must clear it back to `0000:0000`** before exiting your program!

```nasm
        ; 1. Install alarm callback
        push    cs
        pop     es
        mov     bx, alarm_isr
        mov     ah, 12h
        int     0EEh

        ; 2. Set alarm time (e.g., 12:30:00)
        mov     cl, 12          ; hour
        mov     bh, 30          ; minute
        mov     bl, 0           ; second
        mov     ah, 11h
        int     0EEh

        ; 3. Enable alarm interrupt (bit 2 = 04h)
        mov     ax, 0804h
        int     0EEh
        ...

        ; Before exiting: disable alarm & clear ISR
        mov     ax, 0800h
        int     0EEh
        xor     bx, bx
        mov     es, bx
        mov     ah, 12h
        int     0EEh
        ...

alarm_isr:
        ; handle alarm event (preserve registers you modify)
        retf                    ; MUST be RETF, not IRET
```

---

## What Has Been Checked

- **The alarm example** ran in Mindset_Rust 0.1.9 on BIOS 1.07 and 2.10, on 1 January 2027. With the clock set to 12:29:57, the alarm came, and was off again at the end.
- The map of the 32 bytes and the settings were read from the code of both versions, and `nvram.py` uses them.
- **Not tried:** switching the computer on by alarm or by a module, and anything on a real Mindset.

---

## See Also

- [Peripherals, MCUs & Storage](peripherals-and-storage.md#system-controller-mcu-i8042--7159-mhz)
- [BIOS Walkthrough](bios-walkthrough.md)
- [ROM BIOS Reference](bios-reference.md)
- [Saved Settings Tool (`nvram.py`)](../tools/guides/bios-and-testing.md#saved-settings)
