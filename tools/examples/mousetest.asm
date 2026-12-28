; MOUSTEST.COM: does slow mouse movement to the left and up get lost? For the disk of testdisk.py.
; Build:  yasm -f bin mousetest.asm -o moustest.com      (nasm works too)
;
; The keyboard's program takes a mouse that moves by -1 again and again for an empty socket (see
; docs/peripherals-and-storage.md). An emulator shows that, but nobody knows whether a real mouse
; does. So a person moves the mouse there and back, slowly and then fast, and this program compares.

        cpu     186
        org     100h

STEPS   equ     6
ONE     equ     16              ; bytes for each step: for socket A and B: across, down, readings, small
RAW     equ     40              ; readings of step 2 that are kept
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
        mov     word [step],0
next:   mov     ax,3
        int     10h
        say     step_text
        mov     al,[step]
        add     al,'1'
        call    letter
        say     of_text
        mov     bx,[step]
        shl     bx,1
        mov     si,[orders+bx]
        call    print
        say     ready_text
        call    get_key         ; hands on the mouse first
        jz      quit
        say     go_text
        call    measure
        jz      quit
        inc     word [step]
        cmp     word [step],STEPS
        jb      next
        call    results
        say     end_text
        call    get_key
quit:   mov     ax,4C00h        ; the results stay on the screen: TEST.COM reads them there
        int     21h

; Add up what the mouse does until a key is pressed. Zero flag: it was Esc.
measure:
        push    es
        push    byte 40h
        pop     es
        mov     ah,1Fh          ; Joystick / Mouse I/O: forget earlier movement
        int     0EEh
        cld
        mov     ax,[es:6Ch]
        mov     [began],ax
.again: mov     ah,1Fh          ; bx, cx = socket A across, down; dx, si = socket B
        int     0EEh
        cld
        push    si
        push    dx
        mov     di,[step]
        shl     di,4
        add     di,sums
        mov     bp,raw_a
        call    reading
        pop     bx
        pop     cx
        add     di,ONE/2
        mov     bp,raw_b
        call    reading
        mov     ah,1            ; ask before reading the key, so that TEST.COM leaves it to the person
        int     16h
        jz      .again
        mov     ax,[es:6Ch]
        sub     ax,[began]
        mov     bx,[step]
        shl     bx,1
        mov     [ticks+bx],ax
        pop     es
        jmp     short read_key

; One answer, bx across and cx down, for the numbers at di. bp = where to keep the first ones.
reading:
        mov     ax,bx
        or      ax,cx
        jz      .end
        add     [di],bx
        add     [di+2],cx
        inc     word [di+4]
        lea     ax,[bx+1]       ; -1, 0 or 1?
        cmp     ax,2
        ja      .big
        mov     ax,cx
        inc     ax
        cmp     ax,2
        ja      .big
        inc     word [di+6]
.big:   cmp     bx,cx           ; an empty socket or a joystick gives the same number twice
        je      .same
        inc     word [unequal_a+bp-raw_a]
.same:  cmp     word [step],1
        jne     .end
        push    di
        mov     di,[ds:bp+2]
        cmp     di,RAW
        jae     .full
        inc     word [ds:bp+2]
        shl     di,1
        mov     [ds:bp+di+4],bx
.full:  pop     di
.end:   ret

get_key:                        ; wait for a key. Zero flag: it was Esc
        mov     ah,1
        int     16h
        jz      get_key
read_key:
        mov     ah,0
        int     16h
        cmp     al,ESC_
        ret

; ---------------------------------------------------------------- the results

results:
        mov     ax,3
        int     10h
        say     title
        mov     word [side],0
        mov     bp,raw_a
        mov     al,'A'
        mov     dx,[unequal_a]
        cmp     dx,[unequal_b]
        jae     .side
        mov     word [side],ONE/2
        mov     bp,raw_b
        mov     al,'B'
.side:  call    letter
        say     columns

        xor     cx,cx                   ; one line for each step
.line:  mov     bx,cx
        shl     bx,1
        mov     si,[names+bx]
        call    print
        mov     di,cx
        shl     di,4
        add     di,[side]
        mov     ax,[sums+di]
        call    number
        mov     ax,[sums+di+2]
        call    number
        mov     ax,[sums+di+4]
        call    number
        mov     ax,[sums+di+6]
        call    number
        mov     bx,cx
        shl     bx,1
        mov     ax,[ticks+bx]           ; 18.2 ticks are a second
        mov     dx,10
        mul     dx
        mov     bx,182
        div     bx
        call    number
        say     line_end
        inc     cx
        cmp     cx,STEPS
        jb      .line

        say     back_text
        mov     di,pairs                ; how much came back?
.pair:  mov     si,[di]
        call    print
        mov     bx,[di+2]
        add     bx,[side]
        mov     cx,[sums+bx]            ; there
        mov     ax,[sums+bx+ONE]        ; and back
        neg     ax
        or      cx,cx
        jns     .plus
        neg     cx                      ; the mouse was held the other way round
        neg     ax
.plus:  mov     si,little_text
        cmp     cx,30
        jb      .word
        or      ax,ax
        jns     .some
        xor     ax,ax
.some:  mov     bx,100
        mul     bx
        div     cx
        push    ax
        call    number
        say     percent_text
        pop     ax
        mov     si,lost_text
        cmp     ax,85
        jb      .word
        mov     si,fine_text
        cmp     ax,115
        jbe     .word
        mov     si,more_text
.word:  call    print
        add     di,4
        cmp     di,pairs_end
        jb      .pair

        say     raw_text                ; the first readings on the slow way back
        mov     cx,[ds:bp+2]
        jcxz    .none
        lea     di,[bp+4]
.raw:   mov     ax,[di]
        call    signed
        mov     al,' '
        call    letter
        inc     di
        inc     di
        loop    .raw
.none:  say     line_end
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

; ax with its sign, and spaces before it to make 9 characters
number: push    word 9
        jmp     short signed.width
signed: push    word 0
.width: pusha
        mov     bp,sp
        mov     di,digits_end
        mov     cx,ax
        or      ax,ax
        jns     .divide
        neg     ax
.divide:
        xor     dx,dx
        mov     bx,10
        div     bx
        add     dl,'0'
        dec     di
        mov     [di],dl
        or      ax,ax
        jnz     .divide
        or      cx,cx
        jns     .pad
        dec     di
        mov     byte [di],'-'
.pad:   mov     cx,digits_end
        sub     cx,di                   ; so long is it
        mov     dx,[bp+16]
        sub     dx,cx
        jbe     .show
.space: mov     al,' '
        call    letter
        dec     dx
        jnz     .space
.show:  mov     si,di
        call    print
        popa
        add     sp,2
        ret

; ---------------------------------------------------------------- texts

orders: dw      order1, order2, order3, order4, order5, order6
names:  dw      name1, name2, name3, name4, name5, name6
pairs:  dw      pair1, 0                ; text, where the way there is
        dw      pair2, 2*ONE+2
        dw      pair3, 4*ONE
pairs_end:

intro           db 'MOUSE TEST',13,10,13,10
                db 'Does the Mindset lose slow movement to the left and up? An emulator does.',13,10
                db 'You need a mouse, and about 15 cm (6 inches) of free table.',13,10,13,10
                db 'You will move the mouse there and back three times. What counts is that it',13,10
                db 'comes back to the same place. So mark the start, for example with a book as',13,10
                db 'a stop, and put a second thing where you turn around. Do not lift the mouse.',13,10,13,10
                db 'Any key: start. Esc: back',13,10,0
step_text       db 'Step ',0
of_text         db ' of 6',13,10,13,10,0
order1          db 'SLOWLY to the RIGHT, up to the second mark. Take about 10 seconds.',13,10,0
order2          db 'SLOWLY back to the LEFT, to the first mark. Take about 10 seconds.',13,10,0
order3          db 'SLOWLY TOWARDS you, about as far. Take about 10 seconds.',13,10,0
order4          db 'SLOWLY AWAY from you, back to where you were. Take about 10 seconds.',13,10,0
order5          db 'FAST to the RIGHT, up to the second mark. Take about 1 second.',13,10,0
order6          db 'FAST back to the LEFT, to the first mark. Take about 1 second.',13,10,0
ready_text      db 13,10,'Space: I am ready. Esc: stop',13,10,0
go_text         db 13,10,'Move now, and press Space when you are there.',13,10,0

title           db 'MOUSE TEST, mouse in socket ',0
columns         db 13,10,13,10
                db '                    Across     Down Readings    Small  Seconds',13,10,0
name1           db '1 slowly right   ',0
name2           db '2 slowly left    ',0
name3           db '3 slowly down    ',0
name4           db '4 slowly up      ',0
name5           db '5 fast right     ',0
name6           db '6 fast left      ',0
back_text       db 13,10,'What came back, if the way there is 100 %:',13,10,0
pair1           db 'Slowly left    ',0
pair2           db 'Slowly up      ',0
pair3           db 'Fast left      ',0
percent_text    db ' %  ',0
fine_text       db 'nothing lost',13,10,0
lost_text       db 'MOVEMENT WAS LOST',13,10,0
more_text       db 'more than went there',13,10,0
little_text     db '       too little movement to tell',13,10,0
raw_text        db 13,10,'First readings of step 2, across:',13,10,0
end_text        db 13,10,'Any key: end',0
line_end        db 13,10,0

digits          db '       '
digits_end      db 0

        align   2
end:                            ; what follows is not part of the file
        absolute end
cleared:
step            resw 1
side            resw 1
began           resw 1
ticks           resw STEPS
sums            resb STEPS*ONE
raw_a:                          ; for each socket: unequal readings, how many are kept, the readings
unequal_a       resw 2+RAW
raw_b:
unequal_b       resw 2+RAW
cleared_end:
