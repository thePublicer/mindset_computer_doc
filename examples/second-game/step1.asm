; Gem Cave, step 1: the level. See docs/second-game.md
; Build:  tools/makelevel.py examples/second-game/level.json -o examples/second-game/level.asm
;         cd examples/second-game
;         yasm -f bin step1.asm -o step1.com      (nasm works too)

        cpu     186
        org     100h

ACROSS  equ     20              ; a room is 20 by 12 tiles
DOWN    equ     12
TOP     equ     8               ; room for a line of text above it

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
        mov     cx,ACROSS
.seg:   mov     [di+2],ax
        add     di,20
        loop    .seg

.show:  call    draw_room
        mov     ah,00h          ; PC BIOS: wait for a key
        int     16h
        cmp     al,27           ; Esc
        je      quit
        inc     byte [room]     ; any other key: the next room
        mov     al,[room]
        mov     bl,ACROSS
        mul     bl
        cmp     ax,[level_width]
        jb      .show
        mov     byte [room],0
        jmp     .show

quit:   mov     ax,0003h        ; back to the text screen
        int     10h
        mov     ax,4C00h        ; and to DOS
        int     21h

; ---------------------------------------------------------------- drawing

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

; ---------------------------------------------------------------- data

cell_count  dw  0
room        db  0

; Pictures for BLT Copy:  address, segment, bytes per row, x and y in the picture,
;                         x and y on the screen, width, height, mask
cells:
%rep ACROSS
        dw      0, 0, 8, 0, 0, 0, 0, 16, 16, 0FFFFh
%endrep

%include "level.asm"

map     equ     level_map       ; later a copy that can change
