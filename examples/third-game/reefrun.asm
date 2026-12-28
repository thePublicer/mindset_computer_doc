; Reef Run, the finished game. See docs/third-game.md
; Build:  cd examples/third-game
;         yasm -f bin reefrun.asm -o reefrun.com      (nasm works too)

        cpu     186
        org     100h

SPEED   equ     2               ; pixels the reef moves in each frame
WIDE    equ     21              ; tiles across the belt: one more than the screen
BELT    equ     WIDE*8          ; bytes in one of its lines
FLOOR   equ     168             ; the screen line where the belt starts
SAND    equ     5555h           ; color 5, four times in a word
TOP     equ     8               ; room for a line of text above the water
SWIM    equ     2               ; the fish's speed
THINGS  equ     12              ; most things on the screen at once

; Tile types, as set in the level editor
PEARL   equ     1
URCHIN  equ     2
JELLY   equ     3
SHARK   equ     4

; Which sound registers belong to whom: the tune has voices 2 and 3, the effects have the rest.
TUNE_BITS   equ 0000000110011000b
EFFECT_BITS equ 1111111001100111b

start:  cld
        mov     ax,0002h        ; Set Screen Mode 2: 320x200, 16 colors
        int     0EFh
        mov     bx,reef_palette
        mov     cx,16           ; 16 colors,
        xor     dx,dx           ; starting with color 0
        mov     ax,0A00h        ; Set Palette, border in color 0
        int     0EFh
        mov     ax,cs           ; the graphics chip needs full addresses,
        mov     [belt_blocks+2],ax      ; so fill in our segment
        mov     [belt_blocks+22],ax
        mov     di,sprites
        mov     cx,THINGS+1
.seg:   mov     [di+2],ax
        add     di,20
        loop    .seg
        mov     [letters_segment],ax
        mov     [string+8],ax
        mov     [score_labels+8],ax
        mov     [score_labels+18],ax
        mov     [score_digits+8],ax
        mov     [score_digits+18],ax
        mov     [big_segment],ax
        mov     ax,2401h        ; Set Sound Mode, on-board chip:
        mov     bl,2            ; mode 2, three voices with effects
        int     0EEh
        mov     si,tune_data+4  ; the first call sets every register
        mov     bx,-1
        call    set_sound
        mov     bx,on_frame
        mov     ah,0Fh          ; Set Display Interrupt Address
        int     0EFh

        call    new_game        ; the title: the reef without the fish
        mov     word [fish_shown],0
        mov     si,title_text
        mov     cx,title_len
        call    title
        call    ask

; ---------------------------------------------------------------- one game

again:  call    new_game
frame:  call    wait_frame
        call    draw            ; first the water, while it is not being shown
        call    draw_belt
        call    show_score
        call    sound_tick
        call    read_input
        jc      quit
        call    move_fish
        call    move_things
        call    scroll_reef
        jc      .home
        call    plan
        cmp     word [lives],0
        jne     frame
        mov     si,over_text
        mov     cx,over_len
        jmp     .end
.home:  mov     si,home_text
        mov     cx,home_len
        push    si
        push    cx
        mov     si,powerup_data
        mov     di,powerup_end
        call    effect
        pop     cx
        pop     si
.end:   push    si
        push    cx
        call    solid
        mov     bx,water_box    ; clear the water for the text
        mov     cx,1
        call    boxes
        pop     cx
        pop     si
        call    title
        call    ask
        jmp     again

quit:   xor     bx,bx           ; stop the frame calls before leaving!
        mov     es,bx
        mov     ah,0Fh
        int     0EFh
        push    cs
        pop     es
        mov     si,silence
        mov     bx,-1
        call    set_sound
        mov     ax,0003h        ; back to the text screen
        int     10h
        mov     ax,4C00h        ; and to DOS
        int     21h

; The BIOS calls this 60 times a second, after the last line has been shown.
on_frame:
        inc     word [cs:frames]
        retf

wait_frame:
        mov     ax,[frames]
.wait:  cmp     ax,[frames]
        je      .wait
        ret

; Wait until a button or the space bar is pressed, but ignore them for the first second.
ask:    mov     word [hold],60
.wait:  call    wait_frame
        call    draw_belt
        call    sound_tick
        call    read_input
        jnc     .go
        pop     ax              ; Esc: leave the caller too
        jmp     quit
.go:    cmp     word [hold],0
        je      .ready
        dec     word [hold]
        jmp     .wait
.ready: cmp     byte [fire],0
        je      .wait
        ret

new_game:
        mov     word [lives],3
        mov     word [pearls],0
        mov     word [safe],0
        mov     word [fish_x],40
        mov     word [fish_y],80
        mov     word [heading_x],0
        mov     word [heading_y],0
        mov     word [fish_shown],1
        mov     di,things       ; no things yet
        mov     cx,THINGS*5
        xor     ax,ax
        rep     stosw
        mov     word [sprite_count],1
        mov     word [rub_count],0
        mov     word [sprites+14],24
        xor     bx,bx           ; Fill Destination Buffer: water everywhere
        mov     ah,1Eh
        int     0EFh
        mov     bx,score_labels ; these stay as they are
        mov     cx,0200h        ; two strings, skip nothing
        mov     dl,11h          ; white
        call    strings
        mov     byte [changed],1
        call    sand
        call    new_belt
        jmp     plan

; ---------------------------------------------------------------- the sea floor

; The lowest 16 lines are plain sand. They look the same wherever the reef is, so draw them once.
sand:   call    solid
        mov     bx,sand_box
        mov     cx,1
boxes:  xor     si,si
        xor     di,di
        mov     ax,0900h        ; BLT Copy Word: boxes in one color
        int     0EFh
        ret

; Fill the belt with the first tiles of the level.
new_belt:
        mov     word [scroll],0
        mov     word [belt_x],0
        xor     ax,ax
.next:  push    ax
        call    fill_column
        pop     ax
        inc     ax
        cmp     ax,WIDE
        jb      .next
        ret

; Move the level on. The carry flag is set at its end.
scroll_reef:
        mov     ax,[belt_x]     ; the belt goes round and round
        add     ax,SPEED
        cmp     ax,WIDE*16
        jb      .belt
        sub     ax,WIDE*16
.belt:  mov     [belt_x],ax
        mov     ax,[scroll]
        add     ax,SPEED
        mov     [scroll],ax
        test    ax,15           ; has a whole tile left the screen?
        jnz     .done
        shr     ax,4
        add     ax,WIDE-1       ; then the next column of the level comes in
        cmp     ax,[reef_width]
        cmc
        jc      .end
        push    ax
        call    new_things
        pop     ax
        call    fill_column
.done:  clc
.end:   ret

; Put the floor tile of level column ax into the belt, in the place of a column that left.
fill_column:
        mov     si,ax
        mov     cl,WIDE
        div     cl              ; ah = its place in the belt
        mov     al,ah
        mov     ah,0
        shl     ax,3            ; 8 bytes for each tile
        add     ax,belt
        mov     di,ax
        mov     ax,[reef_width] ; the belt shows row 10
        mov     cx,10
        mul     cx
        add     si,ax
        mov     ah,[reef_map+si]        ; 128 bytes for each picture
        mov     al,0
        shr     ax,1
        add     ax,reef_tiles
        mov     si,ax
        mov     dx,16
.line:  mov     cx,4
        rep     movsw
        add     di,BELT-8
        dec     dx
        jnz     .line
        ret

; Copy the belt to the screen. It takes two pieces: from belt_x to its end, then its start.
draw_belt:
        mov     ax,[belt_x]
        mov     [belt_blocks+6],ax
        neg     ax
        add     ax,WIDE*16      ; so much is left of the belt
        mov     cx,1
        cmp     ax,320
        jae     .one
        mov     [belt_blocks+14],ax
        mov     [belt_blocks+30],ax     ; the second piece goes to its right
        neg     ax
        add     ax,320
        mov     [belt_blocks+34],ax
        inc     cx
        jmp     .copy
