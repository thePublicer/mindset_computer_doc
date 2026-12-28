; GUARD.COM: answers the interrupts that MS-DOS 2.11 leaves empty, so that a PC program which calls
; one gets "nothing here" and goes on, instead of running off into nowhere.
; Build:  yasm -f bin guard.asm -o guard.com      (nasm works too)
;
;   INT 29h   write a character           done with the BIOS
;   INT 2Ah   network                     "not there"
;   INT 2Fh   resident parts of DOS       "not there"
;   INT 33h   mouse driver                "no mouse"
;
; Start it once, before the program. It stays in memory until the next restart. An interrupt that
; already has an owner is left alone, so load a mouse driver before or after it, as you like.
; Other empty interrupts stay empty: programs look for those to use them for themselves.

        cpu     186
        org     100h

start:  jmp     install

int29:  push    ax
        push    bx
        push    bp                      ; some BIOSes lose it when the screen scrolls
        mov     ah,0Eh
        mov     bx,7
        int     10h
        pop     bp
        pop     bx
        pop     ax
        iret

int33:  xor     ax,ax                   ; no mouse; the others return everything as it was
nothing:
        iret
resident_end:

; ---------------------------------------------------------------- only needed once

install:
        cld
        mov     si,list
.next:  lodsb                           ; the interrupt's number
        test    al,al
        jz      .done
        mov     cl,al
        lodsw
        mov     dx,ax                   ; our handler
        mov     al,cl
        mov     ah,35h                  ; MS-DOS: get the vector into es:bx
        int     21h
        mov     ax,es
        or      ax,bx
        jnz     .next
        mov     al,cl
        mov     ah,25h                  ; MS-DOS: set it to ds:dx
        int     21h
        inc     byte [filled]
        jmp     .next

.done:  push    cs
        pop     es
        cmp     byte [filled],0
        je      .nothing
        mov     dx,ready
        mov     ah,9
        int     21h
        mov     dx,resident_end
        int     27h                     ; stay in memory up to there

.nothing:
        mov     dx,not_needed
        mov     ah,9
        int     21h
        mov     ax,4C01h
        int     21h

list:   db      29h
        dw      int29
        db      2Ah
        dw      nothing
        db      2Fh
        dw      nothing
        db      33h
        dw      int33
        db      0

filled: db      0
ready:  db      "Empty interrupts are guarded.",13,10,"$"
not_needed:
        db      "No empty interrupts found. GUARD is not needed, or loaded already.",13,10,"$"
