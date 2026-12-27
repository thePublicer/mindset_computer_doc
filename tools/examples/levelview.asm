; Shows a level from leveleditor.html and scrolls it with the arrow keys. Esc quits.
; Save the level as level.asm next to this file, then:
;     yasm -f bin levelview.asm -o view.com       (nasm works too)
; The .COM files that the editor and makelevel.py save are this same program.

        cpu     186
        org     100h

start:  cld
        mov     ax,0002h        ; Set Screen Mode 2: 320x200, 16 colors
        int     0EFh
        mov     bx,level_palette
        mov     cx,16           ; 16 colors,
        xor     dx,dx           ; starting with color 0
        mov     ax,0A00h        ; Set Palette, border in color 0
        int     0EFh
        xor     bx,bx           ; Set Transfer Mode: copy every pixel
        mov     ah,02h
        int     0EFh

        mov     ax,320          ; how many whole tiles fit on the screen?
        xor     dx,dx
        div     word [level_tile]
        mov     [columns],ax
        mov     ax,200
        xor     dx,dx
        div     word [level_tile]
        mov     [rows],ax
        mov     ax,[level_tile] ; two pixels per byte
        mul     ax
        shr     ax,1
        mov     [tile_bytes],ax

; The memory after the level holds an empty tile, then one block for each column.
        mov     di,[level_end_at]
        inc     di              ; pictures must start at an even address
        and     di,-2
        mov     [blank],di
        xor     ax,ax
        mov     cx,64
        rep     stosw
        mov     [blocks],di
        xor     bx,bx
.block: mov     [di+2],cs       ; the picture's segment
        mov     ax,[level_tile]
        mov     [di+14],ax      ; width
        shr     ax,1
        mov     [di+4],ax       ; bytes per line
        xor     ax,ax
        mov     [di+6],ax       ; start at the picture's corner
        mov     [di+8],ax
        mov     [di+10],bx      ; x on the screen
        mov     [di+12],ax      ; y comes from the BLT Copy call
        mov     word [di+18],-1 ; use all the color bits
        add     di,20
        add     bx,[level_tile]
        cmp     bx,320
        jb      .block

draw:   mov     word [row],0
.row:   mov     ax,[row]
        mul     word [level_tile]
        mov     [y],ax
        mov     bx,200          ; the last row may be cut off by the screen's edge
        sub     bx,ax
        jbe     key
        cmp     bx,[level_tile]
        jbe     .height
        mov     bx,[level_tile]
.height:
        xor     bp,bp           ; bp = tiles left in this row of the level
        mov     ax,[top]
        add     ax,[row]
        cmp     ax,[level_height]
        jae     .below
        mov     bp,[level_width]
        sub     bp,[left]
        mul     word [level_width]
        add     ax,[left]
        add     ax,[level_map_at]
        mov     si,ax
.below: mov     di,[blocks]
        mov     cx,[columns]
.cell:  mov     ax,[blank]
        dec     bp
        js      .set
        lodsb                   ; tile number -> address of its picture
        mov     ah,0
        mul     word [tile_bytes]
        add     ax,[level_tiles_at]
.set:   mov     [di],ax
        mov     [di+16],bx      ; height
        add     di,20
        loop    .cell

        mov     bx,[blocks]
        mov     cx,[columns]
        xor     dx,dx           ; no special directions
        xor     si,si
        mov     di,[y]
        mov     ax,0800h        ; BLT Copy
        int     0EFh
        mov     ah,18h          ; wait before changing the blocks again
        int     0EFh
        inc     word [row]
        jmp     .row

key:    mov     ah,00h          ; PC BIOS: wait for a key
        int     16h
        cmp     al,27           ; Esc
        je      quit
        cmp     ah,48h          ; up
        je      .up
        cmp     ah,50h          ; down
        je      .down
        cmp     ah,4Bh          ; left
        je      .left
        cmp     ah,4Dh          ; right
        jne     key
        mov     ax,[left]
        add     ax,[columns]
        cmp     ax,[level_width]
        jae     key
        inc     word [left]
        jmp     draw
.left:  cmp     word [left],0
        je      key
        dec     word [left]
        jmp     draw
.up:    cmp     word [top],0
        je      key
        dec     word [top]
        jmp     draw
.down:  mov     ax,[top]
        add     ax,[rows]
        cmp     ax,[level_height]
        jae     key
        inc     word [top]
        jmp     draw

quit:   mov     ax,0003h        ; back to the text screen
        int     10h
        mov     ax,4C00h        ; and to DOS
        int     21h

left:   dw      0               ; the level's tile in the screen's top left corner
top:    dw      0
columns: dw     0
rows:   dw      0
tile_bytes: dw  0
blank:  dw      0
blocks: dw      0
row:    dw      0
y:      dw      0

%include "level.asm"
