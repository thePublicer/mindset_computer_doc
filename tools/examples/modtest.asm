; Shows the modules in the back of a Mindset, then runs the example module of docs/module-guide.md:
; eight lights, eight buttons and an interrupt.
; Build:  yasm -f bin modtest.asm -o modtest.com      (nasm works too)

        cpu     186
        org     100h

MY_ID   equ     2Ah                     ; bits 0-6 of the module's ID

; Ports of the module, counted from its slot
DATA    equ     0                       ; write: lights (1 = on). read: buttons (0 = pressed)
CONTROL equ     2                       ; write: bit 0 = allow the interrupt; forgets a waiting one
                                        ; read: bit 0 = a button press is waiting

start:  cld
        mov     dx,title
        call    print
        mov     ah,20h                  ; Get Module ID Table
        int     0EEh                    ; CX slots, DX port of the first one, ES:BX the IDs
        mov     bp,'0'
.slot:  push    cx
        push    dx
        push    dx
        mov     dx,slot_text
        call    print
        mov     ax,bp
        call    print_char
        mov     dx,port_text
        call    print
        pop     ax
        call    print_word
        mov     dx,id_text
        call    print
        mov     al,[es:bx]
        call    print_byte
        pop     dx
        mov     al,[es:bx]
        and     al,7Fh                  ; bit 7 is no part of the ID
        cmp     al,MY_ID
        jne     .next
        mov     [port],dx
        push    dx
        mov     dx,mine_text
        call    print
        pop     dx
.next:  add     dx,40h
        inc     bx
        inc     bp
        pop     cx
        loop    .slot

        cmp     word [port],0
        jne     found
        mov     dx,none_text
        call    print
        mov     ax,4C01h
        int     21h

found:  mov     dx,help_text
        call    print
        mov     ax,0BBE8h               ; the handler another program may have set. 1.07 has no call
        mov     es,ax                   ; for this; both BIOSes keep it here
        les     bx,[es:3F61h]
        mov     [old],bx
        mov     [old+2],es
        push    cs
        pop     es
        mov     bx,on_module
        mov     ah,33h                  ; Set Module Int
        int     0EEh
        mov     dx,[port]
        add     dx,CONTROL
        mov     al,1                    ; only now may the module interrupt
        out     dx,al

        push    40h
        pop     es
again:  mov     cl,[es:6Ch]             ; the clock: 18.2 times a second
        shr     cl,2
        and     cl,7
        mov     bl,1
        shl     bl,cl                   ; a running light
        mov     dx,[port]
        in      al,dx                   ; DATA
        not     al                      ; 1 = pressed
        mov     bh,al
        or      al,bl
        out     dx,al
        mov     cl,[count]
        cmp     bh,[buttons]
        jne     .show
        cmp     cl,[shown]
        je      .key
.show:  mov     [buttons],bh
        mov     [shown],cl
        mov     dx,buttons_text
        call    print
        mov     al,bh
        call    print_byte
        mov     dx,count_text
        call    print
        mov     al,cl
        call    print_byte
.key:   mov     ah,1
        int     16h
        jz      again
        mov     ah,0
        int     16h

        mov     dx,[port]               ; first the module goes quiet, then the handler goes away
        mov     al,0
        out     dx,al
        add     dx,CONTROL
        out     dx,al
        les     bx,[old]
        mov     ah,33h
        int     0EEh
        mov     dx,end_text
        call    print
        mov     ax,4C00h
        int     21h

; The BIOS calls this for every module interrupt, also for those of other modules, the floppy
; drives and PC ports. It has saved AX, DX and DS. Everything else must stay as it is.
on_module:
        push    cs
        pop     ds
        mov     dx,[port]
        add     dx,CONTROL
        in      al,dx
        test    al,1                    ; was it this module?
        jz      .other
        mov     al,1
        out     dx,al                   ; let go of the interrupt line, or it comes again forever
        inc     byte [count]
.other: mov     ax,[old]
        or      ax,[old+2]
        jz      .done
        call    far [old]
.done:  retf

print:  mov     ah,9
        int     21h
        ret

print_word:
        push    ax
        mov     al,ah
        call    print_byte
        pop     ax
print_byte:
        push    ax
        shr     al,4
        call    print_digit
        pop     ax
        and     al,15
print_digit:
        cmp     al,10
        jb      .ok
        add     al,7
.ok:    add     al,'0'
print_char:
        push    dx
        mov     dl,al
        mov     ah,2
        int     21h
        pop     dx
        ret

title           db      'Modules',13,10,'$'
slot_text       db      13,10,'Slot $'
port_text       db      '  port $'
id_text         db      '  ID $'
mine_text       db      '  <- this one$'
none_text       db      13,10,13,10,'The example module is not there.',13,10,'$'
help_text       db      13,10,13,10,'Press its buttons. Any key ends.',13,10,'$'
buttons_text    db      13,'Buttons $'
count_text      db      '  interrupts $'
end_text        db      13,10,'$'

port            dw      0
old             dw      0,0
buttons         db      0
shown           db      0FFh
count           db      0
