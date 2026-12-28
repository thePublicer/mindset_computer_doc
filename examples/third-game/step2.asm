; Reef Run, step 2. See docs/third-game.md
; Build:  cd examples/third-game
;         yasm -f bin step2.asm -o step2.com      (nasm works too)

        cpu     186
        org     100h

SPEED   equ     2               ; pixels the reef moves in each frame
WIDE    equ     21              ; tiles across the belt: one more than the screen
BELT    equ     WIDE*8          ; bytes in one of its lines
FLOOR   equ     168             ; the screen line where the belt starts
SAND    equ     5555h           ; color 5, four times in a word
TOP     equ     8               ; room for a line of text above the water
SWIM    equ     2               ; the fish's speed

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
        mov     [di+2],ax
        mov     bx,on_frame
        mov     ah,0Fh          ; Set Display Interrupt Address
        int     0EFh

; ---------------------------------------------------------------- one game

        call    sand
        call    new_belt
frame:  call    wait_frame
        call    draw            ; first the water, while it is not being shown
        call    draw_belt
        call    read_input
        jc      quit
        call    move_fish
        call    scroll_reef
        jnc     .more
        call    new_belt        ; the end of the level: start again
.more:
        call    plan
        jmp     frame

quit:   xor     bx,bx           ; stop the frame calls before leaving!
        mov     es,bx
        mov     ah,0Fh
        int     0EFh
        push    cs
        pop     es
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
        mov     cx,1
        call    boxes
.draw:  mov     bx,0100h        ; Set Transfer Mode: color 0 is transparent
        mov     ah,02h
        int     0EFh
        mov     bx,sprites
        mov     cx,1
        jmp     blit

; Prepare the next picture: where to rub, and what to draw where.
plan:
        mov     ax,[sprites+10]
        mov     [rubs+2],ax
        mov     ax,[sprites+12]
        mov     [rubs+4],ax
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
        ret

; ---------------------------------------------------------------- the fish

move_fish:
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

; ---------------------------------------------------------------- data

        align   2
frames      dw  0
scroll      dw  0               ; how far the level has moved, in pixels
belt_x      dw  0               ; where the screen's left edge is on the belt
fish_x      dw  40
fish_y      dw  80
heading_x   dw  0
heading_y   dw  0
fire        db  0
button      db  0
stick       db  0

; Pictures for BLT Copy:  address, segment, bytes per row, x and y in the picture,
;                         x and y on the screen, width, height, mask
        align   2
sand_box dw     SAND, 0, FLOOR+16, 320, 16      ; for BLT Copy Word: color, x, y, width, height
belt_blocks:
        dw      belt, 0, BELT, 0, 0, 0, FLOOR, 320, 16, 0FFFFh
        dw      belt, 0, BELT, 0, 0, 0, FLOOR, 0, 16, 0FFFFh
rubs:   dw      0, 40, 80, 24, 16
sprites:
        dw      fish_pixels, 0, fish_stride, 0, 0, 40, 80, 24, 16, 0FFFFh

%include "reef.asm"
%include "fish.asm"

        section .bss
        alignb  2
belt:   resb    BELT*16
