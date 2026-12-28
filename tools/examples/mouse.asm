; MOUSE.COM: lets PC programs under MS-DOS use the Mindset's own mouse. It answers INT 33h like
; Microsoft's mouse driver, functions 0 to 0Ch and 0Fh. It stays in memory until the next restart.
; Build:  yasm -f bin mouse.asm -o mouse.com      (nasm works too)
;
; Usage:  MOUSE [A | B]      finds out by itself which socket the mouse is in, if you don't say
;
; It asks the BIOS (INT EEh, AH=1Fh) at each tick of the timer interrupt, INT 08h, 18 times a
; second, and whenever a program asks for the position. It leaves the keyboard's interrupts, 0Fh
; and 09h, alone.

        cpu     186
        org     100h

TICK        equ 08h
MOUSE       equ 33h
STACK_SIZE  equ 512

; One of these for each direction
POS         equ 0                       ; position, 640 x 200 for the whole screen
PART        equ 2                       ; movement too small to count yet
RATIO       equ 4                       ; mickeys for 8 steps
MIN         equ 6
MAX         equ 8
MICKEYS     equ 10                      ; movement since a program asked, 1/200 inch

; The caller's registers, from bp
R_BX        equ 8
R_DX        equ 10
R_CX        equ 12
R_AX        equ 14
R_ES        equ 16

start:  jmp     install

; ---------------------------------------------------------------- INT 33h

name:   db      "MINDSETM"              ; right before int33: how a second MOUSE finds the first
int33:  push    ds
        push    es
        pusha
        mov     bp,sp
        cld
        push    cs
        pop     ds
        inc     byte [busy]             ; the timer keeps out until this is done
        sti
        cmp     ax,0Fh
        ja      .done
        mov     si,ax
        add     si,si
        call    [functions+si]          ; bx, cx, dx, es are still the caller's
.done:  cli
        dec     byte [busy]
        popa
        pop     es
        pop     ds
        iret

functions:
        dw      reset, show, hide, status, set_position, presses, releases, x_range, y_range
        dw      picture, text_pointer, movement, set_handler, nothing, nothing, set_ratio

; 0: start afresh. Answers FFFFh = there is a mouse, with 2 buttons.
reset:  call    erase
        mov     byte [hidden],1
        mov     ax,cs
        mov     es,ax
        mov     si,first_state
        mov     di,state
        mov     cx,state_end-state
        rep     movsb
        mov     ah,1Fh                  ; forget what the mouse did before
        int     0EEh
        call    forget
        mov     word [bp+R_AX],0FFFFh
        mov     word [bp+R_BX],2
nothing:
        ret

; 1 and 2: show and hide the pointer. It takes as many "show" as there were "hide".
show:   cmp     byte [hidden],0
        je      nothing
        dec     byte [hidden]
        jmp     draw

hide:   inc     byte [hidden]
        jnz     .ok
        dec     byte [hidden]           ; 255 is enough
.ok:    jmp     erase

; 3: buttons and position
status: call    look
        mov     al,[buttons]
        xor     ah,ah
        mov     [bp+R_BX],ax
        call    position
        mov     [bp+R_CX],cx
        mov     [bp+R_DX],dx
        ret

; 4: put the pointer somewhere
set_position:
        push    dx
        mov     ax,cx
        mov     si,axis_x
        call    place
        pop     ax
        mov     si,axis_y
        call    place
        jmp     redraw

place:  mov     word [si+PART],0
; Keep ax within the limits and make it the position. Zero flag: it was there already.
limit:  cmp     ax,[si+MAX]
        jle     .low
        mov     ax,[si+MAX]
.low:   cmp     ax,[si+MIN]
        jge     .set
        mov     ax,[si+MIN]
.set:   cmp     ax,[si+POS]
        mov     [si+POS],ax
        ret

; 5 and 6: how often a button was pressed or let go, and where the last time
presses:
        mov     di,pressed
        jmp     short count
releases:
        mov     di,released
count:  push    di
        call    look
        pop     di
        mov     al,[buttons]
        xor     ah,ah
        mov     [bp+R_AX],ax
        test    byte [bp+R_BX],1        ; 0 left, 1 right
        jz      .left
        add     di,6
.left:  xor     ax,ax
        xchg    ax,[di]
        mov     [bp+R_BX],ax
        mov     ax,[di+2]
        mov     [bp+R_CX],ax
        mov     ax,[di+4]
        mov     [bp+R_DX],ax
        ret

; 7 and 8: how far the pointer may go
x_range:
        mov     si,axis_x
        jmp     short range
y_range:
        mov     si,axis_y
range:  cmp     cx,dx
        jle     .order
        xchg    cx,dx
.order: mov     [si+MIN],cx
        mov     [si+MAX],dx
        mov     ax,[si+POS]
        call    limit
        jmp     redraw

; 9: the pointer in graphics: bx, cx = its hot spot, es:dx = 16 words to AND, 16 to XOR
picture:
        push    es
        call    erase
        pop     es
        mov     bx,[bp+R_BX]
        mov     [hot_x],bx
        mov     cx,[bp+R_CX]
        mov     [hot_y],cx
        mov     si,[bp+R_DX]
        mov     di,shape
        push    ds
        push    es
        pop     ds                      ; ds = the caller's es
        push    cs
        pop     es
        mov     cx,32
        rep     movsw
        pop     ds
        jmp     draw

; 0Ah: the pointer in text: cx = AND, dx = XOR for the character and its colour. The blinking
; cursor (bx = 1) is not offered as a pointer; that gets the usual one.
text_pointer:
        call    erase
        mov     ax,0FFFFh
        mov     dx,7700h
        cmp     word [bp+R_BX],0
        jne     .set
        mov     ax,[bp+R_CX]
        mov     dx,[bp+R_DX]
.set:   mov     [text_and],ax
        mov     [text_xor],dx
        jmp     draw

; 0Bh: movement since the last time
movement:
        call    look
        xor     ax,ax
        xchg    ax,[axis_x+MICKEYS]
        mov     [bp+R_CX],ax
        xor     ax,ax
        xchg    ax,[axis_y+MICKEYS]
        mov     [bp+R_DX],ax
        ret

; 0Ch: call es:dx when something in cx happens
set_handler:
        cli                             ; never half of the address
        mov     [handler],dx
        mov     [handler+2],es
        mov     [events],cl
        sti
        ret

; 0Fh: mickeys for 8 steps, across and down
set_ratio:
        and     cx,3FFFh
        jz      .down
        mov     [axis_x+RATIO],cx
.down:  and     dx,3FFFh
        jz      .done
        mov     [axis_y+RATIO],dx
.done:  mov     word [axis_x+PART],0
        mov     word [axis_y+PART],0
        ret

; Ask the BIOS now, unless this comes from inside an event handler.
look:   cmp     byte [busy],1
        je      poll
        ret

; ---------------------------------------------------------------- the timer

int08:  pushf
        call    far [cs:old_tick]       ; the BIOS first: it also ends the interrupt
        cmp     byte [cs:busy],0        ; interrupts are still off here
        je      .free
        iret                            ; next time: the BIOS keeps counting the movement
.free:  inc     byte [cs:busy]
        mov     [cs:old_sp],sp
        mov     [cs:old_ss],ss
        push    cs
        pop     ss
        mov     sp,stack_end            ; a program's own may be too small for this
        sti
        cld
        pusha
        push    ds
        push    es
        push    cs
        pop     ds
        call    poll
        pop     es
        pop     ds
        popa
        cli
        mov     ss,[cs:old_ss]
        mov     sp,[cs:old_sp]
        dec     byte [cs:busy]
        iret

; Read the mouse, move the pointer, tell the program. Changes all registers.
poll:   mov     ah,1Fh
        int     0EEh                    ; socket A: al, bx, cx; B: ah, dx, si
        cmp     byte [socket],0
        je      .first
        xchg    al,ah
        xchg    bx,dx
        xchg    cx,si
.first: cmp     byte [fixed],0
        jne     .sure
; The BIOS does not say what is plugged in. A joystick or an empty socket gives the same number for
; X and Y each time anything is moved, and never 0. A mouse gives 0 when it lies still.
        cmp     bx,cx
        jne     .found
        cmp     dx,si
        jne     .other
        test    bx,bx
        jnz     .not0
        test    dx,dx
        jnz     .found                  ; 0 here, the same twice there
        jmp     short .check            ; nothing has moved
.not0:  test    dx,dx
        jnz     .check                  ; perhaps a mouse going diagonally: no news
.other: xor     byte [socket],1
        xchg    al,ah
        mov     bx,dx
        mov     cx,si
        add     bx,[waiting+4]
        add     cx,[waiting+6]
        jmp     short .known
.found: add     bx,[waiting]
        add     cx,[waiting+2]
.known: mov     byte [known],1
        call    forget
        jmp     short .sure
.check: cmp     byte [known],0
        jne     .sure
        add     [waiting],bx            ; for when it is clear where the mouse is
        add     [waiting+2],cx
        add     [waiting+4],dx
        add     [waiting+6],si
        ret
.sure:  not     al                      ; a switch that is on reads as 0
        shr     al,4
        and     al,3                    ; 1 left, 2 right
        mov     [new_buttons],al

        push    cx
        mov     ax,bx
        mov     si,axis_x
        call    move
        mov     bl,al
        pop     ax
        mov     si,axis_y
        call    move
        or      bl,al
        jz      .buttons
        call    redraw
        mov     al,1                    ; tell about movement first, with the old buttons:
        call    tell                    ; GEM would miss it otherwise

.buttons:
        call    position
        mov     bl,[new_buttons]
        mov     bh,[buttons]
        mov     [buttons],bl
        xor     bh,bl                   ; what has changed
        jz      .done
        xor     al,al                   ; collects the events
        mov     ah,2                    ; 2 left pressed, 4 let go, 8 and 10h for the right
        mov     si,pressed
.button:
        shr     bl,1
        sbb     di,di                   ; -1 pressed, 0 let go
        shr     bh,1
        jnc     .next
        test    di,di
        mov     di,si
        jnz     .down
        add     di,released-pressed
        add     al,ah
.down:  add     al,ah
        inc     word [di]
        mov     [di+2],cx
        mov     [di+4],dx
.next:  add     si,6
        shl     ah,2
        cmp     ah,20h
        jne     .button
        jmp     short tell
.done:  ret

forget: xor     dx,dx
        mov     [waiting],dx
        mov     [waiting+2],dx
        mov     [waiting+4],dx
        mov     [waiting+6],dx
        ret

; Move in one direction by ax counts of the mouse. One count is 2 mickeys, which with the usual
; ratios moves the pointer 2 of 640 across or 1 of 200 down. al = 1 if the position has changed.
move:   cmp     ax,500                  ; no overflow after a long time without a look
        jle     .high
        mov     ax,500
.high:  cmp     ax,-500
        jge     .low
        mov     ax,-500
.low:   add     ax,ax
        add     [si+MICKEYS],ax
        shl     ax,3
        add     ax,[si+PART]
        cwd
        idiv    word [si+RATIO]
        mov     [si+PART],dx
        add     ax,[si+POS]
        call    limit
        mov     al,0
        je      .same
        inc     ax
.same:  ret

; Call the program's event handler if it wants to know about one of the events in al.
tell:   and     al,[events]
        jz      .no
        mov     bx,[handler]
        or      bx,[handler+2]
        jz      .no
        push    ds
        push    es
        pusha
        xor     ah,ah
        push    ax
        call    position
        pop     ax
        mov     bl,[buttons]
        xor     bh,bh
        mov     si,[axis_x+MICKEYS]
        mov     di,[axis_y+MICKEYS]
        call    far [handler]
        cld
        popa
        pop     es
        pop     ds
.no:    ret

; The position as programs get it, in cx and dx: in text always the corner of a character, with 320
; pixels always even, like Microsoft's driver. Changes ax and es.
position:
        call    video_mode
        mov     cx,[axis_x+POS]
        mov     dx,[axis_y+POS]
        cmp     al,6
        je      .done
        cmp     al,7
        ja      .done
        and     cl,0FEh
        cmp     al,4
        je      .done
        cmp     al,5
        je      .done
        and     cl,0F8h
        and     dl,0F8h
        cmp     al,2
        jae     .done
        and     cl,0F0h                 ; 40 characters
.done:  ret

video_mode:                             ; al = the BIOS's number for it, es = its variables
        mov     ax,40h
        mov     es,ax
        mov     al,[es:49h]
        ret

; ---------------------------------------------------------------- the pointer on the screen

redraw: call    erase
; Draw the pointer unless it is hidden. In the modes of the Mindset itself there is none.
draw:   cmp     byte [hidden],0
        jne     .no
        cmp     byte [drawn],0
        jne     .no
        call    video_mode
        mov     [drawn_mode],al
        cmp     al,6
        ja      .no
        mov     byte [drawn],1
        cmp     al,4
        jb      .text
        jmp     draw_picture

; In text: change one character.
.text:  mov     cl,3
        cmp     al,2
        jae     .wide
        inc     cx                      ; 40 characters are twice as wide
.wide:  mov     ax,[axis_y+POS]
        shr     ax,3
        mul     byte [es:4Ah]           ; characters in a line. BIOS 1.07 has other things in 4Bh
        mov     bx,[axis_x+POS]
        shr     bx,cl
        add     bx,ax
        add     bx,bx
        add     bx,[es:4Eh]             ; start of the page
        mov     ax,0B800h
        mov     es,ax
        mov     [text_at],bx
        mov     ax,[es:bx]
        mov     [text_was],ax
        and     ax,[text_and]
        xor     ax,[text_xor]
        mov     [text_is],ax
        mov     [es:bx],ax
.no:    ret

erase:  cmp     byte [drawn],0
        je      .no
        mov     byte [drawn],0
        call    video_mode
        cmp     al,[drawn_mode]
        jne     .no                     ; the screen it was on is gone
        push    es
        mov     bx,0B800h
        mov     es,bx
        cmp     al,4
        jae     .picture
        mov     bx,[text_at]
        mov     ax,[text_is]
        cmp     [es:bx],ax              ; the program has written something else there?
        jne     .end
        mov     ax,[text_was]
        mov     [es:bx],ax
.end:   pop     es
.no:    ret
.picture:
        mov     si,saved
        mov     bx,[line]
        mov     cx,16
.row:   push    cx
        call    row_address
        jc      .next
        mov     dx,[column]
        mov     cx,3
.byte:  lodsb
        cmp     dx,80                   ; also when negative
        jae     .skip
        push    bx
        mov     bx,dx
        mov     [es:bx+di],al
        pop     bx
.skip:  inc     dx
        loop    .byte
        jmp     short .step
.next:  add     si,3
.step:  inc     bx
        pop     cx
        loop    .row
        jmp     .end

; di = start of screen line bx; carry: not on the screen. Changes ax.
row_address:
        cmp     bx,200
        cmc
        jc      .no
        mov     ax,bx
        shr     ax,1
        imul    di,ax,80
        test    bl,1
        jz      .no                     ; test cleared the carry
        add     di,2000h                ; cannot carry
.no:    ret

; In graphics: 16 lines of 16 bits, which reach into 3 bytes. As with Microsoft's driver the bits are
; the same for 640 and 320 pixels across. With 320, two of them are one pixel.
draw_picture:
        push    bp
        mov     ax,0B800h
        mov     es,ax
        mov     ax,[axis_y+POS]
        sub     ax,[hot_y]
        mov     [line],ax
        mov     ax,[axis_x+POS]
        cmp     byte [drawn_mode],6
        je      .fine
        and     al,0FEh                 ; whole pixels only
.fine:  sub     ax,[hot_x]
        mov     cl,al
        and     cl,7
        mov     [shift],cl
        sar     ax,3
        mov     [column],ax
        mov     bx,[line]
        mov     si,shape
        mov     bp,saved
        mov     cx,16
.row:   push    cx
        push    bx
        call    row_address
        jc      .next
        mov     ax,[si]
        not     ax                      ; so that zeros come in from the sides
        push    di
        mov     di,and_bytes
        call    spread
        mov     ax,[si+32]
        mov     di,xor_bytes
        call    spread
        pop     di
        push    si
        mov     cx,3
        xor     si,si
        mov     bx,[column]
.byte:  cmp     bx,80
        jae     .skip
        mov     al,[es:bx+di]
        mov     [ds:bp+si],al
        mov     ah,[and_bytes+si]
        not     ah
        and     al,ah
        xor     al,[xor_bytes+si]
        mov     [es:bx+di],al
.skip:  inc     bx
        inc     si
        loop    .byte
        pop     si
.next:  add     bp,3
        add     si,2
        pop     bx
        inc     bx
        pop     cx
        loop    .row
        pop     bp
        ret

; Make 3 bytes at di from the 16 bits in ax, moved to the right.
spread: mov     dh,al
        xor     dl,dl
        mov     al,ah
        xor     ah,ah                   ; the 3 bytes are al, dh, dl
        mov     cl,[shift]
        xor     ch,ch
        jcxz    .store
.right: shr     ax,1
        rcr     dx,1
        loop    .right
.store: mov     [di],al
        mov     [di+1],dh
        mov     [di+2],dl
        ret

; ---------------------------------------------------------------- what it remembers

busy:       db 0                        ; how many are at work in here
hidden:     db 1                        ; 0: the pointer shows
drawn:      db 0
socket:     db 1                        ; 0 = A, 1 = B
known:      db 0                        ; the mouse was found there
fixed:      db 0                        ; the user has named the socket
waiting:    dw 0,0, 0,0                 ; movement seen before that, in "socket" and the other
new_buttons: db 0

; What "reset" puts back. The same again follows as "state", which is in use.
%macro  settings 0-1
%1axis_x:       dw 320, 0, 8, 0, 639, 0
%1axis_y:       dw 100, 0, 16, 0, 199, 0
%1pressed:      dw 0,0,0, 0,0,0         ; left and right: how often, x, y
%1released:     dw 0,0,0, 0,0,0
%1buttons:      db 0
%1events:       db 0
%1handler:      dw 0,0
%1text_and:     dw 0FFFFh
%1text_xor:     dw 7700h
%1hot_x:        dw 0
%1hot_y:        dw 0
%1shape:                                ; an arrow
        dw 3FFFh,1FFFh,0FFFh,07FFh,03FFh,01FFh,00FFh,007Fh
        dw 003Fh,001Fh,01FFh,10FFh,30FFh,0F87Fh,0F87Fh,0FC3Fh
        dw 0000h,4000h,6000h,7000h,7800h,7C00h,7E00h,7F00h
        dw 7F80h,7C00h,6C00h,4600h,0600h,0300h,0300h,0180h
%endmacro

first_state:
        settings first_
state:
        settings
state_end:

old_tick:   dw 0,0
old_sp:     dw 0
old_ss:     dw 0
drawn_mode: db 0
shift:      db 0
line:       dw 0                        ; where the picture was drawn
column:     dw 0
text_at:    dw 0
text_was:   dw 0
text_is:    dw 0
and_bytes:  times 3 db 0
xor_bytes:  times 3 db 0
saved:      times 16*3 db 0
            times STACK_SIZE db 0
stack_end:

; ---------------------------------------------------------------- only for starting it

install:
        cld
        mov     si,81h                  ; the command line
.next:  lodsb
        cmp     al,13
        je      .read
        cmp     al,' '
        je      .next
        cmp     al,'/'
        je      .next
        and     al,0DFh                 ; capital letter
        sub     al,'A'
        cmp     al,1
        mov     dx,usage_text
        ja      .fail
        mov     [socket],al
        mov     byte [fixed],1
        mov     byte [known],1
        jmp     .next

.read:  mov     ax,3500h+MOUSE
        int     21h                     ; es:bx = who answers INT 33h now
        lea     di,[bx-8]
        mov     si,name
        mov     cx,8
        repe    cmpsb
        mov     dx,again_text
        je      .fail

        mov     ah,1Fh                  ; forget older movement
        int     0EEh
        mov     ax,3500h+TICK
        int     21h
        mov     [old_tick],bx
        mov     [old_tick+2],es
        mov     dx,int33
        mov     ax,2500h+MOUSE
        int     21h
        mov     dx,int08
        mov     ax,2500h+TICK
        int     21h
        mov     es,[2Ch]                ; it needs no copy of the environment
        mov     ah,49h
        int     21h
        mov     dx,ready_text
        mov     ah,9
        int     21h
        mov     dx,(stack_end-start+100h+15)>>4
        mov     ax,3100h                ; end, but stay in memory
        int     21h

.fail:  mov     ah,9
        int     21h
        mov     ax,4C01h
        int     21h

ready_text: db "Mindset mouse ready for PC programs (INT 33h).",13,10,"$"
again_text: db "The mouse driver is already in memory.",13,10,"$"
usage_text: db "Usage: MOUSE [A | B]     the mouse's socket, if it is not found by itself",13,10,"$"
