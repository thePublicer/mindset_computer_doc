; Star Catcher, step 2: a basket that moves. See docs/first-game.md
; Build:  yasm -f bin step2.asm -o step2.com

        cpu     186
        org     100h

BASKET_Y equ    168
FLOOR_Y  equ    184
SPRITES  equ    1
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
        mov     cx,SPRITES
.seg:   mov     [di+2],ax
        add     di,20
        loop    .seg

        mov     bx,2222h        ; fill the screen with color 2 (four pixels per word)
        mov     ah,1Eh          ; Fill Dest Buffer
        int     0EFh
        mov     bx,scenery
        mov     cx,2
        call    fill
        call    remember

frame:  call    wait_frame
        call    draw            ; first, while the screen is not being shown
        call    remember
        call    read_input
        jc      quit
        call    move_basket
        jmp     frame

quit:   xor     bx,bx           ; stop the frame calls before leaving!
        mov     es,bx
        mov     ah,0Fh
        int     0EFh
        mov     ax,0003h        ; back to the text screen
        int     10h
        mov     ax,4C00h        ; and to DOS
        int     21h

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
        mov     cx,SPRITES
        call    fill
        mov     bx,0100h        ; Set Transfer Mode: color 0 is transparent, plain copy
        mov     ah,02h
        int     0EFh
        mov     bx,sprites
        mov     cx,SPRITES      ; this many blocks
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
        mov     cx,SPRITES
.next:  mov     ax,[si+10]
        mov     [di+2],ax
        mov     ax,[si+12]
        mov     [di+4],ax
        add     si,20
        add     di,10
        loop    .next
        ret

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

frames      dw  0
heading     dw  0
button      db  0
stick       db  0

; Each color works twice: bits 15-12 for an RGB monitor, bits 8-0 (blue, green, red) for a TV.
palette dw      0000h, 10C0h, 1080h, 30D8h, 4003h, 50C3h, 601Bh, 70DBh
        dw      8049h, 91C0h, 0A038h, 0B1F8h, 0C007h, 0D1C7h, 0E03Fh, 0F1FFh

; Rectangles for BLT Copy Word:  color, x, y, width, height
scenery dw      0000h,   0,   0, 320,   8       ; behind the score
        dw      6666h,   0, FLOOR_Y, 320, 16    ; the floor
old     dw      2222h,   0,   0,  32,  16       ; where the basket was

; Pictures for BLT Copy:  address, segment, bytes per row, x and y in the picture,
;                         x and y on the screen, width, height, mask
sprites:
basket  dw      basket_pic, 0, 16, 0, 0, 144, BASKET_Y, 32, 16, 0FFFFh

; One hexadecimal digit per pixel. Color 0 is see-through.
        align   2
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
