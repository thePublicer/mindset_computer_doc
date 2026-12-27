; Changes the settings that a Mindset keeps while it is switched off. nvram.py com writes this
; program with the five bytes at the start filled in.
;     yasm -f bin setnvram.asm -o setnvram.com    (as it stands, it only shows the settings)

        cpu     186
        org     100h

        jmp     short start
keep:   db      0FFh            ; bits of the configuration byte to leave alone
set:    db      0               ; bits to switch on
place:  db      0               ; 1 = change the screen position
xy:     db      0               ; the new position
write:  db      0               ; 0 = only show the settings

CONFIG  equ     9Dh             ; System MCU commands: battery-backed bytes 1Dh and 1Eh
POSITION equ    9Eh
VALID   equ     20h             ; cleared when the memory lost its power

start:  cld
        mov     al,CONFIG
        call    get
        jc      no_answer
        mov     bl,ah
        mov     al,POSITION
        call    get
        jc      no_answer
        mov     bh,ah           ; bl, bh = the settings now
        mov     di,old_text
        call    hex
        mov     dx,old_line
        mov     ah,09h
        int     21h

        test    bl,VALID
        jnz     .usable
        mov     bx,6D34h        ; what the BIOS itself uses after a power failure
.usable:
        and     bl,[keep]
        or      bl,[set]
        cmp     byte [place],0
        je      .same
        mov     bh,[xy]
.same:  cmp     byte [write],0
        je      quit
        mov     di,new_text
        call    hex

        mov     al,CONFIG
        mov     ah,bl
        call    put
        jc      no_answer
        mov     al,POSITION
        mov     ah,bh
        call    put
        jc      no_answer
        mov     al,CONFIG       ; read both back
        call    get
        jc      no_answer
        cmp     ah,bl
        jne     failed
        mov     al,POSITION
        call    get
        jc      no_answer
        cmp     ah,bh
        jne     failed

        mov     al,bh           ; Set Screen Position: use it straight away
        mov     ah,03h
        int     0EEh
        mov     al,bl           ; Enable/Disable Beeper, too
        shr     al,6
        and     al,1
        mov     ah,36h
        int     0EEh
        mov     dx,done_text
        jmp     short print
no_answer:
        mov     dx,no_text
        jmp     short print
failed: mov     dx,bad_text
print:  mov     ah,09h
        int     21h
quit:   mov     ax,4C00h
        int     21h

hex:    mov     al,bl           ; write bl and bh as four digits at di
        call    .byte
        mov     al,bh
.byte:  aam     16
        xchg    al,ah
        call    .digit
        mov     al,ah
.digit: add     al,'0'
        cmp     al,'9'
        jbe     .store
        add     al,7
.store: stosb
        ret

; Send command al to the System MCU. get: the answer in ah. put: then send ah.
; Carry = no answer. The keyboard interrupt also talks to this chip, so it has to wait; memory
; refresh is an interrupt too and must not, so this raises the priority mask instead of using cli.
get:    push    bx
        mov     bl,8            ; wait until the answer is in
        jmp     short talk
put:    push    bx
        mov     bl,0Ah          ; wait until the command was taken
talk:   push    cx
        push    dx
        mov     bh,al
        mov     cx,ax           ; ch = the byte to send
        mov     dx,0FF2Ah       ; 80186 interrupt priority mask
        in      ax,dx
        push    ax
        mov     ax,1
        out     dx,ax
        mov     dx,8282h
        push    cx
        xor     cx,cx
.busy:  in      al,dx
        test    al,2
        loopnz  .busy
        jnz     .fail
        mov     al,bh
        out     dx,al
        xor     cx,cx
.wait:  in      al,dx
        test    al,bl
        loopnz  .wait
        jnz     .fail
        pop     cx
        mov     dx,8280h
        cmp     bl,8
        jne     .send
        in      al,dx
        mov     ch,al
        jmp     short .ok
.send:  mov     al,ch
        out     dx,al
.ok:    clc
        jmp     short .end
.fail:  pop     cx
        stc
.end:   pushf
        pop     bx              ; keep the carry flag
        pop     ax
        mov     dx,0FF2Ah
        out     dx,ax
        mov     ah,ch
        push    bx
        popf
        pop     dx
        pop     cx
        pop     bx
        ret

old_line: db    'Settings: '
old_text: db    '0000',13,10,'$'
done_text: db   'Changed to '
new_text: db    '0000. Display and boot order change after Alt+Reset.$'
no_text: db     'The System MCU does not answer. Is this a Mindset?$'
bad_text: db    'The settings did not stay. Check them with Alt+Sys Config.$'