.one:   mov     word [belt_blocks+14],320
.copy:  call    solid
        mov     bx,belt_blocks
blit:   xor     dx,dx           ; no special directions
        xor     si,si
        xor     di,di
        mov     ax,0800h        ; BLT Copy
        int     0EFh
        ret

solid:  push    cx
        xor     bx,bx           ; Set Transfer Mode: copy every pixel
        mov     ah,02h
        int     0EFh
        pop     cx
        ret

; ---------------------------------------------------------------- the water

; Rub out the old pictures with water, then draw the new ones.
draw:   call    solid           ; or color 0 would rub out nothing
        mov     bx,rubs
        mov     cx,[rub_count]
        jcxz    .draw
        call    boxes
.draw:  mov     bx,0100h        ; Set Transfer Mode: color 0 is transparent
        mov     ah,02h
        int     0EFh
        mov     bx,sprites
        mov     cx,[sprite_count]
        jmp     blit

; Prepare the next picture: where to rub, and what to draw where.
plan:
        mov     si,sprites      ; everything on the screen now must go
        mov     di,rubs
        mov     cx,[sprite_count]
        mov     [rub_count],cx
.rub:   push    si
        push    cx
        xor     ax,ax           ; color 0 is water
        stosw
        add     si,10
        mov     cx,4            ; x, y, width and height are the same in both lists
        rep     movsw
        pop     cx
        pop     si
        add     si,20
        loop    .rub
        mov     ax,[fish_x]
        mov     [sprites+10],ax
        mov     ax,[fish_y]
        mov     [sprites+12],ax
        mov     ax,[frames]     ; another picture every 8 frames
        shr     ax,3
        and     ax,fish_frames-1
        imul    ax,fish_frame_bytes
        add     ax,fish_pixels
        mov     [sprites],ax
        mov     word [sprites+16],16    ; its height
        cmp     word [fish_shown],0
        je      .hide
        test    word [safe],4   ; blink while nothing can hurt it
        jz      .things
.hide:  mov     word [sprites+16],0
.things:
        mov     si,order+(THINGS-2)*2   ; the topmost things must be drawn first, because
        mov     cx,THINGS-1             ; the picture is sent from top to bottom
.sort:  mov     bx,[si]
        mov     di,[si+2]
        mov     ax,[di+4]
        cmp     ax,[bx+4]       ; is the second one higher up?
        jae     .fine
        mov     [si],di         ; then swap them
        mov     [si+2],bx
.fine:  sub     si,2
        loop    .sort

        mov     si,order
        mov     di,sprites+20
        mov     cx,THINGS
        mov     bp,1            ; bp = number of sprites
.thing: lodsw
        mov     bx,ax
        cmp     word [bx],0
        je      .next
        mov     ax,[bx+2]
        mov     [di+10],ax
        mov     ax,[bx+4]
        mov     [di+12],ax
        mov     ax,[frames]     ; two pictures, 16 frames each
        shr     ax,4
        and     ax,1
        add     ax,[bx+8]
        shl     ax,7            ; 128 bytes for each tile
        add     ax,reef_tiles
        mov     [di],ax
        add     di,20
        inc     bp
.next:  loop    .thing
        mov     [sprite_count],bp
        ret

; ---------------------------------------------------------------- the fish

move_fish:
        cmp     word [safe],0
        je      .swim
        dec     word [safe]
.swim:  mov     ax,[heading_x]
        add     ax,[fish_x]
        cmp     ax,320-24       ; unsigned, so -2 is far too much as well
        ja      .up
        mov     [fish_x],ax
.up:    mov     ax,[heading_y]
        add     ax,[fish_y]
        cmp     ax,TOP
        jb      .done
        cmp     ax,FLOOR-16
        ja      .done
        mov     [fish_y],ax
.done:  ret

; Sets heading_x and heading_y to -SWIM, 0 or SWIM, [fire] when the button or the space bar
; goes down, and the carry flag for Esc.
read_input:
        mov     byte [fire],0
        mov     ah,01h          ; PC BIOS: is a key waiting?
        int     16h
        jz      .joystick
        mov     ah,00h          ; yes: fetch it
        int     16h
        cmp     al,27           ; Esc
        jne     .key
        stc
        ret
.key:   xor     bx,bx           ; an arrow starts the fish, any other key stops it
        xor     cx,cx
        cmp     al,' '
        jne     .left
        mov     byte [fire],1
.left:  cmp     ah,4Bh
        jne     .right
        mov     bx,-SWIM
.right: cmp     ah,4Dh
        jne     .north
        mov     bx,SWIM
.north: cmp     ah,48h
        jne     .south
        mov     cx,-SWIM
.south: cmp     ah,50h
        jne     .turn
        mov     cx,SWIM
.turn:  mov     [heading_x],bx
        mov     [heading_y],cx
.joystick:
        mov     ah,1Fh          ; Joystick / Mouse I/O: a switch that is on reads as 0
        int     0EEh
        or      ah,00001111b    ; directions from port A, buttons from either port
        and     al,ah
        test    al,00001111b    ; all four directions at once is a mouse, not a joystick
        jnz     .joy
        or      al,00001111b
.joy:   not     al
        mov     ah,al
        and     ah,00110000b    ; buttons 1 and 2
        jz      .stick
        cmp     byte [button],0 ; only when it was up before
        jne     .stick
        mov     byte [fire],1
.stick: mov     [button],ah
        and     al,00001111b
        jnz     .moved
        cmp     byte [stick],0  ; let go just now: stop
        je      .done
.moved: mov     [stick],al
        xor     bx,bx
        xor     cx,cx
        test    al,00000001b    ; up
        jz      .j1
        sub     cx,SWIM
.j1:    test    al,00000010b    ; down
        jz      .j2
        add     cx,SWIM
.j2:    test    al,00000100b    ; left
        jz      .j3
        sub     bx,SWIM
.j3:    test    al,00001000b    ; right
        jz      .j4
        add     bx,SWIM
.j4:    mov     [heading_x],bx
        mov     [heading_y],cx
.done:  clc
        ret

; ---------------------------------------------------------------- pearls and animals

; Level column ax comes in at the right edge. Whatever it has above the floor becomes a thing.
new_things:
        mov     si,reef_map
        add     si,ax
        mov     dx,TOP          ; dx = y
.row:   mov     bl,[si]
        mov     bh,0
        mov     al,[reef_types+bx]
        mov     ah,0
        or      ax,ax
        jz      .next
        mov     di,things       ; find a free place in the list
        mov     cx,THINGS
.find:  cmp     word [di],0
        je      .free
        add     di,10
        loop    .find
        jmp     .next           ; none: leave it out
.free:  mov     [di],ax         ; what it is
        mov     word [di+2],320 ; x
        mov     [di+4],dx       ; y
        mov     word [di+6],0   ; its age
        mov     [di+8],bx       ; its first picture
.next:  add     si,[reef_width]
        add     dx,16
        cmp     dx,FLOOR
        jb      .row
        ret

move_things:
        mov     si,things
        mov     cx,THINGS
.thing: cmp     word [si],0
        je      .next
        mov     ax,SPEED        ; everything drifts by with the floor
        cmp     word [si],SHARK
        jne     .left
        add     ax,2            ; but sharks come at you
.left:  sub     [si+2],ax
        cmp     word [si+2],-16
        jg      .here
        mov     word [si],0     ; out on the left
        jmp     .next
.here:  cmp     word [si],JELLY
        jne     .hit
        mov     bx,[si+6]       ; up for 32 frames, down for 32
        inc     word [si+6]
        and     bx,32
        shr     bx,4            ; 0 or 2
        dec     bx              ; -1 or 1
        mov     ax,[si+4]
        add     ax,bx
        cmp     ax,TOP          ; not into the text or the floor
        jb      .hit
        cmp     ax,FLOOR-16
        ja      .hit
        mov     [si+4],ax
.hit:   call    meet
.next:  add     si,10
        loop    .thing
        ret

; Does the thing at si touch the fish?
meet:   mov     ax,[si+2]       ; how far apart are the middles?
        sub     ax,[fish_x]
        sub     ax,4            ; the fish is 8 pixels wider
        mov     dx,[si+4]
        sub     dx,[fish_y]
        add     ax,14           ; less than 15 sideways,
        cmp     ax,28
        ja      .done
        add     dx,10           ; and less than 11 up or down?
        cmp     dx,20
        ja      .done
        cmp     word [si],PEARL
        jne     .hurt
        mov     word [si],0     ; gone: the next draw rubs it out
        inc     word [pearls]
        mov     byte [changed],1
        push    si
        mov     si,coin_data
        mov     di,coin_end
        call    effect
        pop     si
        ret
.hurt:  cmp     word [safe],0
        jne     .done
        dec     word [lives]
        mov     word [safe],90
        mov     byte [changed],1
        push    si
        mov     si,hit_data
        mov     di,hit_end
        call    effect
        pop     si
.done:  ret

; ---------------------------------------------------------------- text

; Draw the numbers, but only when they have changed.
show_score:
        cmp     byte [changed],0
        je      .done
        mov     byte [changed],0
        call    solid
        mov     bx,score_boxes  ; rub out the old ones
        mov     cx,2
        call    boxes
        mov     ax,[pearls]
        aam                     ; ah = tens, al = ones
        add     ax,3030h        ; '00'
        xchg    al,ah
        mov     [pearl_digits],ax
        mov     al,[lives]
        add     al,'0'
        mov     [lives_digit],al
        mov     bx,score_digits
        mov     cx,0200h        ; two strings, skip nothing
        mov     dl,11h          ; white
        jmp     strings
.done:  ret

; Write cx characters from si in the middle of the line at dx, in color bl.
text:   mov     [string+6],si
        mov     [string+4],cx
        mov     [string+2],dx
        push    bx
        mov     di,[font]
        xor     ax,ax           ; how wide will it be? Ask the font.
.width: mov     bl,[si]
        inc     si
        sub     bl,[di+12]      ; its first character
        mov     bh,0
        shl     bx,2
        add     al,[di+14+bx+2] ; the width of this one
        adc     ah,0
        add     al,[di+1]       ; and the space between two
        adc     ah,0
        loop    .width
        neg     ax
        add     ax,320
        shr     ax,1
        mov     [string],ax
        pop     dx              ; dl = color, twice in a byte
        mov     bx,string
        mov     cx,0100h        ; one string, skip nothing
strings:
        push    bx
        push    cx
        mov     bx,[font]       ; Set Font Pointer
        mov     ah,1Fh
        int     0EFh
        mov     bx,0100h        ; Set Transfer Mode: transparent
        mov     ah,02h
        int     0EFh
        pop     cx
        pop     bx
        mov     dh,0            ; from left to right
        xor     si,si
        xor     di,di
        mov     ax,2100h        ; BLT String
        int     0EFh
        mov     ah,18h          ; wait for the graphics chip
        int     0EFh
        ret

; Write cx characters from si in large yellow letters with a shadow, and how to go on.
title:  mov     word [font],big_font
        push    si
        push    cx
        mov     dx,72
        mov     bl,0FFh         ; dark blue
        call    text
        pop     cx
        pop     si
        mov     dx,70
        mov     bl,0AAh         ; yellow
        call    text
        mov     word [font],letters_font
        mov     si,ask_text
        mov     cx,ask_len
        mov     dx,100
        mov     bl,11h          ; white
        jmp     text

; ---------------------------------------------------------------- sound

; Start the effect at si, which ends at di.
effect: mov     [effect_now],si
        mov     [effect_now+2],di
        mov     word [effect_now+4],0
        ret

; Call once per frame. A player goes through a list of events: when to write what.
sound_tick:
        mov     di,tune_now
        call    .player
        mov     di,effect_now
.player:
        mov     si,[di]
        or      si,si
        jz      .done
        mov     ax,[di+4]
        inc     word [di+4]
        cmp     ax,[si]         ; is it time for the next event?
        jne     .done
        cmp     si,[di+2]
        je      .end
        mov     bx,[si+2]       ; the registers it wants to change,
        and     bx,[di+6]       ; as far as they belong to this player
        add     si,4
        mov     [di],si
        add     word [di],26
        jmp     set_sound
.done:  ret
.end:   mov     ax,[di+8]       ; the tune starts again, an effect does not
        mov     [di],ax
        mov     word [di+4],0
        or      ax,ax
        jnz     .player
        mov     si,silence
        mov     bx,0000000001000000b    ; volume of voice 1

; Copy the sound registers at si to the chip, as far as bx has bits for them.
set_sound:
        xor     cx,cx           ; nothing for the stereo module
        mov     ax,2501h        ; Set Sound Registers, on-board chip
        int     0EEh
        ret

; ---------------------------------------------------------------- data

        align   2
frames      dw  0
scroll      dw  0               ; how far the level has moved, in pixels
belt_x      dw  0               ; where the screen's left edge is on the belt
fish_x      dw  40
fish_y      dw  80
heading_x   dw  0
heading_y   dw  0
sprite_count dw 1
rub_count   dw  0
pearls      dw  0
lives       dw  0
safe        dw  0               ; frames until something can hurt the fish
fish_shown  dw  0
hold        dw  0
; Players:      next event, last, time, their registers, where to start again
tune_now    dw  tune_data, tune_end, 0, TUNE_BITS, tune_data
effect_now  dw  0, 0, 0, EFFECT_BITS, 0
fire        db  0
button      db  0
stick       db  0
changed     db  0
silence times 26 db 0

pearl_label  db "PEARLS"
lives_label  db "LIVES"
pearl_digits db "00"
lives_digit  db "3"
over_text    db "GAME OVER"
over_len     equ $-over_text
home_text    db "HOME AT LAST!"
home_len     equ $-home_text
title_text   db "REEF RUN"
title_len    equ $-title_text
ask_text     db "PRESS SPACE OR BUTTON"
ask_len      equ $-ask_text
        align   2
font        dw  letters_font
string      dw  0, 0, 0, 0, 0   ; for BLT String: x, y, length, address, segment
score_labels dw 80, 0, 6, pearl_label, 0
            dw  184, 0, 5, lives_label, 0
score_digits dw 136, 0, 2, pearl_digits, 0
            dw  232, 0, 1, lives_digit, 0
water_box   dw  0, 0, TOP, 320, FLOOR-TOP       ; for BLT Copy Word: color, x, y, width, height
score_boxes dw  0, 136, 0, 16, 8
            dw  0, 232, 0, 8, 8

; Pictures for BLT Copy:  address, segment, bytes per row, x and y in the picture,
;                         x and y on the screen, width, height, mask
        align   2
sand_box dw     SAND, 0, FLOOR+16, 320, 16      ; for BLT Copy Word: color, x, y, width, height
belt_blocks:
        dw      belt, 0, BELT, 0, 0, 0, FLOOR, 320, 16, 0FFFFh
        dw      belt, 0, BELT, 0, 0, 0, FLOOR, 0, 16, 0FFFFh
sprites:
        dw      fish_pixels, 0, fish_stride, 0, 0, 40, 80, 24, 16, 0FFFFh
%rep THINGS
        dw      0, 0, 8, 0, 0, 0, 0, 16, 16, 0FFFFh
%endrep
things: times THINGS*5 dw 0     ; what it is, x, y, age, first picture
order:                          ; addresses of the things, from top to bottom
%assign i 0
%rep THINGS
        dw      things+i*10
%assign i i+1
%endrep

%include "reef.asm"
%include "fish.asm"
%include "letters.asm"
%include "big.asm"
%include "tune.asm"
%include "coin.asm"
%include "hit.asm"
%include "powerup.asm"

        section .bss
        alignb  2
belt:   resb    BELT*16
rubs:   resw    (THINGS+1)*5
