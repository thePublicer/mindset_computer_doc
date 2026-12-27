; Mindset hardware tester. hwtest.py writes this program ready to run, from DOS or as a cartridge.
; Build:  yasm -f bin hwtest.asm -o hwtest.com      (nasm works too)
;
; It only reads from disks, and puts back every byte of memory that it changes.

        cpu     186
        org     100h

start:  cld
        mov     sp,stack_end    ; a small stack, for machines with 32 KB
menu:   call    text_screen
        mov     si,menu_text
        call    print
.key:   mov     ah,00h          ; PC BIOS: wait for a key
        int     16h
        cmp     al,27           ; Esc
        je      quit
        sub     al,'1'
        cmp     al,7
        jae     .key
        cbw
        mov     bx,ax
        shl     bx,1
        call    [tests+bx]
        jmp     menu

quit:   mov     ax,0003h        ; PC BIOS: 80-column text screen
        int     10h
        mov     ax,4C00h        ; back to DOS
        int     21h

tests:  dw      automatic, picture, sound, keyboard, joystick, disk, lights

; ---------------------------------------------------------------- 1: automatic tests

automatic:
        mov     word [failures],0
        call    test_video      ; needs a graphics screen, so it keeps its results for later
        call    text_screen
        mov     si,auto_text
        call    print
        call    test_rom
        call    test_ram
        call    test_address
        mov     si,display_text
        call    print
        mov     ax,[video_kb]
        call    decimal
        mov     si,kb_text
        call    print
        mov     al,[video_bad]
        call    verdict
        cmp     byte [video_bad],0
        je      .chip
        mov     dx,[video_at+2]
        mov     ax,[video_at]
        call    print_address
.chip:  mov     si,chip_text
        call    print
        mov     al,[chip_bad]
        call    verdict
        mov     si,clock_text
        call    print
        mov     al,[clock_bad]
        call    verdict
        mov     si,frame_text
        call    print
        mov     ax,[frames]
        call    decimal
        mov     al,' '
        call    putc
        mov     ax,[frames]     ; 60 a second
        sub     ax,57
        cmp     ax,6
        call    verdict_above
        mov     si,tick_text
        call    print
        mov     ax,[ticks]
        call    decimal
        mov     al,' '
        call    putc
        mov     ax,[ticks]      ; 18.2 a second
        sub     ax,17
        cmp     ax,3
        call    verdict_above
        call    show_modules
        call    show_cartridges
        mov     si,passed_text
        cmp     word [failures],0
        je      .end
        mov     si,failed_text
.end:   call    print
        mov     si,again_text
        call    print
        call    wait_key
        cmp     al,' '
        jne     .menu
        jmp     automatic
.menu:  ret

; The reset address says where the BIOS starts: F800 (32 KB) or F000 (64 KB). Its words add up to 0.
test_rom:
        mov     si,rom_text
        call    print
        mov     ax,0FFFFh
        mov     es,ax
        mov     es,[es:000Ah]
        push    es
        mov     di,-1           ; look for "Version " and print what follows
.find:  inc     di
        cmp     di,7FF0h
        jae     .sum
        mov     si,version
        mov     cx,8
        push    di
        repe    cmpsb
        pop     di
        jne     .find
        add     di,8
.copy:  mov     al,[es:di]
        cmp     al,' '
        jbe     .sum
        call    putc
        inc     di
        jmp     .copy
.sum:   mov     al,' '
        call    putc
        pop     ds
        xor     si,si
        xor     bx,bx
        mov     cx,4000h
        mov     ax,ds
        cmp     ax,0F000h
        jne     .add
        mov     cx,8000h
.add:   lodsw
        add     bx,ax
        loop    .add
        push    cs
        pop     ds
        push    cs
        pop     es
        or      bh,bl
        mov     al,bh
        jmp     verdict

test_ram:
        mov     si,ram_text
        call    print
        int     12h             ; PC BIOS: memory size in KB
        push    ax
        call    decimal
        mov     si,kb_text
        call    print
        pop     bp
        shl     bp,6            ; KB to paragraphs
        xor     dx,dx
        call    test_words
        jc      .bad
        xor     al,al
        jmp     verdict
.bad:   push    ax
        push    dx
        mov     al,1
        call    verdict
        pop     dx
        pop     ax
        call    print_address

; Name the chips. Each holds 4 bits of a 32 KB bank, and the numbers go down by one from bank to
; bank. Mindset's own diagnostic program names the same ones.
name_chips:
        int     12h
        cmp     ax,256          ; not the memory of a Mindset II, or an extra module
        ja      .end
        xor     cx,cx           ; count them first
        mov     di,.count
        call    .each
        jcxz    .main
        mov     si,chips_text
        call    print
        cmp     cx,4
        mov     si,many_text
        ja      .print
        mov     di,.name
        call    .each
.main:  cmp     word [bad_bits],0
        je      .end
        mov     si,main_text
.print: jmp     print
.count: inc     cx
        ret
.name:  push    ax
        mov     al,' '
        call    putc
        mov     al,'U'
        call    putc
        pop     ax
        jmp     decimal

; Call di for each bad chip of the upper box, with its number in ax.
.each:  mov     bx,2            ; bank 1
.bank:  mov     dx,[bad_bits+bx]
        mov     si,first_chips
.four:  test    dl,0Fh
        jz      .next
        mov     al,[si]
        mov     ah,0
        push    bx
        push    dx
        shr     bx,1
        sub     ax,bx
        call    di
        pop     dx
        pop     bx
.next:  shr     dx,4
        inc     si
        cmp     si,first_chips+4
        jb      .four
        inc     bx
        inc     bx
        cmp     bx,16
        jb      .bank
.end:   ret

; Print the address dx:ax (paragraph and offset) as five digits.
print_address:
        push    ax
        mov     si,at_text
        call    print
        pop     ax
        mov     bx,dx
        shr     dx,12
        shl     bx,4
        add     bx,ax
        adc     dl,0
        mov     al,dl
        call    digit
        mov     al,bh
        call    hex
        mov     al,bl
        jmp     hex

; Test the words from paragraph dx up to paragraph bp, except the ones holding test_words itself.
; Carry = found a bad one, the first at dx:ax. bad_bits collects the wrong bits of all of them. The
; old value goes back each time, and interrupts wait only for one word at a time: one of them keeps
; the memory refreshed.
test_words:
        push    ds
        mov     [test_end],bp
        mov     di,bad_bits
        mov     cx,33           ; and bad_words behind it
        xor     ax,ax
        rep     stosw
        mov     ax,cs
        mov     bx,test_words
        shr     bx,4
        add     ax,bx
        and     al,0F0h         ; the 256-byte block with this code
        mov     [skip_from],ax
        add     ax,20h          ; and the next one
        mov     [skip_to],ax
.block: cmp     dx,[cs:test_end]
        jae     .end
        cmp     dx,[cs:skip_from]
        jb      .test
        cmp     dx,[cs:skip_to]
        jb      .next
.test:  mov     ds,dx
        xor     si,si
        mov     bx,5555h
        mov     di,0AAAAh
        mov     cx,128
.word:  cli
        mov     bp,[si]
        mov     [si],bx
        mov     ax,[si]
        xor     ax,bx
        jnz     .bad1
.two:   mov     [si],di
        mov     ax,[si]
        xor     ax,di
        jnz     .bad2
.old:   mov     [si],bp
        mov     ax,[si]
        xor     ax,bp
        jnz     .bad3
.good:  sti
        inc     si
        inc     si
        loop    .word
.next:  add     dx,10h
        jmp     .block
.bad1:  call    .note
        jmp     .two
.bad2:  call    .note
        jmp     .old
.bad3:  call    .note
        jmp     .good
.end:   pop     ds
        mov     dx,[bad_at+2]
        mov     ax,[bad_at]
        cmp     word [bad_words],1      ; carry = none
        cmc
        ret
.note:  push    bx                      ; ax = the wrong bits of the word at dx:si
        mov     bx,dx
        shr     bx,11                   ; 32 KB bank
        shl     bx,1
        or      [cs:bad_bits+bx],ax
        pop     bx
        cmp     word [cs:bad_words],0
        jne     .more
        mov     [cs:bad_at],si
        mov     [cs:bad_at+2],dx
        mov     word [cs:bad_words],1
.more:  ret
skip_from: dw   0
skip_to: dw     0

; With a broken address line, two places share one memory cell. Put a different number into a
; starting address and into every address that differs from it in a single line, then see whether
; all the numbers are still there.
test_address:
        mov     si,address_text
        call    print
        int     12h             ; how many address lines does this memory use?
        dec     ax
        mov     cx,10
.count: inc     cx
        shr     ax,1
        jnz     .count
        dec     cx
        mov     [lines],cx      ; the last line's number
        mov     word [base],0   ; find a starting address that keeps clear of this program
.find:  mov     cx,[lines]
.clear: call    line_address
        mov     ax,es
        shr     ax,4
        mov     al,0            ; ax = 256-byte block of the address, dx = of the program
        mov     bx,di
        shr     bx,8
        add     ax,bx
        mov     dx,cs
        shr     dx,4
        sub     ax,dx
        cmp     ax,(stack_end>>8)+2
        jbe     .move
        dec     cx
        jns     .clear
        jmp     .test
.move:  add     word [base],100h
        cmp     word [base],8000h
        jb      .find
        push    ds
        pop     es
        mov     si,skipped_text
        jmp     print
.test:  cli                     ; nobody else may see these numbers
        mov     cx,[lines]
.save:  call    line_address
        mov     ax,[es:di]
        mov     bx,cx
        shl     bx,1
        mov     [saved+bx],ax
        dec     cx
        jns     .save
        mov     cx,[lines]
.write: call    line_address
        mov     ax,cx
        add     ax,5A00h
        mov     [es:di],ax
        dec     cx
        jns     .write
        mov     cx,[lines]
        mov     bp,-1
.check: call    line_address
        mov     ax,cx
        add     ax,5A00h
        cmp     ax,[es:di]
        je      .good
        mov     bp,cx           ; remember a line that has the wrong number,
        mov     ax,[es:di]      ; or the one whose number it has
        sub     ax,5A00h
        cmp     ax,20
        jae     .good
        cmp     ax,bp
        jbe     .good
        mov     bp,ax
.good:  dec     cx
        jns     .check
        mov     cx,[lines]
.put:   call    line_address
        mov     bx,cx
        shl     bx,1
        mov     ax,[saved+bx]
        mov     [es:di],ax
        dec     cx
        jns     .put
        sti
        push    ds
        pop     es
        xor     al,al
        cmp     bp,-1
        jne     .bad
        jmp     verdict
.bad:   mov     al,1
        call    verdict
        mov     si,line_text
        call    print
        mov     ax,bp
        jmp     decimal

; es:di = the starting address with line cx changed, or just that address for cx = 0. Line 0
; only picks a byte of a word, so there is nothing to test there.
line_address:
        push    ax
        mov     di,[base]
        xor     ax,ax
        jcxz    .set
        mov     ax,1
        shl     ax,cl           ; the 80186 uses 5 bits of cl: nothing is left from 16 on
        xor     di,ax
        xor     ax,ax
        cmp     cl,16
        jb      .set
        push    cx
        sub     cl,4            ; 1000h for line 16
        mov     ax,1
        shl     ax,cl
        pop     cx
.set:   mov     es,ax
        pop     ax
        ret

; Display memory, graphics chip, clock, and the number of frames and timer ticks in a second.
test_video:
        mov     byte [video_bad],0
        mov     byte [chip_bad],1
        mov     ax,0002h        ; Set Screen Mode 2: 320x200, 16 colors
        int     0EFh
        mov     word [video_kb],32
        mov     dx,0B800h
        mov     ax,0A000h       ; is there memory in front of the first 32 KB?
        mov     es,ax
        xor     bx,bx
        mov     word [es:bx],1234h
        mov     word [es:bx+2],0EDCBh
        cmp     word [es:bx],1234h
        jne     .size
        mov     word [video_kb],128
        mov     dx,ax
.size:  push    ds
        pop     es
        mov     bp,0BFD0h       ; the BIOS and graphics chip use the last 768 bytes
        call    test_words
        jnc     .chip
        inc     byte [video_bad]
        mov     [video_at],ax
        mov     [video_at+2],dx

; Let the graphics chip copy a picture, look at it, then copy it again with XOR: all black.
.chip:  mov     bx,1111h
        mov     ah,1Eh          ; Fill Dest Buffer
        int     0EFh
        call    chip_wait
        jc      .clock
        mov     word [copy+2],cs
        mov     bx,0000h        ; Set Transfer Mode: opaque, copy
        call    chip_copy
        jc      .clock
        call    chip_look
        mov     di,checker
        xor     bp,bp
        call    chip_compare
        jne     .clock
        mov     bx,0003h        ; opaque, XOR
        call    chip_copy
        jc      .clock
        call    chip_look
        mov     di,checker
        mov     bp,-1
        call    chip_compare
        jne     .clock
        mov     byte [chip_bad],0

; Count for one second of the battery-backed clock.
.clock: mov     byte [clock_bad],1
        mov     word [frames],0
        mov     word [ticks],0
        mov     bx,on_frame
        mov     ah,0Fh          ; Set Display Interrupt Address: call es:bx each frame
        int     0EFh
        call    next_second     ; start at the beginning of a second
        jc      .stop
        mov     word [frames],0
        mov     ah,00h          ; PC BIOS: timer ticks
        int     1Ah
        push    dx
        call    next_second
        pop     bx
        jc      .stop
        mov     byte [clock_bad],0
        push    word [frames]
        push    bx
        mov     ah,00h
        int     1Ah
        pop     bx
        sub     dx,bx
        mov     [ticks],dx
        pop     word [frames]
.stop:  mov     bx,[frames]     ; a frame can still come before the call below
        push    bx
        xor     bx,bx
        mov     es,bx
        mov     ah,0Fh          ; no more calls
        int     0EFh
        push    ds
        pop     es
        pop     word [frames]
        ret

on_frame:
        inc     word [cs:frames]
        retf

