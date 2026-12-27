; Star Catcher, step 1: a picture. See docs/first-game.md
; Build:  yasm -f bin step1.asm -o step1.com

        cpu     186
        org     100h

FLOOR_Y  equ    184

start:  cld
        mov     ax,0002h        ; Set Screen Mode 2: 320x200, 16 colors
        int     0EFh
        mov     bx,palette
        mov     cx,16           ; 16 colors,
        xor     dx,dx           ; starting with color 0
        mov     ax,0A00h        ; Set Palette, border in color 0
        int     0EFh

        mov     bx,2222h        ; fill the screen with color 2 (four pixels per word)
        mov     ah,1Eh          ; Fill Dest Buffer
        int     0EFh
        mov     bx,scenery
        mov     cx,2
        call    fill
        mov     dx,0A0Eh        ; row 10, column 14
        mov     si,title_text
        mov     cx,title_len
        call    text

        mov     ah,00h          ; PC BIOS: wait for a key
        int     16h
        mov     ax,0003h        ; back to the text screen
        int     10h
        mov     ax,4C00h        ; and to DOS
        int     21h

; Draw cx plain rectangles from the list at bx.
fill:   xor     si,si
        xor     di,di
        mov     ax,0900h        ; BLT Copy Word
        int     0EFh
gcp_wait:
        mov     ah,18h          ; wait until the graphics chip has finished
        int     0EFh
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

title_text   db "STAR CATCHER"
title_len    equ $-title_text

; Each color works twice: bits 15-12 for an RGB monitor, bits 8-0 (blue, green, red) for a TV.
palette dw      0000h, 10C0h, 1080h, 30D8h, 4003h, 50C3h, 601Bh, 70DBh
        dw      8049h, 91C0h, 0A038h, 0B1F8h, 0C007h, 0D1C7h, 0E03Fh, 0F1FFh

; Rectangles for BLT Copy Word:  color, x, y, width, height
scenery dw      0000h,   0,   0, 320,   8       ; behind the score
        dw      6666h,   0, FLOOR_Y, 320, 16    ; the floor
