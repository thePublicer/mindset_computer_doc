; Prints a line of text and then the screen, 320x200 in 16 colors, as a picture. See docs/printing-guide.md
; Build:  yasm -f bin printpic.asm -o printpic.com      (nasm works too)
;
; For a printer that understands Epson's codes. Each dot of the screen becomes 2x2 dots on paper, with 0 to 4 of them
; black. So the 16 colors turn into five shades. The picture is 8 inches wide and 5.6 inches high.
;
; Esc stops it.

        cpu     186
        org     100h

WIDE    equ     320
HIGH    equ     200
ESC     equ     27

start:  cld
        push    ds
        mov     ax,40h
        mov     ds,ax
        cmp     word [8],0              ; the BIOS keeps the port of the first printer here
        pop     ds
        jne     .fitted
        mov     dx,no_module
        jmp     fail
.fitted:

        mov     ax,0002h                ; Set Screen Mode 2: 320x200, 16 colors
        int     0EFh
        mov     bx,palette
        mov     cx,16
        xor     dx,dx
        mov     ax,0A00h                ; Set Palette
        int     0EFh
        mov     ah,05h                  ; Get Destination Buffer: ES:BX is the screen
        int     0EFh
        mov     [screen],bx
        call    draw

        mov     si,title
        mov     cx,title_end-title
        call    send
        jc      quit

; Eight wires print four lines of the screen at once
        mov     di,[screen]
        mov     bp,HIGH/4
        jmp     short band
quit:   jmp     stop                    ; on an 80186 a jump with a condition reaches only 128 bytes
band:   mov     si,columns              ; now 640 columns follow
        mov     cx,columns_end-columns
        call    send
        jc      quit
        xor     bx,bx                   ; x
column: push    bx
        shr     bx,1                    ; two dots in a byte. The carry tells which
        mov     al,[es:di+bx]
        mov     ah,[es:di+bx+160]
        mov     dl,[es:di+bx+320]
        mov     dh,[es:di+bx+480]
        jc      .right                  ; the right dot is the lower half
        shr     al,4
        shr     ah,4
        shr     dl,4
        shr     dh,4
.right: and     ax,0F0Fh
        and     dx,0F0Fh
        mov     bx,left_dots
        call    wires
        call    putc
        jc      .end
        mov     bx,right_dots
        call    wires2
        call    putc
.end:   pop     bx
        jc      quit
        inc     bx
        cmp     bx,WIDE
        jb      column
        mov     si,newline
        mov     cx,2
        call    send
        jc      stop
        mov     ah,1                    ; a key?
        int     16h
        jz      .on
        xor     ah,ah
        int     16h
        cmp     al,ESC
        je      stop
.on:    add     di,4*160
        dec     bp
        jnz     band

        mov     si,finish               ; normal lines again, and push the page out
        mov     cx,finish_end-finish
        call    send
        jc      stop
        call    text
        mov     ax,4C00h
        int     21h

stop:   call    text
        mov     dx,problem
fail:   mov     ah,9
        int     21h
        mov     ax,4C01h
        int     21h

text:   mov     ax,3                    ; back to text, 80 letters in a line
        int     10h
        ret

; Four colors in AL, AH, DL, DH -> the eight wires in AL, the upper one is bit 7. BX = one of the tables below.
; wires2 uses the same colors again
wires:  mov     [colors],ax
        mov     [colors+2],dx
wires2: push    cx
        push    si
        mov     si,colors
        mov     cx,4
        xor     ah,ah
.next:  lodsb
        xlatb
        shl     ah,2
        or      ah,al
        loop    .next
        mov     al,ah
        pop     si
        pop     cx
        ret

; Sends CX bytes from DS:SI
send:   lodsb
        call    putc
        jc      .end
        loop    send
.end:   ret

; Sends AL. Carry: the printer has a problem
putc:   push    dx
        xor     dx,dx                   ; the first printer
        xor     ah,ah
        int     17h
        pop     dx
        test    ah,29h                  ; no answer, a fault, or no paper
        jz      .good
        stc
.good:  ret                             ; TEST has cleared the carry

; Something to print: rings in all the colors
draw:   mov     di,[screen]
        mov     bp,-HIGH/2
.line:  mov     bx,-WIDE/2
.byte:  call    ring
        mov     cl,al
        inc     bx
        call    ring
        shl     cl,4
        or      al,cl
        stosb
        inc     bx
        cmp     bx,WIDE/2
        jl      .byte
        inc     bp
        cmp     bp,HIGH/2
        jl      .line
        ret
ring:   mov     ax,bx                   ; (x*x + y*y) / 1024
        imul    ax
        mov     si,ax
        mov     ax,bp
        imul    ax
        add     ax,si
        shr     ax,10
        and     al,15
        ret

; From black over grey to white. Bits 15 to 12 are for a monitor, 8 to 0 for a TV
palette dw      0000h, 0000h, 8049h, 8049h, 8092h, 8092h, 80DBh, 80DBh
        dw      7124h, 7124h, 716Dh, 716Dh, 0F1B6h, 0F1B6h, 0F1FFh, 0F1FFh

; The dots on paper for each color: the upper one is bit 1. Color 0 gets four black dots, color 15 none
;               0  1  2  3  4  5  6  7  8  9 10 11 12 13 14 15
left_dots  db   3, 3, 3, 3, 3, 3, 2, 2, 2, 2, 2, 2, 2, 0, 0, 0
right_dots db   3, 3, 3, 1, 1, 1, 1, 1, 1, 1, 0, 0, 0, 0, 0, 0

title   db      ESC,'@',14,'PICTURE FROM A MINDSET',13,10,13,10
        db      ESC,'3',24              ; lines of 24/216 inch: just the height of eight wires
title_end:
columns db      ESC,'*',4               ; 80 dots per inch,
        dw      2*WIDE                  ; this many columns
columns_end:
newline db      13,10
finish  db      ESC,'2',13,10,12
finish_end:
no_module db    'This Mindset has no printer module.',13,10,'$'
problem db      'Stopped: the printer is off, has no paper, or you pressed Esc.',13,10,'$'
screen  dw      0
colors  dw      0,0
