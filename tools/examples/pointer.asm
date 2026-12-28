; A mouse pointer and a moving ball over a picture, without flicker. See docs/sprites-and-pointer.md
; Build:  yasm -f bin pointer.asm -o pointer.com      (nasm works too)
;
; The Mindset has no hardware sprites, so the program does it all: it keeps a copy of the picture
; under each thing, puts it back, and draws the thing in its new place.
;
; Space: draw at the wrong time, to see the flicker, and back.   Esc: end.

        cpu     186
        org     100h

THINGS  equ     2               ; the ball and the pointer. The last one is on top
SIZE    equ     16              ; both are 16x16 dots
STRIDE  equ     SIZE/2          ; bytes in a row, at 16 colors
BLOCK   equ     20              ; bytes in a parameter block of BLT Copy

start:  cld
        mov     ax,0002h        ; Set Screen Mode 2: 320x200, 16 colors
        int     0EFh
        mov     bx,palette
        mov     cx,16           ; 16 colors,
        xor     dx,dx           ; starting with color 0
        mov     ax,0A00h        ; Set Palette, border in color 0
        int     0EFh

        mov     ah,05h          ; Get Destination Buffer: where the screen is
        int     0EFh
        mov     [screen],bx
        mov     [screen+2],es
        mov     [screen_width],cx
        mov     [screen_height],dx
        call    background

        mov     ax,cs           ; the graphics chip needs full addresses
        mov     [put_back+2],ax
        mov     [put_back+BLOCK+2],ax
        mov     [draw+2],ax
        mov     [draw+BLOCK+2],ax
        mov     ax,[screen]
        mov     dx,[screen+2]
        mov     [keep],ax
        mov     [keep+2],dx
        mov     [keep+BLOCK],ax
        mov     [keep+BLOCK+2],dx

        push    cs
        pop     es
        mov     bx,on_frame
        mov     ah,0Fh          ; Set Display Interrupt Address: call es:bx each frame
        int     0EFh
        mov     ah,1Fh          ; Joystick / Mouse I/O: forget earlier movement
        int     0EEh

        call    places
        call    keep_picture
        call    draw_things

; ---------------------------------------------------------------- 60 times a second

frame:  mov     ax,[frames]     ; wait until the last line has been shown
.same:  cmp     ax,[frames]
        je      .same
        cmp     byte [wrong],0
        je      .now
        mov     ax,[frames]     ; the wrong way: draw a bit later each time,
        and     ax,7            ; while the screen is being shown
        imul    cx,ax,700
        jcxz    .now
.late:  loop    .late

; First all drawing, in this order.
.now:   mov     bx,put_back     ; 1. the picture comes back where the things were
        call    copy_solid
        call    places
        call    keep_picture    ; 2. keep the picture where they will be
        call    draw_things     ; 3. draw them there

; Then everything that takes time but does not show.
        call    move_ball
        call    read_mouse
        mov     ah,01h          ; PC BIOS: is a key waiting?
        int     16h
        jz      frame
        mov     ah,00h
        int     16h
        cmp     al,27           ; Esc
        je      quit
        cmp     al,' '
        jne     frame
        xor     byte [wrong],1
        jmp     frame

quit:   xor     bx,bx           ; stop the frame calls before leaving!
        mov     es,bx
        mov     ah,0Fh
        int     0EFh
        mov     ax,0003h        ; back to the text screen
        int     10h
        mov     ax,4C00h        ; and to DOS
        int     21h

; The BIOS far-calls this after line 199. It must keep every register and end in retf.
on_frame:
        inc     word [cs:frames]
        retf

; ---------------------------------------------------------------- drawing

; Write the places of the things into the three lists.
places: mov     si,ball_x
        xor     di,di
        mov     cx,THINGS
.next:  lodsw
        mov     [keep+6+di],ax          ; from here on the screen
        mov     [draw+10+di],ax         ; to here
        mov     [put_back+10+di],ax     ; and later back to here
        lodsw
        mov     [keep+8+di],ax
        mov     [draw+12+di],ax
        mov     [put_back+12+di],ax
        add     di,BLOCK
        loop    .next
        ret

; Copy the picture from the screen into "under". The graphics chip can draw into any memory.
keep_picture:
        push    cs
        pop     es
        mov     bx,under
        mov     cx,STRIDE
        mov     dx,SIZE*THINGS
        call    draw_into
        mov     bx,keep
        call    copy_solid
        les     bx,[screen]
        mov     cx,[screen_width]
        mov     dx,[screen_height]
draw_into:
        mov     ah,04h          ; Set Destination Buffer es:bx, cx bytes wide, dx lines high
        int     0EFh
        push    cs
        pop     es
        ret

draw_things:
        mov     bx,draw
        mov     dx,0100h        ; color 0 is see-through, plain copy
        jmp     short copy
copy_solid:
        xor     dx,dx           ; every dot
copy:   push    cs
        pop     es
        push    bx
        mov     bx,dx
        mov     ah,02h          ; Set Transfer Mode
        int     0EFh
        pop     bx
        mov     cx,THINGS       ; this many blocks in one call
        xor     dx,dx           ; no special directions
        xor     si,si           ; measured from the corner
        xor     di,di
        mov     ax,0800h        ; BLT Copy
        int     0EFh
        mov     ah,18h          ; wait until the graphics chip has finished
        int     0EFh
        ret

; A picture to move over: squares in four colors, written straight to the screen.
background:
        les     di,[screen]
        xor     dx,dx           ; dx = line
.line:  xor     cx,cx           ; cx = word across, four dots each
.word:  mov     ax,cx
        shr     ax,2
        mov     bx,dx
        shr     bx,4
        add     ax,bx
        and     ax,3
        inc     ax              ; color 1 to 4
        imul    ax,ax,1111h     ; in all four dots
        stosw
        inc     cx
        cmp     cx,320/4
        jb      .word
        inc     dx
        cmp     dx,200
        jb      .line
        push    cs
        pop     es
        ret

; ---------------------------------------------------------------- moving

move_ball:
        mov     ax,[ball_x]
        add     ax,[step_x]
        mov     [ball_x],ax
        jz      .turn_x
        cmp     ax,320-SIZE
        jne     .down
.turn_x:
        neg     word [step_x]
.down:  mov     ax,[ball_y]
        add     ax,[step_y]
        mov     [ball_y],ax
        jz      .turn_y
        cmp     ax,200-SIZE
        jne     .done
.turn_y:
        neg     word [step_y]
.done:  ret

read_mouse:
        mov     ah,1Fh          ; Joystick / Mouse I/O: bx, cx = socket A, dx, si = socket B
        int     0EEh
; A socket without a mouse gives the same number for across and down.
        cmp     bx,cx
        jne     .a
        cmp     dx,si
        je      .known
        mov     byte [socket],1
        jmp     short .known
.a:     mov     byte [socket],0
.known: cmp     byte [socket],0
        je      .add
        mov     bx,dx
        mov     cx,si
.add:   add     bx,[mouse_x]
        jns     .left
        xor     bx,bx
.left:  cmp     bx,320-1        ; at the right and lower edge the graphics chip cuts off the rest
        jle     .right
        mov     bx,320-1
.right: mov     [mouse_x],bx
        add     cx,[mouse_y]
        jns     .top
        xor     cx,cx
.top:   cmp     cx,200-1
        jle     .low
        mov     cx,200-1
.low:   mov     [mouse_y],cx
        ret

; ---------------------------------------------------------------- data

frames:         dw 0
wrong:          db 0
socket:         db 0
ball_x:         dw 40           ; the order matters: places reads all four
ball_y:         dw 60
mouse_x:        dw 160
mouse_y:        dw 100
step_x:         dw 1
step_y:         dw 1
screen:         dd 0
screen_width:   dw 0
screen_height:  dw 0

; Lists for BLT Copy: source, segment, bytes in a row, from x, y, to x, y, width, height, mask
keep:           dw 0, 0, 160, 0, 0, 0, 0, SIZE, SIZE, 0FFFFh
                dw 0, 0, 160, 0, 0, 0, SIZE, SIZE, SIZE, 0FFFFh
put_back:       dw under, 0, STRIDE, 0, 0, 0, 0, SIZE, SIZE, 0FFFFh
                dw under, 0, STRIDE, 0, SIZE, 0, 0, SIZE, SIZE, 0FFFFh
draw:           dw ball, 0, STRIDE, 0, 0, 0, 0, SIZE, SIZE, 0FFFFh
                dw arrow, 0, STRIDE, 0, 0, 0, 0, SIZE, SIZE, 0FFFFh

; Monitor color in the top four bits, TV color in the lower nine: blue, green, red
palette:        dw 0000h, 1080h, 2010h, 3090h, 7092h, 0E03Fh, 0C007h, 0
                dw 0, 0, 0, 0, 0, 0, 0, 0F1FFh

; One digit is one dot. 0 is see-through, 8 black, F white, 5 yellow.
                align 2
%macro row 4
                dw ((%1 & 0FFh) << 8) | (%1 >> 8), ((%2 & 0FFh) << 8) | (%2 >> 8)
                dw ((%3 & 0FFh) << 8) | (%3 >> 8), ((%4 & 0FFh) << 8) | (%4 >> 8)
%endmacro
arrow:  row 08800h, 00000h, 00000h, 00000h
        row 08F80h, 00000h, 00000h, 00000h
        row 08FF8h, 00000h, 00000h, 00000h
        row 08FFFh, 08000h, 00000h, 00000h
        row 08FFFh, 0F800h, 00000h, 00000h
        row 08FFFh, 0FF80h, 00000h, 00000h
        row 08FFFh, 0FFF8h, 00000h, 00000h
        row 08FFFh, 0FFFFh, 08000h, 00000h
        row 08FFFh, 0FF88h, 08800h, 00000h
        row 08FF8h, 0FF80h, 00000h, 00000h
        row 08F80h, 08FF8h, 00000h, 00000h
        row 08800h, 08FF8h, 00000h, 00000h
        row 00000h, 008FFh, 08000h, 00000h
        row 00000h, 008FFh, 08000h, 00000h
        row 00000h, 00088h, 00000h, 00000h
        row 00000h, 00000h, 00000h, 00000h
ball:   row 00000h, 08888h, 08880h, 00000h
        row 00088h, 05555h, 05558h, 08000h
        row 00855h, 05555h, 05555h, 05800h
        row 08555h, 0FF55h, 05555h, 05580h
        row 08555h, 0FF55h, 05555h, 05580h
        row 08555h, 05555h, 05555h, 05580h
        row 08555h, 05555h, 05555h, 05580h
        row 08555h, 05555h, 05555h, 05580h
        row 08555h, 05555h, 05555h, 05580h
        row 08555h, 05555h, 05555h, 05580h
        row 08555h, 05555h, 05555h, 05580h
        row 08555h, 05555h, 05555h, 05580h
        row 00855h, 05555h, 05555h, 05800h
        row 00088h, 05555h, 05558h, 08000h
        row 00000h, 08888h, 08880h, 00000h
        row 00000h, 00000h, 00000h, 00000h

                align 2
under:                          ; the picture under each thing; not part of the file