; Wait until the seconds change. Carry = they did not, in about 4 seconds.
next_second:
        call    get_second
        mov     [second],bl
        mov     cx,4000
.same:  push    cx
        mov     cx,400
        loop    $
        call    get_second
        pop     cx
        cmp     bl,[second]
        loope   .same
        jne     .new
        stc
        ret
.new:   clc
        ret

get_second:
        mov     ah,0Ch          ; RT Clock Read Time
        int     0EEh
        ret

chip_copy:
        mov     ah,02h          ; Set Transfer Mode
        int     0EFh
        mov     bx,copy
        mov     cx,1
        xor     dx,dx
        xor     si,si
        xor     di,di
        mov     ax,0800h        ; BLT Copy
        int     0EFh

; Like GCP Wait, but gives up: carry = the chip is stuck.
chip_wait:
        mov     cx,20000
.busy:  push    cx
        mov     ah,24h          ; Get GCP Status
        int     0EFh
        pop     cx
        test    bl,1            ; the answer is in bx
        jnz     .idle
        loop    .busy
        stc
        ret
.idle:  clc
        ret

; es = the first frame buffer
chip_look:
        mov     ah,0Eh          ; Get Buffer Info
        int     0EFh
        mov     es,bx
        ret

; Compare the 32x32 pixels at 16,8 on the screen with the words at di, repeated.
; bp = 0: they must be the same; -1: black. Zero flag = as it should be.
chip_compare:
        mov     si,8*160+8
        mov     cx,32
.line:  mov     bx,cx
        neg     bx
        and     bx,1            ; the picture has two different lines
        shl     bx,4            ; 16 bytes each
        mov     ax,[di+bx]
        test    bp,bp
        jz      .want
        xor     ax,ax
.want:  mov     dx,8
        push    si
.word:  cmp     [es:si],ax
        jne     .end
        add     si,2
        dec     dx
        jnz     .word
        pop     si
        add     si,160
        loop    .line
        cmp     word [es:0],1111h       ; and nothing next to it may have changed
        jne     .out
        cmp     word [es:8*160+6],1111h
        jne     .out
        cmp     word [es:8*160+24],1111h
.out:   push    ds
        pop     es
        ret
.end:   pop     si
        jmp     .out

show_modules:
        mov     si,modules_text
        call    print
        mov     byte [any],0
        mov     ah,20h          ; Get Module ID Table
        int     0EEh
        xor     si,si
.slot:  push    cx
        mov     al,[es:bx+si]
        and     al,7Fh          ; bit 7 changes with the module's interrupt
        jz      .next
        cmp     al,7Fh
        je      .next
        mov     byte [any],1
        push    si
        push    bx
        push    es
        push    ds
        pop     es
        push    ax
        push    si
        mov     si,slot_text
        call    print
        pop     ax
        call    digit
        mov     al,' '
        call    putc
        pop     ax
        mov     di,module_names
.name:  mov     si,di
        cmp     byte [di],0     ; end of the list: unknown
        je      .print
        cmp     al,[di]
        je      .print
.skip:  inc     di
        cmp     byte [di],0
        jne     .skip
        inc     di
        jmp     .name
.print: push    ax
        lea     si,[di+1]
        cmp     byte [di],0
        jne     .known
        call    hex
        mov     si,id_text
.known: call    print
        pop     ax
        pop     es
        pop     bx
        pop     si
.next:  pop     cx
        inc     si
        loop    .slot
        push    ds
        pop     es
        cmp     byte [any],0
        jne     .done
        mov     si,none_text
        call    print
.done:  ret

show_cartridges:
        mov     byte [slot],0
.slot:  mov     si,cart_text
        call    print
        mov     al,[slot]
        inc     al
        call    digit
        mov     al,' '
        call    putc
        mov     al,[slot]
        mov     ah,14h          ; ROM/RAM Cart Status
        int     0EEh
        push    ds
        pop     es
        mov     di,si
        mov     si,empty_text
        test    al,al
        jnz     .header
        test    di,0FFh         ; without a header: how much memory answers, in 4 KB units
        jz      .print
        mov     ax,di
        mov     ah,0
        shl     ax,2
        call    decimal
        mov     si,cart_ram_text
        jmp     .print
.header:
        mov     si,cart_data_text
        test    cl,1            ; is there ROM? Then its words add up to 0
        jz      .print
        mov     si,cart_rom_text
        call    print
        and     di,3Fh
        mov     cx,di
        shl     cx,11           ; 4 KB units to words; 128 KB is too many for cx
        mov     ax,8000h
        cmp     byte [slot],0
        je      .sum
        mov     ax,0C000h
.sum:   push    ds
        mov     ds,ax
        xor     si,si
        xor     bx,bx
.add:   lodsw
        add     bx,ax
        loop    .add
        pop     ds
        or      bh,bl
        mov     al,bh
        call    verdict
        jmp     .next
.print: call    print
.next:  inc     byte [slot]
        cmp     byte [slot],2
        jae     .done
        jmp     .slot
.done:  ret

; Print OK if al is 0, or FAIL. verdict_above: FAIL if the last comparison was above.
verdict_above:
        mov     al,0
        jbe     verdict
        inc     ax
verdict:
        mov     si,ok_text
        test    al,al
        jz      .print
        inc     word [failures]
        mov     si,fail_text
.print: jmp     print

; ---------------------------------------------------------------- 2: picture

picture:
        mov     ax,0002h        ; 320x200, 16 colors
        int     0EFh
        mov     bx,palette
        mov     cx,16
        xor     dx,dx
        mov     ax,0A00h        ; Set Palette
        int     0EFh
        mov     bx,bars
        mov     cx,16
        call    fill
        mov     bx,edges
        mov     cx,4
        call    fill
        mov     dx,0204h
        mov     si,picture_text
        call    print_at
        call    wait_key
        cmp     al,27
        je      .done
        mov     di,solid        ; full screens, to find missing colors and uneven areas
.next:  mov     bx,[di]
        push    di
        mov     ah,1Eh          ; Fill Dest Buffer
        int     0EFh
        call    wait_key
        pop     di
        add     di,2
        cmp     al,27
        je      .done
        cmp     di,solid_end
        jb      .next
        mov     ax,0003h        ; 640x200: one pixel on, one off, for the sharpness
        int     0EFh
        mov     bx,5555h
        mov     ah,1Eh
        int     0EFh
        call    wait_key
.done:  ret

fill:   xor     si,si
        xor     di,di
        mov     ax,0900h        ; BLT Copy Word
        int     0EFh
        jmp     chip_wait

; ---------------------------------------------------------------- 3: sound

sound:  call    text_screen
        mov     si,sound_text
        call    print
        mov     byte [chip],1
        call    voices
        mov     ah,27h          ; Stereo Module Check
        int     0EEh
        cmp     al,2
        jne     .none
        mov     si,stereo_text
        call    print
        mov     byte [chip],2
        call    voices
        jmp     .beeper
.none:  mov     si,no_stereo_text
        call    print
.beeper:
        mov     si,beeper_text
        call    print
        mov     ah,37h          ; Check Beeper Enable
        int     0EEh
        push    ax
        mov     ax,3601h        ; Enable Beeper
        int     0EEh
        mov     ax,3801h        ; on
        int     0EEh
        call    delay
        mov     ax,3800h        ; off
        int     0EEh
        pop     ax
        mov     ah,36h          ; as it was
        int     0EEh
        jmp     press_key

; Play the four voices of the sound chip in [chip], then noise.
voices: mov     bl,1            ; four voices
        call    sound_mode
        mov     bp,0
.voice: mov     si,voice_text
        call    print
        mov     ax,bp
        inc     ax
        call    digit
        mov     bx,bp
        mov     byte [registers+10+bx],200
        shl     bx,1
        mov     ax,[notes+bx]
        mov     [registers+2+bx],ax
        call    registers_out
        call    delay
        mov     bx,bp
        mov     byte [registers+10+bx],0
        call    registers_out
        inc     bp
        cmp     bp,4
        jb      .voice
        mov     si,noise_text
        call    print
        mov     bl,2            ; three voices, two of them with noise
        call    sound_mode
        mov     word [registers+2],3000
        mov     word [registers+8],00FFh
        mov     word [registers+20],0FFFFh
        mov     byte [registers+10],200
        call    registers_out
        call    delay
        mov     bl,1

; Change the mode to bl, with every register at 0.
sound_mode:
        push    bx
        call    .clear
        pop     bx
        mov     al,[chip]
        mov     ah,24h          ; Set Sound Mode
        int     0EEh
.clear: mov     di,registers
        xor     ax,ax
        mov     cx,26
        rep     stosw

registers_out:
        mov     si,registers
        mov     al,[chip]
        cmp     al,2            ; the stereo module's half of the table comes second
        jne     .send
        push    si
        mov     di,registers+26
        mov     cx,13
        rep     movsw
        pop     si
.send:  mov     bx,-1
        mov     cx,bx
        mov     ah,25h          ; Set Sound Registers
        int     0EEh
        ret

; Two thirds of a second.
delay:  mov     ah,00h
        int     1Ah
        mov     bx,dx
.wait:  push    bx
        mov     ah,00h
        int     1Ah
        pop     bx
        sub     dx,bx
        cmp     dx,12
        jb      .wait
        ret

; ---------------------------------------------------------------- 4: keyboard

keyboard:
        call    text_screen
        mov     si,keyboard_text
        call    print
.shift: mov     dx,0300h
        call    cursor
        mov     ah,02h          ; PC BIOS: the state of Shift, Ctrl, Alt and Caps Lock
        int     16h
        mov     cl,al
        mov     si,shift_names
.name:  mov     di,blank_text
        shr     cl,1
        jnc     .off
        mov     di,si
.off:   push    si
        mov     si,di
        call    print
        pop     si
        add     si,5            ; four letters and a 0
        cmp     byte [si],0
        jne     .name
        mov     ah,01h          ; a key waiting?
        int     16h
        jz      .shift
        mov     ah,00h
        int     16h
        cmp     al,27
        je      .done
        push    ax
        mov     dx,0500h
        call    cursor
        mov     si,scan_text
        call    print
        pop     ax
        push    ax
        mov     al,ah
        call    hex
        mov     si,code_text
        call    print
        pop     ax
        push    ax
        call    hex
        mov     si,gap_text
        call    print
        pop     ax
        cmp     al,' '
        jae     .show
        mov     al,' '
.show:  call    putc
        jmp     .shift
.done:  ret

; ---------------------------------------------------------------- 5: joystick and mouse

joystick:
        call    text_screen
        mov     si,joystick_text
        call    print
        xor     ax,ax
        mov     di,moved
        mov     cx,4
        rep     stosw
.again: mov     ah,1Fh          ; Joystick / Mouse I/O
        int     0EEh
        add     [moved],bx
        add     [moved+2],cx
        add     [moved+4],dx
        add     [moved+6],si
        mov     [switches],ax
        xor     bp,bp
.port:  mov     dh,4
        test    bp,bp
        jz      .row
        mov     dh,8
.row:   mov     dl,8
        push    dx
        call    cursor
        mov     cl,[switches+bp]
        mov     si,switch_names
.switch:
        lodsb
        shr     cl,1            ; a switch that is on reads as 0
        jnc     .on
        mov     al,'-'
.on:    call    putc
        mov     al,' '
        call    putc
        cmp     byte [si],0
        jne     .switch
        pop     dx
        inc     dh
        call    cursor
        mov     bx,bp
        shl     bx,2
        push    bx
        mov     ax,[moved+bx]
        call    signed
        pop     bx
        mov     ax,[moved+bx+2]
        call    signed
        mov     si,gap_text
        call    print
        inc     bp
        cmp     bp,2
        jb      .port
        mov     ah,01h          ; until a key is pressed
        int     16h
        jz      .again
        mov     ah,00h
        int     16h
        ret

; ---------------------------------------------------------------- 6: disk

disk:   call    text_screen
        mov     si,disk_text
        call    print
.which: call    wait_key
        cmp     al,27
        jne     .drive
        ret
.drive: and     al,0DFh         ; upper case
        sub     al,'A'
        cmp     al,1
        ja      .which
        mov     [drive],al
        call    swap_parameters
        call    read_disk
        call    swap_parameters ; put DOS's or the BIOS's own back
        jmp     press_key

; Interrupt vector 1Eh points to 11 bytes about floppies. The BIOS's own say that a track ends
; after sector 8, which is wrong for most disks, so use a copy that says 9.
swap_parameters:
        push    ds
        xor     ax,ax
        mov     ds,ax
        les     bx,[1Eh*4]      ; the ones in use
        mov     si,parameters
        cmp     bx,si
        je      .back
        mov     [cs:old_parameters],bx
        mov     [cs:old_parameters+2],es
        push    es
        pop     ds
        push    cs
        pop     es
        mov     di,si
        mov     si,bx
        mov     cx,11
        rep     movsb
        mov     byte [es:parameters+4],9
        mov     ds,ax
        mov     word [1Eh*4],parameters
        mov     [1Eh*4+2],cs
        jmp     .end
.back:  les     bx,[cs:old_parameters]
        mov     [1Eh*4],bx
        mov     [1Eh*4+2],es
.end:   pop     ds
        push    ds
        pop     es
        ret

read_disk:
        mov     word [bad_tracks],0
        mov     word [sectors],9
        mov     cx,0009h        ; 9 sectors on a track, or 8 as on DOS 1 disks?
        mov     dh,0
        mov     al,1
        call    read
        jnc     .start
        mov     cx,0001h
        mov     dh,0
        mov     al,1
        call    read
        jc      .none
        mov     word [sectors],8
.start: mov     ax,[sectors]
        call    decimal
        mov     si,sectors_text
        call    print
        mov     byte [track],0
        mov     byte [sides],2
        mov     cx,0001h        ; is there a second side?
        mov     dh,1
        mov     al,1
        call    read
        jnc     .track
        mov     byte [sides],1
        mov     si,one_side_text
        call    print
.track: mov     ah,01h          ; Esc stops
        int     16h
        jz      .side0
        mov     ah,00h
        int     16h
        cmp     al,27
        je      .stopped
.side0: mov     dh,0
        call    .side
        mov     dh,1
        cmp     byte [sides],1
        je      .next
        call    .side
.next:  inc     byte [track]
        cmp     byte [track],40
        jb      .track
.stopped:
        mov     si,bad_text
        call    print
        mov     ax,[bad_tracks]
        jmp     decimal
.none:  mov     si,no_disk_text
        jmp     print

.side:  mov     ch,[track]
        mov     cl,1
        mov     al,[sectors]
        call    read
        mov     al,'.'
        jnc     .mark
        inc     word [bad_tracks]
        mov     al,'X'
.mark:  jmp     putc

; Read al sectors at ch (track), cl (sector), dh (side), with three tries. Carry = could not.
read:   mov     bp,3
.try:   push    ax
        push    cx
        push    dx
        mov     dl,[drive]
        mov     bx,buffer
        mov     ah,02h          ; PC BIOS: read sectors
        int     13h
        jnc     .good
        mov     ah,00h          ; reset, then try again
        int     13h
        pop     dx
        pop     cx
        pop     ax
        dec     bp
        jnz     .try
        stc
        ret
.good:  pop     dx
        pop     cx
        pop     ax
        clc
        ret

; ---------------------------------------------------------------- 7: lights

lights: call    text_screen
        mov     si,lights_text
        call    print
        mov     bp,light_steps
.step:  mov     si,[bp]
        call    print
        mov     al,[bp+2]
        mov     ah,22h          ; Set LEDs
        int     0EEh
        call    delay
        call    delay
        add     bp,4
        cmp     bp,light_end
        jb      .step

press_key:
        mov     si,key_text
        call    print
wait_key:
        mov     ah,00h
        int     16h
        ret

; ---------------------------------------------------------------- text

text_screen:
        mov     ax,0001h        ; PC BIOS: 40 columns, readable on a TV
        int     10h
        ret

print_at:
        call    cursor
print:  lodsb                   ; print from si up to a 0 byte
        test    al,al
        jz      .end
        call    putc
        jmp     print
.end:   ret

putc:   pusha
        mov     ah,0Eh          ; PC BIOS: write a character
        mov     bx,000Fh
        int     10h
        popa
        ret

cursor: push    bx
        mov     ah,02h
        mov     bh,0
        int     10h
        pop     bx
        ret

hex:    aam     16              ; al as two digits
        xchg    al,ah
        call    digit
        mov     al,ah
digit:  push    ax
        add     al,'0'
        cmp     al,'9'
        jbe     .put
        add     al,7
.put:   call    putc
        pop     ax
        ret

signed: test    ax,ax
        jns     .plus
        push    ax
        mov     al,'-'
        call    putc
        pop     ax
        neg     ax
.plus:  call    decimal
        mov     si,gap_text
        jmp     print

decimal:
        mov     bx,10
        xor     cx,cx
.more:  xor     dx,dx
        div     bx
        push    dx
        inc     cx
        test    ax,ax
        jnz     .more
.put:   pop     ax
        call    digit
        loop    .put
        ret

; ---------------------------------------------------------------- data

menu_text:
        db      "MINDSET HARDWARE TESTER",13,10,13,10
        db      "1  Automatic tests",13,10
        db      "2  Picture",13,10
        db      "3  Sound",13,10
        db      "4  Keyboard",13,10
        db      "5  Joystick and mouse",13,10
        db      "6  Read a disk",13,10
        db      "7  Lights",13,10,13,10
        db      "Esc  Quit",13,10,0

auto_text:      db "AUTOMATIC TESTS",13,10,0
rom_text:       db 13,10,"BIOS ROM       ",0
version:        db "Version "
ram_text:       db 13,10,"Memory         ",0
kb_text:        db " KB ",0
at_text:        db " at ",0
chips_text:     db 13,10,"  Bad:",0
many_text:      db " over 4 chips. Bad contact?",0
main_text:      db 13,10,"  Bad: chip on the main board",0
first_chips:    db 86,67,48,35          ; bits 0-3, 4-7, 8-11, 12-15; minus the bank
address_text:   db 13,10,"Address lines  ",0
line_text:      db " line A",0
skipped_text:   db "not tested",0
display_text:   db 13,10,"Display memory ",0
chip_text:      db 13,10,"Graphics chip  ",0
clock_text:     db 13,10,"Clock running  ",0
frame_text:     db 13,10,"Frames/second  ",0
tick_text:      db 13,10,"Timer/second   ",0
ok_text:        db "OK",0
fail_text:      db "FAIL",0
modules_text:   db 13,10,13,10,"Modules in the back:",0
slot_text:      db 13,10,"  Slot ",0
id_text:        db "h, unknown",0
none_text:      db " none",0
module_names:   db 13h,"Stereo sound",0
                db 70h,"Printer",0
                db 73h,"RS-232-C",0
                db 3Fh,"1200-baud modem",0
                db 5Fh,"300-baud modem",0
                db 6Fh,"Hard disk",0
                db 0
cart_text:      db 13,10,"Cartridge ",0
empty_text:     db "none",0
cart_ram_text:  db " KB memory",0
cart_rom_text:  db "ROM ",0
cart_data_text: db "memory with files",0
passed_text:    db 13,10,13,10,"All tests passed.",0
failed_text:    db 13,10,13,10,"SOMETHING FAILED.",0
again_text:     db 13,10,"Space: again. Other keys: menu.",0

picture_text:   db "Edges on all four sides? 16 bars?",0

sound_text:     db "SOUND",13,10,13,10,"Built-in chip:",0
stereo_text:    db 13,10,"Stereo module:",0
no_stereo_text: db 13,10,"No stereo module",0
voice_text:     db " ",0
noise_text:     db " noise",0
beeper_text:    db 13,10,"Beeper",0

keyboard_text:  db "KEYBOARD    Press keys. Esc ends.",0
shift_names:    db "RSh ",0,"LSh ",0,"Ctl ",0,"Alt ",0,"Scr ",0,"Num ",0,"Cap ",0,"Ins ",0,0
blank_text:     db "-   ",0
scan_text:      db "Scan code ",0
code_text:      db "   character ",0
gap_text:       db "   ",0

joystick_text:  db "JOYSTICK AND MOUSE    A key ends.",13,10,13,10
                db "Up Down Left Right, buttons 1 2",13,10,13,10
                db "Port A",13,10,"  Mouse",13,10,13,10,13,10
                db "Port B",13,10,"  Mouse",13,10,13,10
                db "In each port, the first line is for a",13,10,"joystick and the second for a mouse.",0
switch_names:   db "UDLR12",0

disk_text:      db "READ A DISK",13,10,13,10
                db "Nothing is written to it.",13,10
                db "Drive A or B? (Esc: menu)",13,10,13,10,0
sectors_text:   db " sectors per track. Esc stops.",13,10,0
one_side_text:  db "One-sided",13,10,0
no_disk_text:   db "Cannot read it. No disk, or not",13,10,"formatted for MS-DOS?",0
bad_text:       db 13,10,13,10,"Bad tracks: ",0

lights_text:    db "LIGHTS",13,10,13,10,0
light_steps:    dw green_text,1, yellow_text,2, both_text,3, dark_text,0
light_end:
green_text:     db "green ",0
yellow_text:    db "yellow ",0
both_text:      db "both ",0
dark_text:      db "off",0
key_text:       db 13,10,13,10,"Press a key.",0

        align   2
palette dw      0000h, 1080h, 2010h, 3090h, 4002h, 5082h, 6012h, 7092h
        dw      8049h, 91C0h, 0A038h, 0B1F8h, 0C007h, 0D1C7h, 0E03Fh, 0F1FFh

; Rectangles for BLT Copy Word:  color, x, y, width, height
bars:
%assign i 0
%rep 16
        dw      i*1111h, i*20, 0, 20, 200
%assign i i+1
%endrep
edges   dw      0FFFFh,   0,   0, 320,   1
        dw      0FFFFh,   0, 199, 320,   1
        dw      0FFFFh,   0,   0,   1, 200
        dw      0FFFFh, 319,   0,   1, 200
solid   dw      0FFFFh, 0CCCCh, 0AAAAh, 9999h, 0000h
solid_end:

; Picture for BLT Copy:  address, segment, bytes per row, x and y in the picture,
;                        x and y on the screen, width, height, mask
copy    dw      checker, 0, 16, 0, 0, 16, 8, 32, 32, 0FFFFh
checker:
%rep 16
        times 8 dw 0A35Ch
        times 8 dw 5CA3h
%endrep

notes   dw      1716, 2162, 2571, 3432  ; 262, 330, 392 and 524 Hz * 6.5536

        section .bss            ; from here on, not part of the file
buffer:         resb 9*512
registers:      resb 52
moved:          resw 4
saved:          resw 20
lines:          resw 1
base:           resw 1
switches:       resw 1
failures:       resw 1
frames:         resw 1
ticks:          resw 1
video_kb:       resw 1
video_at:       resw 2
test_end:       resw 1
bad_bits:       resw 32         ; for each 32 KB bank: bits that were wrong
bad_words:      resw 1
bad_at:         resw 2
sectors:        resw 1
bad_tracks:     resw 1
old_parameters: resw 2
parameters:     resb 11
                alignb 2
video_bad:      resb 1
chip_bad:       resb 1
clock_bad:      resb 1
second:         resb 1
any:            resb 1
slot:           resb 1
chip:           resb 1
drive:          resb 1
track:          resb 1
sides:          resb 1
                resb 512
stack_end:
