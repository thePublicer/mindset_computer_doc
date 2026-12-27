; Gem Cave, the finished game. See docs/second-game.md
; Build:  tools/makelevel.py examples/second-game/level.json -o examples/second-game/level.asm
;         cd examples/second-game
;         yasm -f bin gemcave.asm -o gemcave.com      (nasm works too)

        cpu     186
        org     100h

; Positions count sixteenths of a pixel, so a tile is 256 of them.
WALK    equ     24              ; one and a half pixels per frame
GRAVITY equ     4               ; added to the falling speed every frame
JUMP    equ     76              ; speed upward at the start of a jump
FASTEST equ     96              ; falling never gets faster than this
CRAWL   equ     10              ; speed of a slime

; The hero's body is a little smaller than the picture.
LEFT    equ     3*16
RIGHT   equ     13*16-1
HEAD    equ     1*16
FEET    equ     16*16-1

; Tile types, as set in the level editor
WALL    equ     1
SPIKES  equ     2
GEM     equ     3
DOOR    equ     4
SLIME   equ     5
START   equ     6

; Tile numbers the program uses by name
SHUT    equ     6
OPEN    equ     7
SLIMY   equ     8
HERO    equ     10

ACROSS  equ     20              ; a room is 20 by 12 tiles
DOWN    equ     12
TOP     equ     8               ; room for a line of text above it
SLIMES  equ     4               ; most slimes in one room

start:  cld
        mov     ax,0002h        ; Set Screen Mode 2: 320x200, 16 colors
        int     0EFh
        mov     bx,level_palette
        mov     cx,16           ; 16 colors,
        xor     dx,dx           ; starting with color 0
        mov     ax,0A00h        ; Set Palette, border in color 0
        int     0EFh
        mov     ax,cs           ; the graphics chip needs full addresses,
        mov     di,cells        ; so fill in our segment
        mov     cx,ACROSS+1+SLIMES
.seg:   mov     [di+2],ax
        add     di,20
        loop    .seg
        call    mirror_hero

        mov     bx,on_frame
        mov     ah,0Fh          ; Set Display Interrupt Address: call es:bx each frame
        int     0EFh
        mov     ax,2401h        ; Set Sound Mode, on-board chip:
        mov     bl,1            ; mode 1, four sine voices
        int     0EEh

        call    new_map
        call    draw_room
        mov     dx,030Fh        ; row 3, column 15
        mov     si,title_text
        mov     cx,title_len
        call    text
        call    ask

; ---------------------------------------------------------------- one game

new_game:
        call    new_map
        mov     word [lives],3
        call    enter_room

frame:  call    wait_frame
        call    draw            ; first, while the screen is not being shown
        call    sound_tick
        call    music_tick
        call    read_input
        jnc     .play
        jmp     quit
.play:  call    move_hero
        call    move_slimes
        call    touch
        cmp     byte [won],0
        jne     .won
        cmp     word [lives],0
        je      .over
        call    which_room
        cmp     al,[room]
        jne     .room
        call    plan
        jmp     frame
.room:  call    enter_room
        jmp     frame

.won:   mov     si,won_text
        mov     cx,won_len
        jmp     .end
.over:  mov     si,over_text
        mov     cx,over_len
.end:   mov     dx,030Fh
        call    text
        call    ask
        jmp     new_game

; Wait for a button or the space bar, but ignore them for the first second.
ask:    mov     dx,0509h
        mov     si,ask_text
        mov     cx,ask_len
        call    text
        mov     word [hold],60
.wait:  call    wait_frame
        call    sound_tick
        call    music_tick
        call    read_input
        jc      quit
        cmp     word [hold],0
        je      .ready
        dec     word [hold]
        jmp     .wait
.ready: cmp     byte [jump],0
        je      .wait
        mov     byte [jump],0
        ret

quit:   xor     bx,bx           ; stop the frame calls before leaving!
        mov     es,bx
        mov     ah,0Fh
        int     0EFh
        push    cs
        pop     es
        mov     word [sound_regs+10],0
        call    set_sound       ; silence
        mov     ax,0003h        ; back to the text screen
        int     10h
        mov     ax,4C00h        ; and to DOS
        int     21h

; ---------------------------------------------------------------- the level

; Copy the level, so that a new game has all its gems again. Count them, and find the hero.
new_map:
        mov     si,level_map
        mov     di,map
        mov     byte [gems],0
        mov     byte [won],0
        xor     dx,dx           ; dl = column, dh = row
.next:  lodsb
        mov     bl,al
        mov     bh,0
        mov     ah,[level_types+bx]
        cmp     ah,GEM
        jne     .hero
        inc     byte [gems]
.hero:  cmp     ah,START
        jne     .slime
        mov     byte [hero_x+1],dl      ; the high byte counts whole tiles
        mov     byte [hero_x],0
        mov     byte [hero_y+1],dh
        mov     byte [hero_y],0
        jmp     .clear
.slime: cmp     ah,SLIME
        jne     .store
.clear: mov     al,0            ; the hero and slimes are not part of the scenery
.store: stosb
        inc     dl
        cmp     dl,[level_width]
        jb      .next
        mov     dl,0
        inc     dh
        cmp     dh,DOWN
        jb      .next
        call    which_room
        mov     [room],al
        ret

; al = the room that the hero's middle is in.
which_room:
        mov     ax,[hero_x]
        add     ax,8*16
        mov     al,ah           ; the tile column
        mov     ah,0
        mov     bl,ACROSS
        div     bl
        ret

; Start in the room where the hero is now.
enter_room:
        call    which_room
        mov     [room],al
        mov     ax,[hero_x]     ; come back here after losing a life
        mov     [enter_x],ax
        mov     ax,[hero_y]
        mov     [enter_y],ax
        mov     word [safe],60

        mov     al,[room]       ; look for slimes in the untouched level
        mov     bl,ACROSS
        mul     bl
        mov     dl,al           ; dl = column, dh = row
        mov     dh,0
        mov     si,ax
        add     si,level_map
        mov     di,slimes
        mov     word [slime_count],0
.row:   mov     cx,ACROSS
.tile:  lodsb
        mov     bl,al
        mov     bh,0
        cmp     byte [level_types+bx],SLIME
        jne     .next
        cmp     word [slime_count],SLIMES
        jae     .next
        mov     bh,dl
        mov     bl,0
        mov     [di],bx         ; x
        mov     bh,dh
        mov     [di+2],bx       ; y
        mov     word [di+4],CRAWL
        add     di,6
        inc     word [slime_count]
.next:  inc     dl
        loop    .tile
        sub     dl,ACROSS
        inc     dh
        add     si,[level_width]
        sub     si,ACROSS
        cmp     dh,DOWN
        jb      .row

        call    draw_room
        call    show_score
        call    plan
        mov     word [cell_count],0     ; nothing to rub out in a new room
        ret

; al = type of the tile at ax, dx, and si = its place in the map.
look:   mov     bl,ah           ; the high byte of a position counts whole tiles
        mov     al,dh
        mul     byte [level_width]
        mov     bh,0
        add     ax,bx
        add     ax,map
        mov     si,ax
        mov     bl,[si]
        mov     al,[level_types+bx]
        ret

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

; ax = address of the picture for the map's tile at si, which moves on.
picture:
        lodsb
        mov     ah,al           ; 128 bytes for each: times 256,
        mov     al,0
        shr     ax,1            ; divided by 2
        add     ax,level_tiles
        ret

; Draw the whole room, one row of tiles at a time.
draw_room:
        mov     al,[room]
        mov     bl,ACROSS
        mul     bl
        mov     si,ax
        add     si,map
        mov     word [cell_count],ACROSS
        xor     dx,dx           ; dx = y
.row:   mov     di,cells
        xor     cx,cx           ; cx = x
.tile:  call    picture
        mov     [di],ax
        mov     [di+10],cx
        mov     [di+12],dx
        add     di,20
        add     cx,16
        cmp     cx,320
        jb      .tile
        add     si,[level_width]
        sub     si,ACROSS
        push    si
        push    dx
        call    draw_cells
        pop     dx
        pop     si
        add     dx,16
        cmp     dx,DOWN*16
        jb      .row
        ret

; Draw one tile again, the map's tile at di. If it is in another room, it is off the screen, and
; the graphics chip leaves it out.
draw_tile:
        push    cx
        push    di
        mov     si,di
        mov     ax,di
        sub     ax,map
        div     byte [level_width]      ; al = row, ah = column
        mov     dl,al
        mov     dh,0
        shl     dx,4
        mov     cl,ah
        mov     ch,0
        mov     al,[room]
        mov     bl,ACROSS
        mul     bl
        sub     cx,ax
        shl     cx,4
        call    picture
        mov     [cells],ax
        mov     [cells+10],cx
        mov     [cells+12],dx
        mov     word [cell_count],1
        call    draw_cells
        pop     di
        pop     cx
        ret

draw_cells:
        xor     bx,bx           ; Set Transfer Mode: copy every pixel
        mov     ah,02h
        int     0EFh
        mov     bx,cells
        mov     cx,[cell_count]
copy:   jcxz    .none
        xor     dx,dx           ; no special directions
        xor     si,si           ; measured from the left edge
        mov     di,TOP          ; and from below the text
        mov     ax,0800h        ; BLT Copy
        int     0EFh
        mov     ah,18h          ; wait until the graphics chip has finished
        int     0EFh
.none:  ret

; Put back the scenery where the sprites were, then draw them where they are now.
draw:   call    draw_cells
        mov     bx,0100h        ; Set Transfer Mode: color 0 is transparent, plain copy
        mov     ah,02h
        int     0EFh
        mov     bx,sprites
        mov     cx,[slime_count]
        inc     cx              ; and the hero
        jmp     copy

; Get everything ready for the next draw.
plan:   mov     di,cells        ; first the tiles behind each sprite on the screen
        mov     bx,sprites
        mov     cx,[slime_count]
        inc     cx
.sprite:
        mov     ax,[bx+12]      ; y
        and     ax,-16
        mov     dx,ax
        shr     ax,4
        mul     byte [level_width]
        mov     si,ax
        mov     al,[room]
        mov     ah,ACROSS
        mul     ah
        add     si,ax
        mov     ax,[bx+10]      ; x, which may be a little less than 0
        sar     ax,4
        add     si,ax
        add     si,map
        shl     ax,4
        call    .two            ; four tiles, two above and two below
        add     si,[level_width]
        sub     si,2
        sub     ax,32
        add     dx,16
        call    .two
        add     bx,20
        loop    .sprite
        mov     ax,di
        sub     ax,cells
        mov     cl,20
        div     cl
        mov     ah,0
        mov     [cell_count],ax

        mov     al,[room]       ; then the sprites in their new places
        mov     bl,ACROSS
        mul     bl
        shl     ax,4
        mov     bp,ax           ; bp = x of the room's left edge
        mov     ax,[hero_x]
        shr     ax,4            ; sixteenths to pixels
        sub     ax,bp
        mov     [sprites+10],ax
        mov     ax,[hero_y]
        shr     ax,4
        mov     [sprites+12],ax
        call    hero_picture
        mov     [sprites],ax
        mov     word [sprites+16],16    ; its height
        test    word [safe],4   ; blink while nothing can hurt him
        jz      .slimes
        mov     word [sprites+16],0
.slimes:
        mov     si,slimes
        mov     di,sprites+20
        mov     cx,[slime_count]
        jcxz    .done
.slime: mov     ax,[si]
        shr     ax,4
        sub     ax,bp
        mov     [di+10],ax
        mov     ax,[si+2]
        shr     ax,4
        mov     [di+12],ax
        mov     ax,[frames]     ; change the picture every 16 frames
        and     ax,16
        shl     ax,3            ; 0 or 128 bytes further
        add     ax,level_tiles+SLIMY*128
        mov     [di],ax
        add     si,6
        add     di,20
        loop    .slime
