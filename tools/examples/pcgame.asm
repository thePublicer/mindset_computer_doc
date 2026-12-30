; PCGAME.COM: runs a PC game from MS-DOS that hangs or ignores the keyboard on a Mindset.
; Build:  yasm -f bin pcgame.asm -o pcgame.com      (nasm works too)
;
;   PCGAME PRINCE CGA        starts PRINCE.COM or PRINCE.EXE with "CGA"
;
; It does for DOS programs what pcload.asm does for games that start from their own disk; what goes
; wrong on a Mindset is explained there. It stays in memory while the game runs, and then puts
; everything back. It also answers the interrupts that MS-DOS 2.11 leaves empty, as guard.asm does.

        bits    16
        cpu     186
        org     100h

; 80186 interrupt controller
EOI     equ     0FF22h
SERVICE equ     0FF2Ch                  ; bit 0: a timer interrupt is not finished
TIMER   equ     8
PORTS   equ     0Ch                     ; the interrupt for PC ports
MASK    equ     0FF28h                  ; interrupts to hold back:
TICKS   equ     01h                     ;   timer,
WRITES  equ     10h                     ;   PC ports (and the floppy drive),
KEYS    equ     80h                     ;   keyboard


start:  jmp     install

; ---------------------------------------------------------------- while the game runs

; Look at what the game did to the vectors before every disk operation, and once a frame.
new0D:  call    guard
        jmp     far [cs:old0D]

; The game's keyboard handler reads a port, which does not work during a disk operation: let keys
; wait. The BIOS's own handler would not mind, but it does not mind waiting either.
new13:  call    guard
        push    ax
        push    dx
        mov     dx,MASK
        in      ax,dx
        or      al,KEYS
        out     dx,ax
        pop     dx
        pop     ax
        pushf
        call    far [cs:old13]
        pushf
        cli
        push    ax
        push    dx
        mov     dx,MASK
        in      ax,dx
        and     al,~KEYS & 0FFh
        out     dx,ax
        pop     dx
        pop     ax
        popf
        retf    2

; The BIOS imitates ports in interrupts 02h (reads: the answer is in al) and 0Ch (writes).
; One can come inside another, so the old mask goes on the stack.
new02:  push    bx
        mov     bx,old02
        jmp     short alone
new0C:  push    bx
        mov     bx,old0C
alone:  push    dx                      ; place for the mask
        push    dx
        push    ax
        push    bp
        mov     bp,sp
        mov     dx,MASK
        in      ax,dx
        mov     [bp+6],ax
        or      al,TICKS | WRITES | KEYS
        out     dx,ax
        mov     dx,EOI                  ; let the screen's interrupts through
        mov     ax,PORTS
        out     dx,ax
        pop     bp
        pop     ax
        pop     dx
        pushf
        call    far [cs:bx]
        cli
        pop     bx                      ; the mask
        push    dx
        push    ax
        mov     dx,MASK
        mov     ax,bx
        out     dx,ax
        pop     ax
        pop     dx
        pop     bx
        iret

; Interrupts must be off.
guard:  pusha
        push    ds
        push    es
        cld
        push    cs
        pop     ds
        xor     ax,ax
        mov     es,ax
        mov     word [es:2*4],new02
        mov     [es:2*4+2],cs
        mov     word [es:13h*4],new13
        mov     [es:13h*4+2],cs
        mov     si,vectors+2*4          ; 0Ah-0Fh: always the Mindset's own
        mov     di,0Ah*4
        mov     cx,12
        rep     movsw
        mov     di,8*4                  ; 08h: which handler does the game use now?
        mov     ax,cs
        mov     dx,[es:di+2]
        mov     bx,[es:di]
        mov     si,-STEP
        cmp     dx,[vectors+2]          ; the one we found: leave it
        jne     .ours
        cmp     bx,[vectors]
        je      .set
.ours:  mov     si,bx                   ; one of our entries: it may have gone back to an older one
        sub     si,entries
        cmp     dx,ax
        je      .set
        mov     si,[active]             ; a new one. It may pass ticks on to the one before
        cmp     si,(LEVELS-1)*STEP
        je      .full
        add     si,STEP
.full:  mov     [game08+si],bx
        mov     [game08+si+2],dx
        lea     bx,[entries+si]
        mov     [es:di],bx
        mov     [es:di+2],ax
.set:   mov     [active],si
.done:  pop     es
        pop     ds
        popa
        ret

; The timer: let the game have it, then make sure that it is finished. A game may put a second
; handler on top of its first, and that one calls what it found: us. So there is an entry for each.
LEVELS  equ     4
STEP    equ     8                       ; bytes from one entry to the next

%macro entry 1
%%here: push    bx
        mov     bx,game08+%1*STEP
        jmp     near new08
        times   STEP-($-%%here) nop
%endmacro

entries:
        entry   0
        entry   1
        entry   2
        entry   3

new08:  cli
        push    ax
        mov     ax,[cs:bx]
        mov     [cs:next],ax
        mov     ax,[cs:bx+2]
        mov     [cs:next+2],ax
        pop     ax
        pop     bx
        cmp     byte [cs:busy],0        ; called by a handler of the game, not by the timer
        jne     .chain
        inc     byte [cs:busy]
        pushf
        call    far [cs:next]
        cli
        dec     byte [cs:busy]
        push    ax
        push    dx
        mov     dx,SERVICE
        in      ax,dx
        test    al,1
        jz      .ok
        mov     dx,EOI
        mov     ax,TIMER
        out     dx,ax
.ok:    pop     dx
        pop     ax
        iret
.chain: jmp     far [cs:next]

busy:   db      0
active: dw      -STEP                   ; STEP * the number of the entry in use

; What MS-DOS 2.11 leaves empty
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

; ---------------------------------------------------------------- start the game and wait for its end

install:
        cld
        mov     sp,stack_end
        mov     bx,(stack_end+15) >> 4  ; keep only what we need
        mov     ah,4Ah
        int     21h

        mov     si,81h                  ; the game's name
.space: lodsb
        cmp     al,' '
        je      .space
        cmp     al,9
        je      .space
        cmp     al,13
        jne     .name
        mov     dx,usage
        jmp     .say
.name:  mov     di,name
        xor     bx,bx                   ; the last dot
.copy:  cmp     al,'.'
        jne     .slash
        mov     bx,di
.slash: cmp     al,'\'                  ; a dot before this belongs to a folder
        jne     .store
        xor     bx,bx
.store: stosb
        lodsb
        cmp     al,' '
        ja      .copy
        dec     si                      ; the rest is for the game, with the space or the end
        mov     byte [di],0
        mov     [name_end],di
        mov     [dot],bx
        mov     di,tail+1
        xor     cx,cx
.rest:  lodsb
        stosb
        cmp     al,13
        je      .tail
        inc     cx
        jmp     .rest
.tail:  mov     [tail],cl

        mov     si,tail+1               ; old programs find their first two words in these
        mov     di,fcb1
        mov     ax,2901h
        int     21h
        mov     di,fcb2
        mov     ax,2901h
        int     21h
        mov     ax,cs
        mov     [block+4],ax
        mov     [block+8],ax
        mov     [block+12],ax
        mov     ax,[2Ch]
        mov     [block],ax

        call    protect
        cmp     word [dot],0
        jne     .run
        mov     si,com
        call    extend
        call    exec
        jnc     .ended
        cmp     ax,2                    ; no such file: it may be an .EXE
        jne     .failed
        mov     si,exe
        call    extend
.run:   call    exec
        jnc     .ended
.failed:
        call    restore
        mov     dx,cannot
.say:   mov     ah,9
        int     21h
        mov     ax,4C01h
        int     21h
.ended: call    restore
        mov     ah,4Dh                  ; end with the game's own result
        int     21h
        mov     ah,4Ch
        int     21h

extend: mov     di,[name_end]
        movsw
        movsw
        movsb
        ret

exec:   mov     [stack],sp              ; MS-DOS 2 loses all registers here
        mov     dx,name
        mov     bx,block
        mov     ax,4B00h
        int     21h
        cli
        mov     bx,cs
        mov     ss,bx
        mov     sp,[cs:stack]
        sti
        mov     ds,bx
        mov     es,bx
        cld
        ret

protect:
        push    es
        xor     ax,ax
        mov     ds,ax
        cli
        xor     si,si                   ; remember 00h-3Fh, all of them
        mov     di,before
        mov     cx,80h
        rep     movsw
        push    cs
        pop     ds
        mov     si,before+8*4
        mov     di,vectors
        mov     cx,16
        rep     movsw
        mov     si,before+13h*4
        mov     di,old13
        movsw
        movsw
        mov     si,before+2*4
        movsw
        movsw
        mov     si,vectors+4*4
        movsw
        movsw
        movsw
        movsw
        mov     ax,cs                   ; 0Ch and 0Dh come here from now on
        mov     word [vectors+4*4],new0C
        mov     [vectors+4*4+2],ax
        mov     word [vectors+5*4],new0D
        mov     [vectors+5*4+2],ax
        xor     ax,ax
        mov     es,ax
        mov     si,empty
        mov     cx,4
.next:  lodsw
        mov     di,ax
        lodsw
        mov     dx,[es:di]              ; has it an owner?
        or      dx,[es:di+2]
        jz      .ours
        push    ds
        lds     bx,[es:di]
        cmp     byte [bx],0CFh          ; one that only returns is no owner
        pop     ds
        jne     .skip
.ours:  stosw
        mov     [es:di],cs
.skip:  loop    .next
        call    guard
        sti
        pop     es
        ret

restore:
        push    es
        xor     ax,ax
        mov     es,ax
        cli
        mov     si,before
        xor     di,di
        mov     cx,80h
        rep     movsw
        sti
        pop     es
        ret

empty:  dw      29h*4,int29, 2Ah*4,nothing, 2Fh*4,nothing, 33h*4,int33
com:    db      ".COM",0
exe:    db      ".EXE",0
usage:  db      "PCGAME helps PC games that hang or",13,10,"ignore the keyboard on a Mindset.",13,10
        db      "Type PCGAME, the game's name and its",13,10,"options, such as: PCGAME PRINCE CGA",13,10,"$"
cannot: db      "PCGAME cannot start that program. Is",13,10,"the name right? Is there enough memory?",13,10,"$"
block:  dw      0, tail,0, fcb1,0, fcb2,0

        section .bss
        alignb  2
vectors: resd   8                       ; 08h-0Fh, with 0Ch and 0Dh replaced by ours
old13:  resd    1
old02:  resd    1
old0C:  resd    1
old0D:  resd    1
game08: resb    LEVELS*STEP
next:   resd    1
stack:  resw    1
dot:    resw    1
name_end: resw  1
before: resd    40h
fcb1:   resb    37
fcb2:   resb    37
tail:   resb    130
name:   resb    134
        resw    200
stack_end:
