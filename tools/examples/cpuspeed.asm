; Measures how fast the processor of a Mindset is: clocks for single instructions, for moving
; memory, and the time for four small programs. cpuspeed.py writes it as a .COM or a cartridge.
; Build:  yasm -f bin cpuspeed.asm -o cpuspeed.com      (nasm works too)
;
; Timer 1 of the 80186 counts once every 4 clocks. An instruction is done 1000 times with
; interrupts off, so the clocks for one are exact to about a hundredth.

        cpu     186
        org     100h

TIMER0      equ 0FF50h                  ; counts 65217 times a second
T1_COUNT    equ 0FF58h
T1_MAX_A    equ 0FF5Ah
T1_CONTROL  equ 0FF5Eh
SCREEN      equ 0B800h
VECTOR      equ 65h                     ; an interrupt that nobody uses
FLAGS       equ 8191                    ; for the sieve
SORTED      equ 256
BYTES       equ 4096                    ; for the CRC
DIGITS      equ 100                     ; of e
TERMS       equ 75

%macro  outw 2
        mov     dx,%1
        mov     ax,%2
        out     dx,ax
%endmacro

start:  cld
        mov     ax,0002h                ; Set Screen Mode: 320 x 200 in 16 colors
        int     0EFh
        push    ds
        pop     es
        mov     di,zeros
        mov     cx,1000
        xor     ax,ax
        rep     stosw
        push    byte 40h
        pop     es
        mov     dx,TIMER0+2
        in      ax,dx
        mov     [timer_top],ax
        xor     ax,ax                   ; our own interrupt, which does nothing
        mov     es,ax
        push    word [es:VECTOR*4]
        push    word [es:VECTOR*4+2]
        mov     word [es:VECTOR*4],i_iret
        mov     [es:VECTOR*4+2],cs
        mov     dx,T1_MAX_A
        in      ax,dx
        push    ax

        mov     bx,tests
.test:  call    measure
        mov     [bx+RESULT],ax
        add     bx,TEST_SIZE
        cmp     bx,tests_end
        jb      .test

        outw    T1_CONTROL,4000h        ; off, as the BIOS leaves it
        pop     ax
        mov     dx,T1_MAX_A
        out     dx,ax
        xor     ax,ax
        mov     es,ax
        pop     word [es:VECTOR*4+2]
        pop     word [es:VECTOR*4]

        mov     bx,programs
.program:
        push    ds
        pop     es
        push    bx
        call    [bx+2]                  ; its preparation
        call    now
        mov     [began],ax
        mov     bx,sp
        mov     bx,[ss:bx]
        call    [bx]                    ; gives ax = its answer
        push    ax
        call    now
        sub     ax,[began]
        mov     cx,23                   ; a count is 46/3 microseconds: to tenths of a ms
        mul     cx
        mov     cx,150
        div     cx
        pop     cx
        pop     bx
        cmp     cx,[bx+4]
        je      .right
        xor     ax,ax                   ; a wrong answer
.right: mov     [bx+RESULT],ax
        add     bx,TEST_SIZE
        cmp     bx,programs_end
        jb      .program

.show:  mov     dx,title_one
        mov     bx,tests
        mov     bp,memory
        call    table
        call    key
        je      quit
        mov     dx,title_two
        mov     bx,memory
        mov     bp,tests_end
        call    table
        mov     dx,title_programs
        call    print
        mov     bx,programs
        mov     bp,programs_end
        call    rows
        call    key
        jne     .show
quit:   mov     ax,3
        int     10h
        mov     ax,4C00h
        int     21h

; ---------------------------------------------------------------- measuring

; ax = tenths of a clock for one of the 1000 instructions of the test at bx
measure:
        mov     si,nothing              ; the same without the instructions
        call    time
        push    ax
        mov     si,[bx]
        call    time
        pop     dx
        sub     ax,dx                   ; x 4 clocks x 10 / 1000
        add     ax,12
        xor     dx,dx
        mov     cx,25
        div     cx
        ret

; ax = timer counts for calling si [bx+2] times
time:   pusha
        push    ds
        push    es
        mov     al,[bx+2]
        cbw
        mov     [left],ax
        mov     [routine],si
        cli
        outw    T1_CONTROL,4000h
        outw    T1_COUNT,0
        outw    T1_MAX_A,0
        outw    T1_CONTROL,0C001h
        push    ds
        pop     es
        xor     si,si                   ; what the instructions work with
        mov     di,copy
        mov     bx,word_even
        mov     cx,1000
        mov     ax,1234
        xor     dx,dx
        mov     bp,1
        clc
.again: call    [cs:routine]
        dec     word [cs:left]
        jnz     .again
        mov     dx,T1_COUNT
        in      ax,dx
        sti
        pop     es
        pop     ds
        mov     [counts],ax
        popa
        mov     ax,[counts]
        ret

; ax = counts of timer 0, modulo 65536
now:    push    dx
        push    es
        push    byte 40h
        pop     es
.again: mov     dx,TIMER0
        push    word [es:6Ch]
        in      ax,dx
        pop     dx
        times 4 nop                     ; if it has just started again, its interrupt comes now
        cmp     dx,[es:6Ch]             ; an interrupt in between
        jne     .again
        push    ax
        mov     ax,dx
        mul     word [timer_top]
        pop     dx
        add     ax,dx
        pop     es
        pop     dx
nothing:
        ret

; ---------------------------------------------------------------- 100 of each instruction

%macro  hundred 2+                      ; name, instruction
        align   2
%1:
%rep 100
        %2
%endrep
        ret
%endmacro

        hundred i_nop, nop
        hundred i_move, mov si,ax
        hundred i_constant, mov si,1234
        hundred i_load, mov si,[bx]
        hundred i_load_odd, mov si,[bx+1]
        hundred i_store, mov [bx],si
        hundred i_add, add si,ax
        hundred i_add_memory, add si,[bx]
        hundred i_inc_memory, inc word [bx]
        hundred i_shift, shl si,1
        hundred i_shift_8, shl si,8
        hundred i_mul, mul bp
        hundred i_imul, imul bp
        hundred i_div, div bp           ; dx:ax = 1234, bp = 1: stays as it is
        hundred i_idiv, idiv bp
        hundred i_call, call nothing
        hundred i_jump, jmp short $+2
        hundred i_taken, jnc $+2
        hundred i_not_taken, jc $+2
        hundred i_loop, loop $+2
        hundred i_int, int VECTOR
        align   2
i_push: times 100 db 50h,58h            ; push ax, pop ax
        ret
        align   2
i_iret: iret

; ---------------------------------------------------------------- 1000 words

m_copy_odd:
        inc     si
        inc     di
m_copy: rep     movsw
        ret
m_fill: rep     stosw
        ret
m_load: rep     lodsw
        ret
m_find: mov     di,zeros
        repne   scasw
        ret
m_compare:
        mov     si,zeros
        mov     di,si
        repe    cmpsw
        ret
m_rom:  push    word 0F000h
        pop     ds
        rep     lodsw
        ret
m_to_screen:
        call    to_screen
        rep     movsw
        ret
m_fill_screen:
        call    to_screen
        rep     stosw
        ret
m_from_screen:
        push    word SCREEN
        pop     ds
        rep     movsw
        ret
m_scroll:
        call    to_screen
        push    es
        pop     ds
        mov     si,160
        rep     movsw
        ret
to_screen:
        push    word SCREEN
        pop     es
        xor     di,di
        ret

; ---------------------------------------------------------------- small programs

p_nothing:
        ret

; The sieve that BYTE magazine used: the odd primes up to 16383. There are 1899.
p_sieve:
        mov     di,work
        mov     cx,FLAGS
        mov     al,1
        rep     stosb
        xor     ax,ax                   ; how many
        xor     si,si
.next:  cmp     byte [work+si],0
        je      .no
        inc     ax
        mov     bx,si                   ; the prime
        add     bx,bx
        add     bx,3
        lea     di,[si+bx]
.cross: cmp     di,FLAGS
        jae     .no
        mov     byte [work+di],0
        add     di,bx
        jmp     short .cross
.no:    inc     si
        cmp     si,FLAGS
        jb      .next
        ret

mix:    mov     di,work                 ; numbers that look random
        mov     cx,BYTES/2
        mov     ax,1
.next:  imul    ax,ax,25173
        add     ax,13849
        stosw
        loop    .next
        ret

p_sort: mov     bx,work+2               ; insertion sort
.next:  mov     ax,[bx]
        mov     di,bx
.move:  mov     dx,[di-2]
        cmp     dx,ax
        jbe     .place
        mov     [di],dx
        dec     di
        dec     di
        cmp     di,work
        ja      .move
.place: mov     [di],ax
        inc     bx
        inc     bx
        cmp     bx,work+2*SORTED
        jb      .next
        mov     si,work                 ; is it in order?
        mov     cx,SORTED-1
.check: lodsw
        cmp     ax,[si]
        ja      .wrong
        loop    .check
        mov     ax,1
        ret
.wrong: xor     ax,ax
        ret

p_crc:  mov     si,work                 ; CRC-16-CCITT, bit by bit
        mov     dx,BYTES
        mov     bx,0FFFFh
.byte:  lodsb
        xor     bh,al
        mov     cx,8
.bit:   shl     bx,1
        jnc     .zero
        xor     bx,1021h
.zero:  loop    .bit
        dec     dx
        jnz     .byte
        mov     ax,bx
        ret

p_e:    mov     di,work                 ; 100 decimals of e: a multiplication and a division
        mov     cx,TERMS+1              ; for each term and digit
        mov     ax,1
        rep     stosw
        xor     bp,bp                   ; a sum over the digits
        mov     si,DIGITS
.digit: mov     bx,TERMS                ; the term with 1/bx!
        mov     di,work+2*TERMS
        xor     cx,cx
.term:  mov     ax,10
        mul     word [di]
        add     ax,cx
        div     bx
        mov     [di],dx
        mov     cx,ax
        dec     di
        dec     di
        dec     bx
        cmp     bx,1
        ja      .term
        imul    bp,bp,31
        add     bp,cx
        dec     si
        jnz     .digit
        mov     ax,bp
        ret

; ---------------------------------------------------------------- showing

; dx = title, bx = first row, bp = behind the last one
table:  push    dx
        mov     ax,3
        int     10h
        pop     dx
        call    print
rows:   lea     si,[bx+NAME]
        mov     cx,RESULT-NAME-8
        call    text
        mov     ax,[bx+RESULT]
        call    number
        lea     si,[bx+RESULT-8]        ; Intel's number
        mov     al,' '
        call    char
        mov     cx,8
        call    text
        mov     dx,line_end
        call    print
        add     bx,TEST_SIZE
        cmp     bx,bp
        jb      rows
        ret

text:   lodsb
        call    char
        loop    text
        ret

; ax tenths, in 8 columns
number: pusha
        mov     bx,10
        mov     cx,1
        xor     dx,dx
        div     bx
        push    dx
.digit: xor     dx,dx
        div     bx
        push    dx
        inc     cx
        test    ax,ax
        jnz     .digit
        mov     si,7
        sub     si,cx
.space: mov     al,' '
        call    char
        dec     si
        jnz     .space
.out:   cmp     cx,1
        jne     .no_dot
        mov     al,'.'
        call    char
.no_dot:
        pop     ax
        add     al,'0'
        call    char
        loop    .out
        popa
        ret

key:    mov     dx,keys                 ; gives "equal" for Esc
        call    print
        xor     ah,ah
        int     16h
        cmp     al,27
        ret

char:   push    dx
        mov     dl,al
        mov     ah,2
        int     21h
        pop     dx
        ret

print:  mov     ah,9
        int     21h
        ret

title_one       db 'Clocks for one instruction    here Intel',13,10,'$'
title_two       db 'Clocks for each word          here Intel',13,10,'$'
title_programs  db 13,10,'Small programs                  ms',13,10,'$'
line_end        db 13,10,'$'
keys            db 'Any key: the other table. Esc: end$'

%macro  pad 2                           ; text, width
%%text  db      %1
        times   %2-($-%%text) db ' '
%endmacro
%macro  entry 4                         ; routine, how often, name, Intel's clocks
        dw      %1
        db      %2,0,0,0
        pad     %3,26
        pad     %4,8
        dw      0
%endmacro
NAME        equ 6
RESULT      equ 40
TEST_SIZE   equ 42

        align   2
tests:  entry   i_nop,10,       'NOP',                  '3'
        entry   i_move,10,      'MOV register,register','2'
        entry   i_constant,10,  'MOV register,constant','4'
        entry   i_load,10,      'MOV register,memory',  '9'
        entry   i_load_odd,10,  '  odd address',        '13'
        entry   i_store,10,     'MOV memory,register',  '12'
        entry   i_add,10,       'ADD register,register','3'
        entry   i_add_memory,10,'ADD register,memory',  '10'
        entry   i_inc_memory,10,'INC memory',           '15'
        entry   i_shift,10,     'SHL register,1',       '2'
        entry   i_shift_8,10,   'SHL register,8',       '13'
        entry   i_mul,10,       'MUL word',             '35-37'
        entry   i_imul,10,      'IMUL word',            '34-37'
        entry   i_div,10,       'DIV word',             '38'
        entry   i_idiv,10,      'IDIV word',            '53-61'
        entry   i_push,10,      'PUSH and POP',         '20'
        entry   i_call,10,      'CALL and RET',         '31'
        entry   i_int,10,       'INT and IRET',         '75'
        entry   i_jump,10,      'JMP',                  '14'
        entry   i_taken,10,     'JNC, jumps',           '13'
        entry   i_not_taken,10, 'JC, does not jump',    '4'
        entry   i_loop,10,      'LOOP',                 '16'
memory: entry   m_copy,1,       'REP MOVSW',            '8'
        entry   m_copy_odd,1,   '  odd addresses',      '16'
        entry   m_fill,1,       'REP STOSW',            '9'
        entry   m_load,1,       'REP LODSW',            '11'
        entry   m_find,1,       'REPNE SCASW',          '15'
        entry   m_compare,1,    'REPE CMPSW',           '22'
        entry   m_rom,1,        'REP LODSW from the ROM','11'
        entry   m_to_screen,1,  'REP MOVSW to the screen','8'
        entry   m_from_screen,1,'  from the screen',    '8'
        entry   m_scroll,1,     '  inside the screen',  '8'
        entry   m_fill_screen,1,'REP STOSW to the screen','9'
tests_end:

%macro  program 4                       ; routine, preparation, the right answer, name
        dw      %1,%2,%3
        pad     %4,34
        dw      0
%endmacro
programs:
        program p_sieve,p_nothing,1899, 'Sieve, 1899 primes'
        program p_sort,mix,1,           'Sort 256 numbers'
        program p_crc,mix,CRC,          'CRC of 4096 bytes'
        program p_e,p_nothing,E_SUM,    '100 decimals of e'
programs_end:
CRC         equ 2F07h                   ; worked out on another computer
E_SUM       equ 25999

        align   2
end:                                    ; what follows is not part of the file

        absolute end
timer_top   resw 1
began       resw 1
left        resw 1
routine     resw 1
counts      resw 1
word_even   resw 2
zeros       equ work
copy        resw 1002
work        resb FLAGS+1
