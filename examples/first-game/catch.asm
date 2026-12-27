; Star Catcher, the finished game. See docs/first-game.md
; Build:  yasm -f bin catch.asm -o catch.com      (nasm works too)

        cpu     186
        org     100h

BASKET_Y equ    168
FLOOR_Y  equ    184
STARS    equ    2
SPEED    equ    5               ; pixels the basket moves per frame

start:  cld
        mov     ax,0002h        ; Set Screen Mode 2: 320x200, 16 colors
        int     0EFh
        mov     bx,palette
        mov     cx,16           ; 16 colors,
        xor     dx,dx           ; starting with color 0
        mov     ax,0A00h        ; Set Palette, border in color 0
        int     0EFh

        mov     bx,on_frame
        mov     ah,0Fh          ; Set Display Interrupt Address: call es:bx each frame
        int     0EFh

        mov     ax,cs           ; the graphics chip needs full addresses,
        mov     di,sprites      ; so fill in our segment
        mov     cx,STARS+1
.seg:   mov     [di+2],ax
        add     di,20
        loop    .seg

        mov     ax,2401h        ; Set Sound Mode, on-board chip:
        mov     bl,1            ; mode 1, four sine voices
        int     0EEh

        mov     dx,0A0Eh        ; row 10, column 14
        mov     si,title_text
        mov     cx,title_len
        call    text
        call    ask

; ---------------------------------------------------------------- one game

new_game:
        mov     bx,2222h        ; fill the screen with color 2 (four pixels per word)
        mov     ah,1Eh          ; Fill Dest Buffer
        int     0EFh
        mov     bx,scenery
        mov     cx,2
        call    fill
        mov     word [score],0
        mov     word [lives],3
        mov     word [heading],0
        mov     word [basket+10],144
        mov     di,star
        mov     dx,24           ; spread the stars out
.place: call    random_x
        mov     [di+10],ax
        mov     [di+12],dx
        add     dx,76
        add     di,20
        cmp     di,sprites_end
        jb      .place
        call    remember
        call    show_score

frame:  call    wait_frame
        call    draw            ; first, while the screen is not being shown
        call    sound_tick
        call    remember
        call    read_input
        jc      quit
        call    move_basket
        call    move_stars
        cmp     word [lives],0
        jne     frame

; ---------------------------------------------------------------- game over

        call    draw            ; show where everything ended up
        mov     dx,0A0Fh        ; row 10, column 15
        mov     si,over_text
        mov     cx,over_len
        call    text
        mov     ax,LOW_NOTE
        mov     cx,40
        call    play
        call    ask
        jmp     new_game

; Wait for a button or the space bar, but ignore them for the first second.
ask:    mov     dx,0C09h
        mov     si,ask_text
        mov     cx,ask_len
        call    text
        mov     word [hold],60
.wait:  call    wait_frame
        call    sound_tick
        call    read_input
        jc      quit
        cmp     word [hold],0
        je      .ready
        dec     word [hold]
        jmp     .wait
.ready: cmp     byte [button],0
        je      .wait
        ret

quit:   xor     bx,bx           ; stop the frame calls before leaving!
        mov     es,bx
        mov     ah,0Fh
        int     0EFh
        push    cs
        pop     es
        mov     word [sound_left],1
        call    sound_tick      ; silence
        mov     ax,0003h        ; back to the text screen
        int     10h
        mov     ax,4C00h        ; and to DOS
        int     21h

; ---------------------------------------------------------------- drawing

; The BIOS far-calls this 60 times a second. It must keep every register and end in retf.
on_frame:
        inc     word [cs:frames]
        retf

wait_frame:
        mov     ax,[frames]
.same:  cmp     ax,[frames]
        je      .same
        ret

; Rub out the sprites where they were, then draw them where they are now.
draw:   mov     bx,old
        mov     cx,STARS+1
        call    fill
        mov     bx,0100h        ; Set Transfer Mode: color 0 is transparent, plain copy
        mov     ah,02h
        int     0EFh
        mov     bx,sprites
        mov     cx,STARS+1      ; this many blocks
        xor     dx,dx           ; no special directions
        xor     si,si           ; measured from the corner of the screen
        xor     di,di
        mov     ax,0800h        ; BLT Copy
        int     0EFh
        jmp     gcp_wait

; Draw cx plain rectangles from the list at bx.
fill:   xor     si,si
        xor     di,di
        mov     ax,0900h        ; BLT Copy Word
        int     0EFh
gcp_wait:
        mov     ah,18h          ; wait until the graphics chip has finished
        int     0EFh
        ret

; Note where the sprites are, for the next draw.
remember:
        mov     si,sprites
        mov     di,old
        mov     cx,STARS+1
.next:  mov     ax,[si+10]
        mov     [di+2],ax
        mov     ax,[si+12]
        mov     [di+4],ax
        add     si,20
        add     di,10
        loop    .next
        ret

; Write cx characters from si at row dh, column dl.
text:   push    cx
        push    si
        mov     ah,02h          ; PC BIOS: move the cursor
        mov     bh,0
        int     10h
        pop     si
        pop     cx
        mov     bx,000Fh        ; page 0, white
        mov     ah,00h          ; Write TTY String
        int     0EEh
        ret

show_score:
        mov     ax,[score]
        mov     di,score_digits+2
        mov     bl,10
.digit: div     bl              ; al = the rest, ah = this digit
        add     ah,'0'
        mov     [di],ah
        mov     ah,0
        dec     di
        cmp     di,score_digits
        jae     .digit
        mov     al,[lives]
        add     al,'0'
        mov     [lives_digit],al
        mov     dx,0001h        ; row 0, column 1
        mov     si,score_text
        mov     cx,score_len
        jmp     text

; ---------------------------------------------------------------- input

; Sets [heading] to the direction in pixels per frame, [button] when a button or the space bar
; is pressed, and the carry flag for Esc.
read_input:
        mov     byte [button],0
        mov     ah,01h          ; PC BIOS: is a key waiting?
        int     16h
        jz      .joystick
        mov     ah,00h          ; yes: fetch it
        int     16h
        cmp     al,27           ; Esc
        je      .escape
        cmp     al,' '
        jne     .arrows
        mov     byte [button],1
.arrows:
        mov     bx,-SPEED
        cmp     ah,4Bh          ; left arrow
        je      .turn
        neg     bx
        cmp     ah,4Dh          ; right arrow
        je      .turn
        xor     bx,bx           ; any other key stops
.turn:  mov     [heading],bx
.joystick:
        mov     ah,1Fh          ; Joystick / Mouse I/O: a switch that is on reads as 0
        int     0EEh
        or      ah,00001111b    ; directions from port A, buttons from either port
        and     al,ah
        test    al,00001111b    ; all four directions at once is a mouse, not a joystick
        jnz     .joy
        or      al,00001111b
.joy:   not     al
        test    al,00110000b    ; buttons 1 and 2
        jz      .left
        mov     byte [button],1
.left:  test    al,00000100b
        jz      .right
        mov     word [heading],-SPEED
        jmp     .stick
.right: test    al,00001000b
        jz      .centered
        mov     word [heading],SPEED
.stick: mov     byte [stick],1
        clc
        ret
.centered:
        cmp     byte [stick],0  ; joystick let go: stop
        je      .done
        mov     byte [stick],0
        mov     word [heading],0
.done:  clc
        ret
.escape:
        stc
        ret

; ---------------------------------------------------------------- the rules

move_basket:
        mov     ax,[basket+10]
        add     ax,[heading]
        jns     .right
        xor     ax,ax           ; stop at the left edge
.right: cmp     ax,320-32
        jbe     .store
        mov     ax,320-32       ; and at the right edge
.store: mov     [basket+10],ax
        ret

move_stars:
        mov     di,star
.next:  mov     ax,[score]      ; one pixel per frame, and faster every ten points
        mov     bl,10
        div     bl
        mov     ah,0
        inc     ax
        cmp     ax,4
        jbe     .speed
        mov     ax,4
.speed: add     [di+12],ax
        mov     ax,[di+12]
        cmp     ax,BASKET_Y-8   ; low enough to be caught?
        jb      .falling
        mov     bx,[di+10]
        sub     bx,[basket+10]
        add     bx,8            ; caught when -8 <= star - basket <= 24
        cmp     bx,32
        jbe     .caught
        cmp     ax,FLOOR_Y-16   ; not caught: on the floor yet?
        jb      .falling
        dec     word [lives]
        mov     ax,LOW_NOTE
        mov     cx,15
        call    play
        jmp     .again
.caught:
        inc     word [score]
        mov     ax,HIGH_NOTE
        mov     cx,5
        call    play
.again: call    random_x        ; back to the top, somewhere else
        mov     [di+10],ax
        mov     word [di+12],16
        push    di
        call    show_score
        pop     di
        cmp     word [lives],0
        je      .done
.falling:
        add     di,20
        cmp     di,sprites_end
        jb      .next
.done:  ret

; ax = a random place for a star, 24 to 279.
random_x:
        mov     ax,[seed]
        add     ax,[frames]     ; the player's timing makes every game different
        jnz     .go
        inc     ax
.go:    shr     ax,1
        jnc     .even
        xor     ax,0B400h
.even:  mov     [seed],ax
        and     ax,255
        add     ax,24
        ret

; ---------------------------------------------------------------- sound

HIGH_NOTE equ   5767            ; 880 Hz * 6.5536
LOW_NOTE  equ   721             ; 110 Hz * 6.5536

; Play note ax for cx frames on voice 1.
play:   mov     [sound_left],cx
        mov     [sound_regs+2],ax
        mov     byte [sound_regs+10],200
set_sound:
        push    di
        mov     si,sound_regs
        mov     bx,0044h        ; send voice 1's pitch (bit 2) and volume (bit 6)
        xor     cx,cx           ; nothing for the stereo module
        mov     ax,2501h        ; Set Sound Registers, on-board chip
        int     0EEh
        pop     di
        ret

; Call once per frame: ends the note when its time is up.
sound_tick:
        cmp     word [sound_left],0
        je      .quiet
        dec     word [sound_left]
        jnz     .quiet
        mov     byte [sound_regs+10],0
        jmp     set_sound
.quiet: ret

; ---------------------------------------------------------------- data

frames      dw  0
score       dw  0
lives       dw  0
heading     dw  0
hold        dw  0
seed        dw  1
sound_left  dw  0
button      db  0
stick       db  0

score_text   db "SCORE "
score_digits db "000                  LIVES "
lives_digit  db "3"
score_len    equ $-score_text
title_text   db "STAR CATCHER"
title_len    equ $-title_text
over_text    db "GAME OVER"
over_len     equ $-over_text
ask_text     db "PRESS SPACE OR BUTTON"
ask_len      equ $-ask_text

; Each color works twice: bits 15-12 for an RGB monitor, bits 8-0 (blue, green, red) for a TV.
palette dw      0000h, 10C0h, 1080h, 30D8h, 4003h, 50C3h, 601Bh, 70DBh
        dw      8049h, 91C0h, 0A038h, 0B1F8h, 0C007h, 0D1C7h, 0E03Fh, 0F1FFh

; Rectangles for BLT Copy Word:  color, x, y, width, height
scenery dw      0000h,   0,   0, 320,   8       ; behind the score
        dw      6666h,   0, FLOOR_Y, 320, 16    ; the floor
old     dw      2222h,   0,   0,  32,  16       ; where the basket was
%rep STARS
        dw      2222h,   0,   0,  16,  16       ; where each star was
%endrep

; Pictures for BLT Copy:  address, segment, bytes per row, x and y in the picture,
;                         x and y on the screen, width, height, mask
sprites:
basket  dw      basket_pic, 0, 16, 0, 0, 144, BASKET_Y, 32, 16, 0FFFFh
star:
%rep STARS
        dw      star_pic, 0, 8, 0, 0, 0, 24, 16, 16, 0FFFFh
%endrep
sprites_end:

sound_regs times 26 db 0

; One hexadecimal digit per pixel. Color 0 is see-through.
        align   2
star_pic:
        db      00h,00h,00h,0Eh,0E0h,00h,00h,00h
        db      00h,00h,00h,0Eh,0E0h,00h,00h,00h
        db      00h,00h,00h,0EEh,0EEh,00h,00h,00h
        db      00h,00h,00h,0EEh,0EEh,00h,00h,00h
        db      00h,00h,00h,0EFh,0EEh,00h,00h,00h
        db      0EEh,0EEh,0EEh,0FFh,0EEh,0EEh,0EEh,0EEh
        db      0Eh,0EEh,0EFh,0FFh,0EEh,0EEh,0EEh,0E0h
        db      00h,0EEh,0EFh,0FEh,0EEh,0EEh,0EEh,00h
        db      00h,0Eh,0EEh,0EEh,0EEh,0EEh,0E0h,00h
        db      00h,00h,0EEh,0EEh,0EEh,0EEh,00h,00h
        db      00h,00h,0EEh,0EEh,0EEh,0EEh,00h,00h
        db      00h,0Eh,0EEh,0EEh,0EEh,0EEh,0E0h,00h
        db      00h,0Eh,0EEh,0E0h,0Eh,0EEh,0E0h,00h
        db      00h,0EEh,0EEh,00h,00h,0EEh,0EEh,00h
        db      00h,0EEh,00h,00h,00h,00h,0EEh,00h
        db      00h,00h,00h,00h,00h,00h,00h,00h

basket_pic:
        times 2 db 0CCh
        times 12 db 00h
        times 2 db 0CCh
        times 2 db 0C4h
        times 12 db 00h
        times 2 db 4Ch
%rep 4
        times 16 db 0CCh
        times 8 db 0C4h,44h
%endrep
%rep 2
        db      0Ch
        times 14 db 0CCh
        db      0C0h
%endrep
%rep 2
        db      00h
        times 14 db 0CCh
        db      00h
%endrep
        times 32 db 0
