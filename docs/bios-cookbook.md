# BIOS Cookbook

Short pieces of assembly to copy into your own program: draw, write, move, make a sound, read the mouse. Each one uses the Mindset's own calls, `INT EFh` for graphics and `INT EEh` for the rest. What every call does is in the [BIOS Reference](bios-reference.md).

**See them run:** the [cookbook disk](../tools/guides/cartridges.md#the-cookbook-disk) shows all 16 from a menu, with their sources. You can [download it](https://github.com/thePublicer/mindset_computer_doc/releases/download/cookbook-1.0/cookbook.img).

New to all this? Start with [Your First Game](first-game.md).

| Draw | Move and react | Sound, time and data |
| :--- | :--- | :--- |
| [A box](#a-box) | [Move something smoothly](#move-something-smoothly) | [Play a tone](#play-a-tone) |
| [Dots and lines](#dots-and-lines) | [Draw behind the scenes](#draw-behind-the-scenes) | [Beep](#beep) |
| [A triangle and a circle](#a-triangle-and-a-circle) | [Did two things touch?](#did-two-things-touch) | [Read the clock](#read-the-clock) |
| [Text, the quick way](#text-the-quick-way) | [Read the mouse](#read-the-mouse) | [Talk over the cable](#talk-over-the-cable) |
| [Text at any place](#text-at-any-place) | [Read the joystick](#read-the-joystick) | [A file on a RAM cartridge](#a-file-on-a-ram-cartridge) |
| [A sprite](#a-sprite) | | |

---

## The Frame

Every example goes into this program. It switches to 320×200 with 16 colors, runs the example, waits for a key and goes back to MS-DOS.

<!-- frame -->
```asm
        org     100h
        cld
        mov     ax,0002h                ; 320x200, 16 colors
        int     0EFh
        mov     bx,colors               ; after 00h all colors but 0 are white
        mov     cx,16                   ; 16 colors,
        xor     dx,dx                   ; from color 0 on
        mov     ax,0A00h                ; the border gets color 0
        int     0EFh

; --- code goes here ---

        mov     ah,0                    ; wait for a key
        int     16h
        mov     ax,0003h                ; back to text
        int     10h
        mov     ax,4C00h                ; the end
        int     21h

        align   2
colors  dw      00000h, 010C0h, 02018h, 030D8h, 04003h, 050C3h, 0601Bh, 070DBh
        dw      08049h, 091C0h, 0A038h, 0B1F8h, 0C007h, 0D1C7h, 0E03Fh, 0F1FFh

; --- data goes here ---
```

1. Put the part of the example **above** `; data` at "code goes here".
2. Put the part **below** `; data` at "data goes here".
3. Build it with `yasm -f bin prog.asm -o prog.com`, or with `nasm` in the same way.
4. Copy it to a disk with the [Disk Builder](https://thepublicer.github.io/mindset_computer_doc/tools/diskbuilder.html), or make a cartridge with the [Cartridge Builder](https://thepublicer.github.io/mindset_computer_doc/tools/cartbuilder.html).

Three rules hold for all drawing calls:

- `ES:BX` points to a list. The list starts at an even address, which is why the data has `align 2`.
- `SI` and `DI` are added to every x and y. Set them to 0 if you do not need them.
- The call comes back before the drawing is finished. Wait with `18h` before you change the list, the picture or the screen yourself.

---

## A Box

```asm
        mov     bx,boxes
        mov     cx,2                    ; two boxes
        xor     si,si
        xor     di,di
        mov     ax,0900h
        int     0EFh

; data
        align   2
boxes   dw      0EEEEh, 40,30, 100,60   ; color 14: x, y, width, height
        dw      09999h, 180,100, 80,80  ; color 9
```

The color fills the whole word: color 14 (`E`) is `EEEEh`. Two different digits make a pattern: `E0E0h` gives stripes.

---

## Dots and Lines

```asm
        mov     bx,dots
        mov     cx,3                    ; three dots
        xor     si,si
        xor     di,di
        mov     dh,0EEh                 ; the color is in dh
        mov     ax,0C00h
        int     0EFh
        mov     bx,corners
        mov     cx,4                    ; four points: three lines
        mov     dx,0AA00h               ; dh = AA: color 10. dl = 0: joined
        mov     ax,0D00h
        int     0EFh

; data
        align   2
dots    dw      20,20, 30,20, 40,20     ; x, y
corners dw      60,40, 260,40, 160,150, 60,40
```

With `DL` = 1, every two points make a line of their own.

---

## A Triangle and a Circle

```asm
        mov     bx,corners
        mov     cx,3                    ; three corners
        xor     si,si
        xor     di,di
        mov     dx,0CCCCh               ; color 12
        mov     ax,1900h
        int     0EFh
        mov     bx,circle
        mov     cx,1
        mov     dx,0BBBBh               ; color 11
        mov     ax,1A00h                ; 1Bh draws only the outline
        int     0EFh

; data
        align   2
corners dw      80,30, 140,150, 20,150
circle  dw      230,100                 ; the center
        dw      60,50                   ; radius across and down
        dw      0,0, 0,0                ; all of it
```

- The dots of the screen are not square. A round circle needs a height of 5/6 of its width.
- Two different colors in `DL` and `DH` are mixed dot by dot.

---

## Text, the Quick Way

```asm
        mov     ah,2                    ; put the cursor
        mov     bh,0
        mov     dx,0A0Ch                ; on line 10, column 12
        int     10h
        mov     si,hello
        mov     cx,hello_end-hello
        mov     bx,000Eh                ; color 14
        mov     ah,0
        int     0EEh

; data
hello   db      'Hello, Mindset!'
hello_end:
```

In 320×200 there are 40 letters on a line and 25 lines.

---

## Text at Any Place

The quick way only writes in columns of 8 dots. `21h` writes anywhere and leaves the background alone, but it needs a font with all letters side by side. This makes one from the letters in the ROM.

```asm
        mov     ah,25h                  ; where are the letters?
        int     0EFh                    ; es:si
        add     si,32*8                 ; from the space on
        mov     di,letters
        mov     dx,96                   ; 96 letters
tx_char:
        mov     cx,8                    ; of 8 lines
tx_line:
        mov     bl,[es:si]              ; 8 dots, one bit each
        inc     si
        mov     bh,4                    ; become 4 bytes
tx_byte:
        xor     al,al
        shl     bl,1
        jnc     tx_1
        or      al,0F0h                 ; the left dot
tx_1:   shl     bl,1
        jnc     tx_2
        or      al,0Fh                  ; the right dot
tx_2:   mov     [di],al
        inc     di
        dec     bh
        jnz     tx_byte
        add     di,384-4                ; one line down
        loop    tx_line
        sub     di,384*8-4              ; the next letter
        dec     dx
        jnz     tx_char

        push    ds
        pop     es
        mov     [font+10],ds
        mov     bx,font                 ; use it
        mov     ah,1Fh
        int     0EFh
        mov     ax,0200h                ; color 0 of the letters
        mov     bx,0100h                ; stays see-through
        int     0EFh
        mov     [text+8],ds
        mov     bx,text
        mov     cx,0100h                ; ch: one text
        mov     dx,00CCh                ; dl: color 12, dh: to the right
        xor     si,si
        xor     di,di
        mov     ax,2100h
        int     0EFh
        mov     ah,18h                  ; wait until it is done
        int     0EFh
        mov     ax,0200h                ; back to normal
        xor     bx,bx
        int     0EFh

; data
        align   2
font    db      0, 0                    ; all letters are equally wide
        dw      8, 8                    ; width and height
        dw      384                     ; bytes in a line of the picture
        dw      letters, 0              ; where it is
        db      32, 127                 ; first and last letter
text    dw      83, 57                  ; x, y
        dw      15                      ; letters
        dw      words, 0
words   db      'Hello, Mindset!'
        align   2
letters times 384*8 db 0
```

For letters of your own, use the [font editor](https://thepublicer.github.io/mindset_computer_doc/tools/fonteditor.html).

---

## A Sprite

```asm
        mov     ax,0200h                ; color 0 is see-through
        mov     bx,0100h
        int     0EFh
        mov     [sprite+2],ds
        mov     bx,sprite
        mov     cx,1                    ; one sprite
        mov     dx,0
        mov     si,150                  ; x
        mov     di,90                   ; y
        mov     ax,0800h
        int     0EFh

; data
        align   2
sprite  dw      picture, 0              ; where the picture is
        dw      4                       ; bytes in a line
        dw      0,0                     ; from its top left
        dw      0,0                     ; to si, di
        dw      8,8                     ; width, height
        dw      0FFFFh                  ; copy all bits
picture db      00h,0EEh,0EEh,00h       ; one digit for each dot
        db      0Eh,0EEh,0EEh,0E0h
        db      0EEh,1Eh,0E1h,0EEh
        db      0EEh,0EEh,0EEh,0EEh
        db      0EEh,0EEh,0EEh,0EEh
        db      0EEh,1Eh,0E1h,0EEh
        db      0Eh,011h,011h,0E0h
        db      00h,0EEh,0EEh,00h
```

The [sprite editor](https://thepublicer.github.io/mindset_computer_doc/tools/spriteeditor.html) writes such lines for you.

---

## Move Something Smoothly

The BIOS can call a routine of yours 60 times a second, at the end of every picture. This one only counts. The program waits for the count to change, then moves the box.

```asm
        push    cs
        pop     es
        mov     bx,mv_frame
        mov     ah,0Fh
        int     0EFh
mv_loop:
        mov     al,[mv_count]
mv_wait:
        cmp     al,[mv_count]           ; until the next picture
        je      mv_wait
        mov     word [mv_box],0         ; paint over the old box
        call    mv_draw
        inc     word [mv_box+2]         ; one dot to the right
        cmp     word [mv_box+2],300
        jb      mv_ok
        mov     word [mv_box+2],0
mv_ok:  mov     word [mv_box],0EEEEh
        call    mv_draw
        mov     ah,1                    ; a key?
        int     16h
        jz      mv_loop
        xor     bx,bx                   ; stop the calls!
        mov     es,bx
        mov     ah,0Fh
        int     0EFh
        push    ds
        pop     es
        jmp     mv_end

mv_draw:
        push    ds
        pop     es
        mov     bx,mv_box
        mov     cx,1
        xor     si,si
        xor     di,di
        mov     ax,0900h
        int     0EFh
        mov     ah,18h                  ; the list changes next: wait
        int     0EFh
        ret

mv_frame:
        inc     byte [cs:mv_count]
        retf                            ; not iret
mv_end:

; data
        align   2
mv_box  dw      0EEEEh, 0,90, 20,20
mv_count db     0
```

- **Take your routine away before the program ends**, or the computer stops at the next picture.
- With BIOS 1.07 the calls come only in graphics modes.

---

## Draw Behind the Scenes

Modes 0, 1 and 3 have room for two pictures. Draw the hidden one, then show it: nothing flickers, however long the drawing takes. This example uses mode 1, 320×200 with 4 colors.

```asm
        mov     ax,0001h                ; 320x200, 4 colors
        int     0EFh
        mov     bx,db_pal
        mov     cx,4
        xor     dx,dx
        mov     ax,0A00h
        int     0EFh
        mov     ah,0Eh                  ; where are the two pictures?
        int     0EFh
        mov     [db_show],bx
        mov     [db_hide],dx
db_loop:
        mov     es,[db_hide]            ; draw into the hidden one
        xor     bx,bx
        mov     cx,80                   ; bytes in a line
        mov     dx,200                  ; lines
        mov     ah,04h
        int     0EFh
        xor     bx,bx                   ; empty it
        mov     ah,1Eh
        int     0EFh
        push    ds
        pop     es
        mov     bx,db_box
        mov     cx,1
        xor     si,si
        xor     di,di
        mov     ax,0900h
        int     0EFh
        mov     ah,18h                  ; finished?
        int     0EFh
        mov     ah,01h                  ; bit 10: which one is on the screen
        int     0EFh
        and     bx,0400h
        mov     [db_old],bx
        mov     ah,11h                  ; show the other one
        int     0EFh
db_wait:
        mov     ah,01h                  ; it changes at the end of the picture
        int     0EFh
        and     bx,0400h
        cmp     bx,[db_old]
        je      db_wait
        mov     ax,[db_show]
        xchg    ax,[db_hide]
        mov     [db_show],ax
        add     word [db_box+2],2       ; move the box
        cmp     word [db_box+2],240
        jb      db_key
        mov     word [db_box+2],0
db_key: mov     ah,1
        int     16h
        jz      db_loop

; data
        align   2
db_pal  dw      00000h, 091C0h, 0E03Fh, 0F1FFh
db_box  dw      0AAAAh, 0,60, 80,80     ; color 2 of 4 is AAAA
db_show dw      0
db_hide dw      0
db_old  dw      0
```

Always ask `0Eh` for the addresses. On a Mindset II the second picture is in another place.

---

## Did Two Things Touch?

The graphics chip can tell you if a drawing covered a certain color.

```asm
        mov     bx,wall                 ; a red wall
        call    hit_box
        mov     bx,00CCh                ; bl: color 12
        mov     bh,0FFh                 ; all bits count
        mov     ax,1200h                ; al = 0: this color
        int     0EFh
        xor     bx,bx                   ; no routine: we ask
        mov     es,bx
        mov     ax,1602h                ; bit 1: watch for collisions
        int     0EFh
        push    ds
        pop     es
        mov     bx,ball
        call    hit_box
        mov     ah,18h
        int     0EFh                    ; bx: one bit for each box
        test    bx,1
        jz      hit_no
        mov     si,hit_txt
        mov     cx,4
        mov     bx,000Fh
        mov     ah,0
        int     0EEh
hit_no: mov     ax,1601h                ; back to normal: only clipping
        xor     bx,bx
        mov     es,bx
        int     0EFh
        push    ds
        pop     es
        jmp     hit_end
hit_box:
        mov     cx,1
        xor     si,si
        xor     di,di
        mov     ax,0900h
        int     0EFh
        ret
hit_end:

; data
        align   2
wall    dw      0CCCCh, 150,40, 20,120
ball    dw      0EEEEh, 140,90, 16,16
hit_txt db      'Hit!'
```

Take the old ball away before you draw the new one, or it can touch itself.

---

## Read the Mouse

```asm
ms_loop:
        mov     ah,1Fh
        int     0EEh                    ; bx, cx: mouse in port A
        add     bx,dx                   ; dx, si: mouse in port B
        add     cx,si
        add     [ms_box+2],bx           ; steps since the last time
        add     [ms_box+4],cx           ; down is positive
        and     al,ah                   ; buttons: 0 = pressed
        mov     word [ms_box],0EEEEh
        test    al,10h
        jnz     ms_up
        mov     word [ms_box],0CCCCh    ; red while it is pressed
ms_up:  mov     bx,ms_box
        mov     cx,1
        xor     si,si
        xor     di,di
        mov     ax,0900h
        int     0EFh
        mov     ah,18h
        int     0EFh
        mov     ah,1
        int     16h
        jz      ms_loop

; data
        align   2
ms_box  dw      0EEEEh, 160,100, 4,4
```

It leaves a line, like a pen. Bits 0 to 3 of `AL` and `AH` belong to the mouse itself: do not read them as directions. If your game uses keys and mouse together, know that [the keyboard can lose keys](peripherals-and-storage.md#mouse--joystick-interfaces) while the mouse moves. For a pointer that does not flicker, see [Sprites and the Mouse Pointer](sprites-and-pointer.md).

---

## Read the Joystick

```asm
js_loop:
        mov     ah,1Fh
        int     0EEh                    ; al: the joystick in port A
        not     al                      ; now 1 = pressed
        test    al,01h
        jz      js_1
        dec     word [js_box+4]         ; up
js_1:   test    al,02h
        jz      js_2
        inc     word [js_box+4]         ; down
js_2:   test    al,04h
        jz      js_3
        dec     word [js_box+2]         ; left
js_3:   test    al,08h
        jz      js_4
        inc     word [js_box+2]         ; right
js_4:   mov     word [js_box],0BBBBh
        test    al,30h                  ; a button?
        jz      js_5
        mov     word [js_box],0CCCCh
js_5:   mov     bx,js_box
        mov     cx,1
        xor     si,si
        xor     di,di
        mov     ax,0900h
        int     0EFh
        mov     ah,18h
        int     0EFh
        mov     ah,1
        int     16h
        jz      js_loop

; data
        align   2
js_box  dw      0BBBBh, 160,100, 4,4
```

This runs as fast as it can. For an even speed, wait for the next picture as in [Move Something Smoothly](#move-something-smoothly).

---

## Play a Tone

```asm
        mov     ax,2401h                ; the sound chip in the main unit
        mov     bl,1                    ; mode 1: four voices
        int     0EEh
        mov     word [sound+2],2920     ; voice 1: 440 Hz x 6.64
        mov     byte [sound+10],200     ; its volume
        call    snd_send
        mov     ah,0                    ; until a key is pressed
        int     16h
        mov     byte [sound+10],0       ; silence
        call    snd_send
        jmp     snd_end
snd_send:
        mov     si,sound
        mov     bx,0FFFFh               ; send the whole table
        xor     cx,cx                   ; nothing for a stereo module
        mov     ax,2501h
        int     0EEh
        ret
snd_end:

; data
        align   2
sound   times 26 db 0
```

The four voices have their numbers at bytes 2, 4, 6 and 8 and their volumes at 10, 11, 12 and 13. The rest is in [Sound Processor](sound-processor.md).

---

## Beep

```asm
        mov     ax,3801h                ; on
        int     0EEh
        mov     cx,4                    ; for about 0.2 seconds
        push    ds
        mov     ax,40h
        mov     ds,ax
bp_next:
        mov     ax,[6Ch]                ; the BIOS counts 18.2 a second here
bp_wait:
        cmp     ax,[6Ch]
        je      bp_wait
        loop    bp_next
        pop     ds
        mov     ax,3800h                ; off
        int     0EEh
```

It stays silent if the user has switched the beeper off in the settings. Leave it that way. In an emulator without saved settings, the beeper can be off from the start: add `mov ax,3601h` and `int 0EEh` before it to try the example.

---

## Read the Clock

```asm
        mov     ah,0Ch                  ; cl hours, bh minutes, bl seconds
        int     0EEh
        mov     di,clock
        mov     al,cl
        call    tm_two
        inc     di                      ; keep the colon
        mov     al,bh
        call    tm_two
        inc     di
        mov     al,bl
        call    tm_two
        mov     si,clock
        mov     cx,8
        mov     bx,000Fh
        mov     ah,0
        int     0EEh
        jmp     tm_end
tm_two: aam                             ; ah = tens, al = ones
        add     ax,3030h
        xchg    al,ah
        mov     [di],ax
        add     di,2
        ret
tm_end:

; data
clock   db      '00:00:00'
```

The clock runs as long as the power cord is in, also while the computer is switched off. There is no battery. If it has lost the time, `0Bh` returns `AH` = 1. MS-DOS has a clock of its own, which can differ.

---

## Talk over the Cable

This sends everything you type to the first serial port and shows what comes back. Press `Esc` to stop, then any key for the end of the frame.

```asm
        mov     ax,00E3h                ; 9600 baud, 8 bits, no parity, 1 stop bit
        xor     dx,dx                   ; the first port
        int     14h
        mov     bx,ser_in               ; room for what arrives
        mov     cx,64
        mov     ah,2Ch
        int     0EEh
        mov     bx,ser_out              ; and for what leaves
        mov     cx,64
        mov     ah,2Dh
        int     0EEh
        mov     ax,2E03h                ; tell the other side: ready
        mov     bl,3                    ; and use both
        int     0EEh
ser_loop:
        xor     dx,dx
        mov     ah,2Bh                  ; has something arrived?
        int     0EEh
        test    ah,1
        jnz     ser_key
        mov     ah,29h                  ; take it
        int     0EEh
        mov     ah,0Eh                  ; and show it
        mov     bx,000Eh
        int     10h
ser_key:
        mov     ah,1
        int     16h
        jz      ser_loop
        mov     ah,0
        int     16h
        cmp     al,27                   ; Esc?
        je      ser_end
        xor     dx,dx
        mov     ah,28h                  ; send it
        int     0EEh
        jmp     ser_loop
ser_end:
        xor     dx,dx                   ; switch it off again
        mov     ax,2E00h
        mov     bl,0
        int     0EEh

; data
        align   2
ser_in  times 64 dw 0                   ; two bytes for each character
ser_out times 64 db 0
```

It needs an [RS-232 module](peripherals-and-storage.md). **Switch the port off before the program ends**, because the BIOS would go on writing into your memory.

---

## A File on a RAM Cartridge

> **This erases the cartridge in the right slot.** Use an empty one.

```asm
        mov     ax,1401h                ; look at slot 2 first
        int     0EEh
        mov     ax,1501h                ; al = 1: format slot 2
        mov     bx,047Fh                ; 4 files, 128 blocks (minus 1)
        mov     cx,0122h                ; RAM, one wait state, with files
        mov     dx,256                  ; bytes in a block
        mov     si,8                    ; size: 8 x 4 KB
        int     0EEh
        push    ds
        pop     es                      ; 14h changed es
        mov     ax,1701h                ; name file 0
        mov     bh,0
        mov     si,rc_name
        int     0EEh
        mov     ax,1901h                ; write
        mov     bx,0000h                ; file 0, from block 0 on
        mov     cl,1                    ; one block
        mov     si,rc_text
        int     0EEh
        or      ax,ax                   ; 0 = it worked
        jnz     rc_bad
        mov     ax,1801h                ; read it back
        mov     bx,0000h
        mov     cl,1
        mov     si,rc_back
        int     0EEh
        or      ax,ax
        jnz     rc_bad
        mov     si,rc_back              ; and show it
        mov     cx,16
        jmp     rc_show
rc_bad: mov     si,rc_err
        mov     cx,7
rc_show:
        mov     bx,000Fh
        mov     ah,0
        int     0EEh

; data
        align   2
rc_name db      'HISCORE DAT',0, 0,0,0,0,0,0
rc_text db      'Saved for later!'
        times 240 db 0
rc_back times 256 db 0
rc_err  db      'No luck'
```

Format only once. After that, `14h` returns `AX` = 1, and you can use the files at once.

---

## What Has Been Tested

| What | How |
| :--- | :--- |
| Every example, in the frame above | Built with Yasm and run from a cartridge in Mindset_Rust, on BIOS 1.07 and 2.10. We looked at the picture each one makes, and measured the recorded sound: the tone has 440 Hz, the beep lasts 0.2 seconds |
| Going back | Each one was also started from MS-DOS 2.11 on both BIOS versions. MS-DOS went on working after all of them |
| The cable | With a plug that sends everything back, at 9600 baud |
| The RAM cartridge | A new, empty one of 32 KB |
| **Not tested** | A real Mindset |

---

## See Also

- [Printing Guide](printing-guide.md)
- [BIOS Reference](bios-reference.md): all calls with their registers
- [Quick Reference Card](https://thepublicer.github.io/mindset_computer_doc/docs/quick-reference.html): the most used ones on two pages
- [C Cookbook](c-cookbook.md): the same 16 examples in C
- [Programming Guide](programming-guide.md)
- [Graphics Speed Guide](graphics-speed.md): how much fits into one picture
- [How to tell a Mindset from a PC](pc-compatibility.md#writing-for-both)
