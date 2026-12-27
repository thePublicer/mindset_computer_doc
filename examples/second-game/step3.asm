; Gem Cave, step 3: jumping, walls and rooms. See docs/second-game.md
; Build:  tools/makelevel.py examples/second-game/level.json -o examples/second-game/level.asm
;         cd examples/second-game
;         yasm -f bin step3.asm -o step3.com      (nasm works too)

        cpu     186
        org     100h

; Positions count sixteenths of a pixel, so a tile is 256 of them.
WALK    equ     24              ; one and a half pixels per frame
GRAVITY equ     4               ; added to the falling speed every frame
JUMP    equ     76              ; speed upward at the start of a jump
FASTEST equ     96              ; falling never gets faster than this

; The hero's body is a little smaller than the picture.
LEFT    equ     3*16
RIGHT   equ     13*16-1
HEAD    equ     1*16
FEET    equ     16*16-1

; Tile types, as set in the level editor
WALL    equ     1
SLIME   equ     5
START   equ     6

; Tile numbers the program uses by name
HERO    equ     10

ACROSS  equ     20              ; a room is 20 by 12 tiles
DOWN    equ     12
TOP     equ     8               ; room for a line of text above it
SLIMES  equ     0               ; none yet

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

        call    new_map
        call    enter_room

frame:  call    wait_frame
        call    draw            ; first, while the screen is not being shown
        call    read_input
        jc      quit
        call    move_hero
        call    which_room
        cmp     al,[room]
        jne     .room
        call    plan
        jmp     frame
.room:  call    enter_room
        jmp     frame

quit:   xor     bx,bx           ; stop the frame calls before leaving!
        mov     es,bx
        mov     ah,0Fh
        int     0EFh
        mov     ax,0003h        ; back to the text screen
        int     10h
        mov     ax,4C00h        ; and to DOS
        int     21h

; ---------------------------------------------------------------- the level

; Copy the level without the hero and the slimes, and find where he starts.
new_map:
        mov     si,level_map
        mov     di,map
        xor     dx,dx           ; dl = column, dh = row
.next:  lodsb
        mov     bl,al
        mov     bh,0
        mov     ah,[level_types+bx]
        cmp     ah,START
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
        call    draw_room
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
        ret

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

; ---------------------------------------------------------------- data

frames      dw  0
heading     dw  0               ; -1 left, 0 still, 1 right
falling     dw  0               ; speed downward
hero_x      dw  0               ; in the whole level, not only in this room
hero_y      dw  0
slime_count dw  0               ; none yet
cell_count  dw  0
room        db  0
jump        db  0
button      db  0
stick       db  0
standing    db  0
facing      db  0               ; 1 = left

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
map     resb    256*DOWN        ; the level, without the hero and slimes
