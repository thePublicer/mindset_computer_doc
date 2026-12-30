; KEYMOUSE.COM: do keys get lost while the mouse moves? For the disk of testdisk.py.
; Build:  yasm -f bin keymouse.asm -o keymouse.com      (nasm works too)
;
; The keyboard's program forgets its queue when it is full, and a mouse that never rests fills it (see
; docs/peripherals-and-storage.md). The BIOS then takes a byte of the mouse for a key. An emulator shows
; that. Here a person holds down one key, F, first with a still mouse and then with a moving one. A held
; key repeats 20 times a second. If any other key comes, the Mindset has made it up.

        cpu     186
        org     100h

STILL   equ     91              ; ticks, 18.2 a second: 5 seconds
MOVING  equ     182             ; 10 seconds
KEPT    equ     12              ; wrong keys that are shown
F_KEY   equ     21h
ESC_    equ     27

%macro  say 1                   ; print a text that ends in 0
        mov     si,%1
        call    print
%endmacro

start:  cld
        mov     di,cleared
        mov     cx,(cleared_end-cleared)/2
        xor     ax,ax
        rep     stosw
        mov     ax,3
        int     10h
        say     intro
        call    get_key
        jz      quit

        mov     ax,3
        int     10h
        say     still_text
        mov     word [length],STILL
        mov     bp,first
        call    hold
        mov     ax,3
        int     10h
        say     moving_text
        call    get_key
        jz      quit
        say     begin_text
        mov     word [length],MOVING
        mov     bp,second
        call    hold
        call    results
        say     end_text
        call    get_key
quit:   mov     ax,4C00h        ; the results stay on the screen: TEST.COM reads them there
        int     21h

; Count what comes while F is held down. bp = where to: F, other keys, ticks with movement.
hold:   call    protect
        push    es
        push    byte 40h
        pop     es
.wait:  mov     ah,1            ; it begins with the first F
        int     16h
        jz      .wait
        mov     ah,0
        int     16h
        cmp     ah,F_KEY
        jne     .wait
        mov     ah,1Fh          ; Joystick / Mouse I/O: forget earlier movement
        int     0EEh
        cld
        mov     ax,[es:6Ch]
        mov     [began],ax
        mov     [tick],ax
.next:  mov     ah,1
        int     16h
        jz      .clock
        mov     ah,0
        int     16h
        cmp     ah,F_KEY        ; also with a Shift or Ctrl that nobody pressed
        jne     .other
        inc     word [bp]
        jmp     short .clock
.other: mov     di,[bp+2]
        inc     word [bp+2]
        cmp     di,KEPT
        jae     .clock
        shl     di,1
        mov     [bp+di+6],ax
.clock: mov     ax,[es:6Ch]
        cmp     ax,[tick]
        je      .next
        mov     [tick],ax
        push    bp
        mov     ah,1Fh          ; bx, cx = socket A across, down; dx, si = socket B
        int     0EEh
        cld
        pop     bp
        cmp     bx,cx           ; an empty socket or a joystick gives the same number twice
        jne     .moved
        cmp     dx,si
        je      .still
.moved: inc     word [bp+4]
.still: mov     ax,[tick]
        sub     ax,[began]
        cmp     ax,[length]
        jb      .next

        say     stop_text
        mov     ax,[es:6Ch]     ; until half a second passes without a key
.quiet: mov     [tick],ax
.silent:
        mov     ah,1
        int     16h
        jz      .none
        mov     ah,0
        int     16h
        mov     ax,[es:6Ch]
        jmp     .quiet
.none:  mov     ax,[es:6Ch]
        sub     ax,[tick]
        cmp     ax,9
        jb      .silent
        and     byte [es:17h],0F0h      ; let go of a Shift, Ctrl or Alt that nobody pressed
        mov     byte [es:18h],0
        pop     es
        jmp     short unprotect

; A made-up key may be Break or Print Screen. Nothing must happen then.
protect:
        push    es
        mov     ax,351Bh
        int     21h
        mov     [old_break],bx
        mov     [old_break+2],es
        mov     ax,3505h
        int     21h
        mov     [old_print],bx
        mov     [old_print+2],es
        pop     es
        mov     dx,ignore
        mov     ax,251Bh
        int     21h
        mov     ax,2505h
        int     21h
        ret
unprotect:
        push    ds
        lds     dx,[old_break]
        mov     ax,251Bh
        int     21h
        pop     ds
        push    ds
        lds     dx,[old_print]
        mov     ax,2505h
        int     21h
        pop     ds
        ret
ignore: iret

get_key:                        ; forget earlier keys, wait for one. Zero flag: it was Esc
        mov     ah,1            ; ask before reading it, so that TEST.COM leaves it to the person
        int     16h
        jz      .wait
        mov     ah,0
        int     16h
        jmp     get_key
.wait:  mov     ah,1
        int     16h
        jz      .wait
        mov     ah,0
        int     16h
        cmp     al,ESC_
        ret

; ---------------------------------------------------------------- the results

results:
        mov     ax,3
        int     10h
        say     title
        mov     si,name1
        mov     bp,first
        mov     cx,STILL
        call    row
        mov     si,name2
        mov     bp,second
        mov     cx,MOVING
        call    row
        say     others_text
        mov     bp,second
        mov     cx,[bp+2]
        cmp     cx,KEPT
        jbe     .few
        mov     cx,KEPT
.few:   jcxz    .none
        lea     di,[bp+6]
.key:   mov     ax,[di]
        push    cx
        call    hex4
        pop     cx
        mov     al,' '
        call    letter
        inc     di
        inc     di
        loop    .key
        jmp     short .said
.none:  say     none_text
.said:  say     line_end

        mov     si,short_text           ; F must repeat, or nothing can be said
        cmp     word [first],20
        jb      .end
        mov     si,rest_text
        cmp     word [second+4],MOVING*7/10
        jb      .end
        mov     si,wrong_text
        cmp     word [second+2],0
        jne     .end
        mov     si,lost_text            ; the second time was twice as long
        mov     ax,[first]
        mov     bx,MOVING/STILL*92
        mul     bx
        mov     bx,100
        div     bx                      ; 92 % of that: a good keyboard gives 96 %
        cmp     [second],ax
        jb      .end
        mov     si,fine_text
.end:   jmp     print

; One line: the name at si, the counts at bp, cx = ticks
row:    call    print
        mov     ax,[bp]
        call    number
        mov     ax,[bp+2]
        call    number
        mov     ax,[bp+4]
        mov     bx,100
        mul     bx
        div     cx
        call    number
        say     percent_text
        ret

print:  lodsb
        or      al,al
        jz      .end
        call    letter
        jmp     print
.end:   ret

letter: pusha                           ; the character in al
        mov     ah,0Eh
        mov     bx,7
        int     10h
        popa
        ret

; ax without a sign, and spaces before it to make 9 characters
number: pusha
        mov     di,digits_end
        mov     cx,9
.divide:
        xor     dx,dx
        mov     bx,10
        div     bx
        add     dl,'0'
        dec     di
        mov     [di],dl
        dec     cx
        or      ax,ax
        jnz     .divide
.space: mov     al,' '
        call    letter
        loop    .space
        mov     si,di
        call    print
        popa
        ret

; ax as four digits, base 16
hex4:   mov     cx,4
.digit: rol     ax,4
        push    ax
        and     al,15
        add     al,'0'
        cmp     al,'9'
        jbe     .show
        add     al,7
.show:  call    letter
        pop     ax
        loop    .digit
        ret

; ---------------------------------------------------------------- texts

intro           db 'KEYS AND MOUSE',13,10,13,10
                db 'Does the Mindset lose keys while the mouse moves? An emulator does.',13,10
                db 'You need a mouse. This takes one minute.',13,10,13,10
                db 'You will hold down one key, F, two times: first with the mouse lying still,',13,10
                db 'then while you move it. Strange letters and beeps do no harm here.',13,10
                db 'If a key does nothing afterwards, press it again.',13,10,13,10
                db 'Any key: start. Esc: back',13,10,0
still_text      db 'Step 1 of 2',13,10,13,10
                db 'Do not touch the mouse. Hold down F until you read STOP. That is 5 seconds.',13,10,0
moving_text     db 'Step 2 of 2',13,10,13,10
                db 'Take the mouse and move it in circles, as big as a hand and rather fast. It',13,10
                db 'must never rest. Then hold down F with your other hand, and go on with the',13,10
                db 'circles until you read STOP. That is 10 seconds.',13,10,13,10
                db 'Space: I am ready. Esc: stop',13,10,0
begin_text      db 13,10,'Move the mouse, then hold down F.',13,10,0
stop_text       db 13,10,'STOP. Let go of F and the mouse.',13,10,0

title           db 'KEYS AND MOUSE',13,10,13,10
                db '                    F came   Others   Moving',13,10,0
name1           db '1 mouse still    ',0
name2           db '2 mouse moving   ',0
percent_text    db ' %',13,10,0
others_text     db 13,10,'Other keys: ',0
none_text       db 'none',0
wrong_text      db 'Result: KEYS WERE LOST AND WRONG ONES CAME',13,10,0
lost_text       db 'Result: KEYS WERE LOST',13,10,0
fine_text       db 'Result: no key was lost',13,10,0
rest_text       db 'Result: the mouse rested too often to tell. Please try again',13,10,0
short_text      db 'Result: F was not held long enough to tell. Please try again',13,10,0
end_text        db 13,10,'Any key: end',0
line_end        db 13,10,0

digits          db '     '
digits_end      db 0

        align   2
end:                            ; what follows is not part of the file
        absolute end
cleared:
length          resw 1
began           resw 1
tick            resw 1
old_break       resw 2
old_print       resw 2
first           resw 3+KEPT     ; F, other keys, ticks with movement, the other keys
second          resw 3+KEPT
cleared_end:
