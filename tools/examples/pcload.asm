; PC game loader for the Mindset (yasm -f bin). gameloader.py puts it on a disk or a cartridge.
;
; PC games that start from their own disk take over the whole machine. On a Mindset three things
; go wrong then:
;
;   - they fill interrupts 0Ah-0Fh with an empty handler, but the Mindset needs these itself:
;     0Fh brings the keyboard;
;   - their timer handler ends with a write to port 20h. The BIOS imitates that port with a DMA
;     channel that disk reads borrow, so a tick during a disk read is never finished, and the
;     timer stops for good;
;   - the BIOS lets other interrupts in while it imitates a port. If a handler of the game uses a
;     port just then, the BIOS looks for the request in the wrong place and hangs. BIOS 2.10 also
;     hangs when a game changes the video mode through a port: it waits for a screen interrupt
;     that cannot come while the one for ports is not finished.
;
; This program moves to the top of memory, starts the game's own boot sector, and from then on
; keeps the vectors in place, finishes the timer interrupt itself, and makes other interrupts
; wait while the BIOS imitates a port. It has to fit in one sector.

        bits    16
        cpu     186
        org     0

; 80186 interrupt controller
EOI     equ     0FF22h
SERVICE equ     0FF2Ch                  ; bit 0: a timer interrupt is not finished
TIMER   equ     8
PORTS   equ     0Ch                     ; the interrupt for PC ports
MASK    equ     0FF28h                  ; interrupts to hold back:
TICKS   equ     01h                     ;   timer,
WRITES  equ     10h                     ;   PC ports (and the floppy drive),
KEYS    equ     80h                     ;   keyboard

start:  cld                             ; at 0000:7C00 from a disk, xxxx:0100 from a cartridge
        call    here
here:   pop     si
        sub     si,here-start
        push    cs
        pop     ds
        xor     ax,ax
        cli
        mov     ss,ax
        mov     sp,7C00h
        sti
        mov     es,ax
        dec     word [es:413h]          ; take 1 KB from the end of memory
        int     12h                     ; ax = what is left, in KB
        shl     ax,6
        mov     es,ax
        xor     di,di
        mov     cx,256
        rep     movsw
        push    es
        push    word main
        retf

main:   push    cs
        pop     es
        xor     ax,ax
        mov     ds,ax
        cli
        mov     si,8*4                  ; remember the BIOS's vectors 08h-0Fh and 13h
        mov     di,vectors
        mov     cx,16
        rep     movsw
        mov     si,13h*4
        movsw
        movsw
        mov     si,2*4
        movsw
        movsw
        push    cs
        pop     ds
        mov     ax,cs                   ; 0Ch and 0Dh come here from now on
        mov     si,vectors+4*4
        mov     di,old0C
        mov     cx,4
        rep     movsw
        mov     di,vectors+4*4
        mov     word [di],new0C
        mov     [di+2],ax
        mov     word [di+4],new0D
        mov     [di+6],ax
        call    guard
        sti

        cmp     byte [ask],0
        je      load
again:  mov     si,text
.next:  lodsb
        test    al,al
        jz      .key
        mov     ah,0Eh
        mov     bx,7
        int     10h
        jmp     .next
.key:   xor     ax,ax
        int     16h
load:   mov     di,4                    ; a drive that is still starting up needs retries
.try:   xor     dx,dx
        mov     es,dx
        mov     bx,7C00h
        mov     cx,[sector]
        mov     ax,0201h
        int     13h
        jnc     .go
        xor     ax,ax
        int     13h
        dec     di
        jnz     .try
        jmp     again
.go:    xor     dx,dx
        mov     ds,dx
        jmp     0:7C00h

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
        mov     di,8*4                  ; 08h: leave the BIOS's, wrap the game's
        mov     ax,cs
        mov     dx,[es:di+2]
        cmp     dx,ax
        je      .done
        cmp     dx,0F000h
        jae     .done
        xchg    ax,dx
        mov     [game08+2],ax
        mov     ax,new08
        xchg    ax,[es:di]
        mov     [game08],ax
        mov     [es:di+2],dx
.done:  pop     es
        pop     ds
        popa
        ret

; The timer: let the game have it, then make sure that it is finished.
new08:  cmp     byte [cs:busy],0        ; called by the game's own handler, to go on to the BIOS
        jne     .bios
        inc     byte [cs:busy]
        pushf
        call    far [cs:game08]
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
.bios:  jmp     far [cs:vectors]

text:   db      13,10,"Put the game disk in drive A and press a key.",0
busy:   db      0

        times   506-($-$$) db 0
ask:    db      1                       ; gameloader.py changes these: 0 = do not ask,
        db      0
sector: dw      1                       ; and the sector (cx for INT 13h) that starts the game
        dw      0AA55h

; Room behind the program, in the 1 KB it took
        absolute 512
vectors: resd   8                       ; 08h-0Fh, with 0Ch and 0Dh replaced by ours
old13:  resd    1
old02:  resd    1
old0C:  resd    1
old0D:  resd    1
game08: resd    1