.done:  ret

.two:   call    .one
.one:   push    ax
        call    picture
        mov     [di],ax
        pop     ax
        mov     [di+10],ax
        mov     [di+12],dx
        add     di,20
        add     ax,16
        ret

; ax = address of the picture that fits what the hero is doing.
hero_picture:
        mov     ax,3*128        ; jumping
        cmp     byte [standing],0
        je      .side
        xor     ax,ax           ; standing still
        cmp     word [heading],0
        je      .side
        mov     al,[hero_x]     ; walking: another picture every 8 pixels
        and     ax,128
        add     ax,128
.side:  add     ax,level_tiles+HERO*128
        cmp     byte [facing],0
        je      .done
        add     ax,mirrored-level_tiles-HERO*128
.done:  ret

; The graphics chip cannot flip a picture, so make the hero's left side from his right side.
mirror_hero:
        mov     si,level_tiles+HERO*128
        mov     di,mirrored
        mov     dx,4*16         ; 4 pictures of 16 lines
.line:  add     di,8            ; write each line backwards
        mov     cx,8
.byte:  lodsb
        rol     al,4            ; swap the two pixels in a byte
        dec     di
        mov     [di],al
        loop    .byte
        add     di,8
        dec     dx
        jnz     .line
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
        mov     al,[gems]
        aam                     ; ah = tens, al = ones
        add     ax,3030h        ; '00'
        xchg    al,ah
        mov     [gems_digits],ax
        mov     al,[lives]
        add     al,'0'
        mov     [lives_digit],al
        mov     dx,0001h        ; row 0, column 1
        mov     si,score_text
        mov     cx,score_len
        jmp     text

; ---------------------------------------------------------------- input

; Sets [heading] to -1, 0 or 1, [jump] when the button or the space bar goes down, and the
; carry flag for Esc.
read_input:
        mov     byte [jump],0
        mov     ah,01h          ; PC BIOS: is a key waiting?
        int     16h
        jz      .joystick
        mov     ah,00h          ; yes: fetch it
        int     16h
        cmp     al,27           ; Esc
        je      .escape
        cmp     al,' '
        jne     .arrows
        mov     byte [jump],1   ; and keep walking
        jmp     .joystick
.arrows:
        mov     bx,-1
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
        mov     ah,al
        and     ah,00110000b    ; buttons 1 and 2
        jz      .up
        cmp     byte [button],0 ; only when it was up before
        jne     .up
        mov     byte [jump],1
.up:    mov     [button],ah
        mov     bx,-1
        test    al,00000100b    ; left
        jnz     .stick
        neg     bx
        test    al,00001000b    ; right
        jnz     .stick
        xor     bx,bx
        cmp     byte [stick],0  ; joystick let go: stop
        je      .done
.stick: mov     [heading],bx
        mov     [stick],bl
.done:  clc
        ret
.escape:
        stc
        ret

; ---------------------------------------------------------------- the hero

move_hero:
        cmp     word [safe],0
        je      .walk
        dec     word [safe]

; Sideways first. Look at the tiles beside his head and feet.
.walk:  mov     ax,[heading]
        or      ax,ax
        jz      .fall
        mov     cx,LEFT
        mov     byte [facing],1
        js      .step
        mov     cx,RIGHT
        mov     byte [facing],0
.step:  imul    ax,WALK
        add     ax,[hero_x]
        mov     [hero_x],ax
        add     ax,cx           ; ax = his front
        mov     di,ax
        mov     dx,[hero_y]
        add     dx,HEAD
        call    look
        cmp     al,WALL
        je      .wall
        mov     ax,di
        mov     dx,[hero_y]
        add     dx,FEET
        call    look
        cmp     al,WALL
        jne     .fall
.wall:  mov     ax,di           ; stand right next to the wall
        and     ax,0FF00h       ; its left edge
        sub     ax,RIGHT+1
        cmp     word [heading],0
        jg      .put
        add     ax,RIGHT+1+256-LEFT     ; or its right edge
.put:   mov     [hero_x],ax

; Then up or down.
.fall:  cmp     byte [jump],0
        je      .gravity
        cmp     byte [standing],0
        je      .gravity
        mov     word [falling],-JUMP
        mov     ax,JUMP_NOTE
        mov     cx,6
        call    play
.gravity:
        mov     byte [standing],0
        mov     ax,[falling]
        add     ax,GRAVITY
        cmp     ax,FASTEST
        jle     .speed
        mov     ax,FASTEST
.speed: mov     [falling],ax
        mov     cx,FEET+1       ; look below his feet,
        or      ax,ax
        jns     .move
        mov     cx,HEAD         ; or at his head when he goes up
.move:  add     [hero_y],ax
        mov     ax,[hero_x]
        add     ax,LEFT
        call    .check
        je      .stop
        mov     ax,[hero_x]
        add     ax,RIGHT
        call    .check
        jne     .done
.stop:  mov     ax,[hero_y]
        cmp     word [falling],0
        jl      .bump
        and     ax,0FF00h       ; stand on the tile
        mov     byte [standing],1
        jmp     .rest
.bump:  add     ax,HEAD         ; stay below the tile
        and     ax,0FF00h
        add     ax,256-HEAD
.rest:  mov     [hero_y],ax
        mov     word [falling],0
.done:  ret

.check: mov     dx,[hero_y]     ; is there a wall at ax and cx below his top?
        add     dx,cx
        call    look
        cmp     al,WALL
        ret

; What is behind the hero's middle?
touch:  mov     ax,[hero_x]
        add     ax,8*16
        mov     dx,[hero_y]
        add     dx,8*16
        call    look
        cmp     al,SPIKES
        je      hurt
        cmp     al,DOOR
        je      .door
        cmp     al,GEM
        jne     .none
        mov     byte [si],0     ; take it out of the map; the next draw rubs it out
        dec     byte [gems]
        mov     ax,GEM_NOTE
        mov     cx,8
        call    play
        call    show_score
        cmp     byte [gems],0
        jne     .none
        mov     di,map          ; that was the last one: open every door
        mov     cx,[level_end_at]
        sub     cx,[level_map_at]
.find:  cmp     byte [di],SHUT
        jne     .next
        mov     byte [di],OPEN
        call    draw_tile
.next:  inc     di
        loop    .find
        ret
.door:  mov     byte [won],1
.none:  ret

hurt:   cmp     word [safe],0
        jne     .none
        dec     word [lives]
        mov     ax,HURT_NOTE
        mov     cx,20
        call    play
        call    show_score
        cmp     word [lives],0
        je      .none
        mov     ax,[enter_x]    ; back to where he came in
        mov     [hero_x],ax
        mov     ax,[enter_y]
        mov     [hero_y],ax
        mov     word [falling],0
        mov     word [heading],0
        mov     word [safe],90
.none:  ret

; ---------------------------------------------------------------- the slimes

move_slimes:
        mov     di,slimes
        mov     cx,[slime_count]
        jcxz    .done
.slime: mov     ax,[di]
        add     ax,[di+4]
        mov     bp,ax           ; bp = where it wants to go
        cmp     word [di+4],0
        jl      .front
        add     ax,255          ; its right side
.front: push    ax
        mov     dx,[di+2]
        call    look
        pop     bx
        or      al,al           ; anything in the way?
        jnz     .turn
        mov     ax,bx
        mov     dl,ACROSS       ; the end of the room?
        mov     al,ah
        mov     ah,0
        div     dl
        cmp     al,[room]
        jne     .turn
        mov     ax,bx
        mov     dx,[di+2]
        add     dx,256          ; still ground below?
        call    look
        cmp     al,WALL
        jne     .turn
        mov     [di],bp
        jmp     .hit
.turn:  neg     word [di+4]
.hit:   mov     ax,[di]         ; closer than 10 pixels both ways?
        sub     ax,[hero_x]
        add     ax,160
        cmp     ax,320
        ja      .next
        mov     ax,[di+2]
        sub     ax,[hero_y]
        add     ax,160
        cmp     ax,320
        ja      .next
        push    cx
        push    di
        call    hurt
        pop     di
        pop     cx
.next:  add     di,6
        loop    .slime
.done:  ret

; ---------------------------------------------------------------- sound

; Frequencies are in hertz times 6.5536.
JUMP_NOTE equ   2163            ; 330 Hz
GEM_NOTE  equ   6920            ; 1056 Hz
HURT_NOTE equ   721             ; 110 Hz

; Play note ax for cx frames on voice 1.
play:   mov     [sound_left],cx
        mov     [sound_regs+2],ax
        mov     byte [sound_regs+10],200
set_sound:
        mov     si,sound_regs
        mov     bx,00CCh        ; send the pitch (bits 2, 3) and volume (6, 7) of voices 1 and 2
        xor     cx,cx           ; nothing for the stereo module
        mov     ax,2501h        ; Set Sound Registers, on-board chip
        int     0EEh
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

; Call once per frame: plays the tune on voice 2, over and over.
music_tick:
        dec     word [note_left]
        jz      .next
        cmp     word [note_left],2      ; a short gap between notes
        jne     .same
        mov     byte [sound_regs+11],0
        jmp     set_sound
.next:  mov     si,[note]
        cmp     si,tune_end
        jb      .note
        mov     si,tune
.note:  lodsw
        mov     [sound_regs+4],ax
        lodsw
        mov     [note_left],ax
        mov     [note],si
        mov     byte [sound_regs+11],70
        jmp     set_sound
.same:  ret

; ---------------------------------------------------------------- data

frames      dw  0
heading     dw  0               ; -1 left, 0 still, 1 right
falling     dw  0               ; speed downward
safe        dw  0               ; frames until something can hurt the hero
lives       dw  0
hold        dw  0
sound_left  dw  0
note        dw  tune
note_left   dw  1
hero_x      dw  0               ; in the whole level, not only in this room
hero_y      dw  0
enter_x     dw  0
enter_y     dw  0
slime_count dw  0
cell_count  dw  0
room        db  0
gems        db  0
won         db  0
jump        db  0
button      db  0
stick       db  0
standing    db  0
facing      db  0               ; 1 = left

score_text   db "GEMS LEFT "
gems_digits  db "00                  LIVES "
lives_digit  db "3"
score_len    equ $-score_text
title_text   db " GEM CAVE "
title_len    equ $-title_text
over_text    db "GAME OVER "
over_len     equ $-over_text
won_text     db "YOU ESCAPED!"
won_len      equ $-won_text
ask_text     db "PRESS SPACE OR BUTTON"
ask_len      equ $-ask_text

; The tune: a pitch, then how many frames it lasts.
E3      equ     1080
G3      equ     1285
A3      equ     1442
B3      equ     1618
C4      equ     1715
D4      equ     1925
E4      equ     2160
G4      equ     2569
tune    dw      A3,16, C4,16, E4,16, C4,16, G3,16, B3,16, D4,16, B3,16
        dw      A3,16, C4,16, E4,16, G4,16, E4,32, D4,32
        dw      A3,16, C4,16, E4,16, C4,16, G3,16, B3,16, D4,16, B3,16
        dw      C4,16, B3,16, G3,16, E3,16, A3,48, A3,16
tune_end:

sound_regs times 26 db 0

; Pictures for BLT Copy:  address, segment, bytes per row, x and y in the picture,
;                         x and y on the screen, width, height, mask
cells:
%rep ACROSS
        dw      0, 0, 8, 0, 0, 0, 0, 16, 16, 0FFFFh
%endrep
sprites:                        ; the hero, then the slimes
%rep 1+SLIMES
        dw      0, 0, 8, 0, 0, 0, 0, 16, 16, 0FFFFh
%endrep

%include "level.asm"

; Memory the program uses after its end. It is not part of the file.
        section .bss
        alignb  2
mirrored resb   4*128           ; the hero, facing left
slimes  resw    3*SLIMES        ; x, y and speed of each
map     resb    256*DOWN        ; the level, without the gems already taken
