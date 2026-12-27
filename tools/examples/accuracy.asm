; Mindset accuracy test: does this machine, or emulator, behave exactly like a Mindset?
; accuracy.py writes this program ready to run, from DOS or as a cartridge.
; Build:  yasm -f bin accuracy.asm -o accuracy.com      (nasm works too)
;
; Every test is a routine that checks values with IS and NEAR. The first check that fails ends the
; test, and its number is the error code. docs/accuracy-test.md explains every test and code.
;
; SAFETY: DMA channel 0 and timer 2 refresh the memory. This program only reads them. Interrupts are
; never off for longer than the 500 microseconds that the Developer's Guide allows, and the
; refresh interrupt is never masked.

        cpu     186
        org     100h

EOI         equ 0FF22h                  ; the 80186's own registers
POLL        equ 0FF24h
POLL_STATUS equ 0FF26h
MASK        equ 0FF28h
PRIORITY    equ 0FF2Ah
IN_SERVICE  equ 0FF2Ch
REQUEST     equ 0FF2Eh
INT_STATUS  equ 0FF30h
TIMER_INT   equ 0FF32h
DMA1_INT    equ 0FF36h
T0_COUNT    equ 0FF50h
T1_COUNT    equ 0FF58h
T1_MAX_A    equ 0FF5Ah
T1_MAX_B    equ 0FF5Ch
T1_CONTROL  equ 0FF5Eh
T2_MAX      equ 0FF62h
REFRESH     equ 0FFC8h                  ; transfers that are left on DMA channel 0
DMA1        equ 0FFD0h                  ; source, destination (2 words each), count, control
RELOCATION  equ 0FFFEh

ROW         equ 16                      ; bytes in a line of the small test pictures
LINES       equ 8
PICTURE     equ ROW*LINES
TEXT_AT     equ 46                      ; column of the results

%macro  outw 2
        mov     dx,%1
        mov     ax,%2
        out     dx,ax
%endmacro
%macro  inw 1
        mov     dx,%1
        in      ax,dx
%endmacro
%macro  gfx 1                           ; a call of the graphics BIOS
        mov     ah,%1
        int     0EFh
%endmacro
%macro  is 2                            ; found, expected
        push    word %1
        push    word %2
        call    check
%endmacro
%macro  near_to 3                       ; found, expected, how far off it may be
        push    word %1
        push    word %2
        push    word %3
        call    check_near
%endmacro
%macro  code 1                          ; the next check has this error code
        mov     byte [step],(%1)-1
%endmacro
%macro  hook 2                          ; interrupt, handler
        mov     bx,(%1)*4
        mov     ax,%2
        call    set_vector
%endmacro
%macro  test_ 2
        dw      %1
        db      %2,0
%endmacro

start:  cld
        mov     sp,stack_end
        push    cs
        pop     ds
        push    cs
        pop     es
        mov     di,bss                  ; clear the variables
        mov     cx,(bss_end-bss)/2
        xor     ax,ax
        rep     stosw
        call    save_state
menu:   call    text_screen
        mov     dx,menu_text
        call    print
        call    totals
.key:   mov     ah,0
        int     16h
        cmp     al,27
        je      quit
        or      al,20h
        cmp     al,'a'
        je      all
        cmp     al,'s'
        je      summary
        sub     al,'1'|20h
        cmp     al,4
        jae     .key
        mov     [page],al
        call    run_page
        call    wait_key
        jmp     menu
quit:   mov     ax,3
        int     10h
        mov     ax,4C00h
        int     21h

all:    mov     byte [page],0
.next:  call    run_page
        inc     byte [page]
        cmp     byte [page],4
        jb      .next
summary:
        call    text_screen
        mov     dx,summary_text
        call    print
        mov     byte [page],0
.page:  call    page_code
        inc     byte [page]
        cmp     byte [page],4
        jb      .page
        call    totals
        call    wait_key
        jmp     menu

; ---------------------------------------------------------------- running the tests

; Pages 1 and 2 write each line as they go. The others need the screen, and show their lines at the end.
run_page:
        call    page_start
        mov     dx,running_text
        cmp     byte [page],2
        jb      .next
        call    print
.next:  cmp     word [bx],0
        je      .end
        push    bx
        push    bp
        cmp     byte [page],2
        jae     .quiet
        call    name
.quiet: call    run_test
        cmp     byte [page],2
        jae     .shown
        call    result
.shown: pop     bp
        pop     bx
        call    next_test
        jmp     .next
.end:   cmp     byte [page],2
        jb      .done
        call    page_start
.show:  cmp     word [bx],0
        je      .done
        push    bx
        push    bp
        call    name
        call    result
        pop     bp
        pop     bx
        call    next_test
        jmp     .show
.done:  ret

; A new screen with the title of the page. Gives bx = its first test, bp = its first result.
page_start:
        call    text_screen
        mov     bl,[page]
        xor     bh,bh
        shl     bx,2
        push    bx
        mov     dx,[titles+bx]
        call    print
        pop     bx
        mov     bp,[titles+bx+2]
        shr     bx,1
        mov     bx,[pages+bx]
        ret

; the next test: bx = its entry, bp = its result
next_test:
        inc     bx
        inc     bx
.skip:  inc     bx
        cmp     byte [bx-1],0
        jne     .skip
        add     bp,RESULT
        ret

; Results: kind (0 not run, 1 passed, 2 failed, 3 measured), error code, found, expected
RESULT  equ 6

run_test:
        mov     [bp_now],bp
        mov     [entry],bx
        xor     ax,ax
        mov     [step],al
        mov     [found],ax
        mov     [expected],ax
        mov     byte [kind],1
        call    quiet
        mov     [test_sp],sp
        call    [bx]
test_over:                              ; checks that fail come here
        mov     sp,[cs:test_sp]
        push    cs
        pop     ds
        push    cs
        pop     es
        cld
        call    put_back
        mov     bp,[bp_now]
        mov     al,[kind]
        mov     ah,[step]
        mov     [bp],ax
        mov     ax,[found]
        mov     [bp+2],ax
        mov     ax,[expected]
        mov     [bp+4],ax
        ret

check:  push    bp
        mov     bp,sp
        push    ax
        inc     byte [cs:step]
        mov     ax,[bp+6]
        cmp     ax,[bp+4]
        jne     failed
        pop     ax
        pop     bp
        ret     4
failed: mov     [cs:found],ax
        mov     ax,[bp+4]
        mov     [cs:expected],ax
        mov     byte [cs:kind],2
        jmp     test_over

check_near:
        push    bp
        mov     bp,sp
        push    ax
        inc     byte [cs:step]
        mov     ax,[bp+8]
        sub     ax,[bp+6]
        jns     .size
        neg     ax
.size:  cmp     ax,[bp+4]
        ja      .far
        pop     ax
        pop     bp
        ret     6
.far:   mov     ax,[bp+6]
        mov     [bp+4],ax
        mov     ax,[bp+8]
        jmp     failed

measured:                               ; ax = the value
        mov     [cs:found],ax
        mov     byte [cs:kind],3
        jmp     test_over

; Wait until the refresh interrupt has just been: it comes once a second.
quiet:  push    ax
        push    dx
        mov     dx,REFRESH
.wait:  in      ax,dx
        cmp     ax,6000                 ; 90 ms
        jb      .wait
        pop     dx
        pop     ax
        ret

; ---------------------------------------------------------------- the state of the machine

state_ports dw  MASK, PRIORITY, TIMER_INT, DMA1_INT, RELOCATION
STATE       equ ($-state_ports)/2

save_state:
        push    ds
        push    byte 0
        pop     ds
        xor     si,si
        mov     di,vectors
        mov     cx,40h
        rep     movsw
        pop     ds
        mov     si,state_ports
        mov     cx,STATE
.next:  lodsw
        mov     dx,ax
        in      ax,dx
        stosw
        loop    .next
        ret

put_back:
        call    quiet
        cli
        outw    T1_CONTROL,4000h        ; timer 1 and DMA channel 1 off
        outw    DMA1+10,4
        outw    T1_MAX_A,1              ; as the BIOS leaves it
        mov     dx,REQUEST              ; no DMA interrupt left waiting
        in      ax,dx
        and     al,0F7h
        out     dx,ax
        outw    IN_SERVICE,0
        mov     si,vectors
        push    es
        push    byte 0
        pop     es
        xor     di,di
        mov     cx,40h
        rep     movsw
        pop     es
        mov     bx,state_ports
        mov     cx,STATE
.next:  mov     dx,[bx]
        inc     bx
        inc     bx
        lodsw
        out     dx,ax
        loop    .next
        sti
        ret

set_vector:                             ; bx = 4 * number, ax = handler
        push    es
        push    byte 0
        pop     es
        cli
        mov     [es:bx],ax
        mov     [es:bx+2],cs
        sti
        pop     es
        ret

; ---------------------------------------------------------------- page 1: processor

; Run the code at si. [traps] = whether it was stopped by a handler that is TRAPPED.
try:    mov     word [traps],0
        mov     word [resume],.back
        mov     [resume_sp],sp
        call    si
.back:  cld
        ret

trapped:
        pop     word [cs:trap_ip]
        add     sp,4
        inc     word [cs:traps]
        mov     sp,[cs:resume_sp]
        sti
        jmp     word [cs:resume]

t_opcodes:
        hook    6,trapped
        mov     bx,bad_opcodes
        mov     cx,9
.next:  push    cx
        mov     ax,[bx]
        mov     [spare],ax
        mov     word [spare+2],9090h
        mov     word [spare+4],0C390h   ; nop, ret
        push    bx
        mov     si,spare
        call    try
        pop     bx
        is      [traps],1
        inc     bx
        inc     bx
        pop     cx
        loop    .next
        ret
bad_opcodes db  0Fh,90h, 63h,0C0h, 64h,90h, 65h,90h, 66h,90h, 67h,90h, 0F1h,90h, 0FEh,0F8h, 0FFh,0F8h

t_bound:
        hook    5,trapped
        mov     di,.cases
.next:  mov     ax,[di]
        mov     [spare],ax
        mov     si,.try
        call    try
        is      [traps],[di+2]
        add     di,4
        cmp     di,.end
        jb      .next
        ret
.try:   mov     ax,[spare]
        bound   ax,[.limits]
        ret
.limits dw      -5,10
.cases  dw      -5,0, 10,0, 0,0, -6,1, 11,1, 8000h,1
.end:

t_divide:
        hook    0,trapped
        mov     si,.word
        call    try
        is      [traps],0               ; 1: -32768 is allowed
        is      [spare],8000h
        mov     si,.byte
        call    try
        is      [traps],0               ; 3: so is -128
        is      [spare],0080h
        mov     si,.zero
        call    try
        is      [traps],1               ; 5
        mov     si,.large
        call    try
        is      [traps],1
        mov     si,.plus
        call    try
        is      [traps],1               ; 7: +32768 is not
        mov     si,.minus
        call    try
        is      [traps],1               ; 8: neither is -32769
        ret
.word:  mov     ax,8000h
        mov     dx,0FFFFh
        mov     cx,1
        idiv    cx
        mov     [spare],ax
        ret
.byte:  mov     ax,0FF80h
        mov     cl,1
        idiv    cl
        mov     ah,0
        mov     [spare],ax
        ret
.zero:  mov     ax,1
        xor     dx,dx
        xor     cx,cx
        div     cx
        ret
.large: xor     ax,ax
        mov     dx,1
        mov     cx,1
        div     cx
        ret
.plus:  mov     ax,8000h
        xor     dx,dx
        mov     cx,1
        idiv    cx
        ret
.minus: mov     ax,7FFFh
        mov     dx,0FFFFh
        mov     cx,1
        idiv    cx
        ret

t_shifts:
        mov     ax,8421h
        mov     cl,32
        shl     ax,cl
        is      ax,8421h                ; 1: 32 is 0
        stc
        mov     cl,64
        shr     ax,cl
        sbb     bx,bx
        is      bx,-1                   ; 2: and leaves the carry alone
        mov     cl,33
        shl     ax,cl
        is      ax,0842h                ; 3: 33 is 1
        mov     cl,255
        mov     ax,8000h
        sar     ax,cl
        is      ax,0FFFFh
        mov     ax,8001h
        db      0C1h,0E8h,33            ; shr ax,33
        is      ax,4000h                ; 5: the same for a number in the instruction
        mov     ax,8001h
        mov     cl,20h+17
        rol     ax,cl
        is      ax,3
        mov     ax,8001h
        mov     cl,20h+17
        shr     ax,cl
        is      ax,0                    ; 7: 17, not 1
        ret

; [es:FFFF] and [es:10000] are the bytes before and at EDGE, a paragraph address
t_edge: mov     ax,edge+15
        shr     ax,4
        mov     cx,cs
        add     ax,cx
        sub     ax,1000h
        mov     es,ax
        mov     di,edge+15
        and     di,0FFF0h
        mov     word [di-1],0
        cli
        mov     bl,[es:0]
        mov     word [es:0FFFFh],1234h
        mov     [es:0],bl               ; whatever happened, put back what was there
        sti
        is      [di-1],1234h            ; 1: the second byte goes behind the segment
        mov     word [di-1],0
        mov     bp,sp
        mov     cx,ss
        cli
        mov     bl,[es:0]
        mov     ax,es
        mov     ss,ax
        mov     sp,1
        push    word 5678h
        mov     ax,sp
        mov     ss,cx
        mov     sp,bp
        mov     [es:0],bl
        sti
        is      ax,0FFFFh
        is      [di-1],5678h            ; 3: PUSH with SP = 1 does the same
        ret

t_pusha:
        mov     bp,sp
        mov     [spare+20],bp
        mov     ax,1
        mov     cx,2
        mov     dx,3
        mov     bx,4
        mov     bp,5
        mov     si,6
        mov     di,7
        pusha
        mov     bp,sp
        is      [bp],7
        is      [bp+2],6
        is      [bp+4],5
        is      [bp+6],[spare+20]       ; 4: SP as it was before
        is      [bp+8],4
        is      [bp+10],3
        is      [bp+12],2
        is      [bp+14],1
        mov     word [bp+6],0           ; POPA ignores this
        mov     word [bp+14],99h
        popa
        mov     bx,sp                   ; (PUSH SP is a test of its own)
        is      bx,[spare+20]           ; 9
        is      ax,99h
        is      di,7
        is      bp,5
        ret

t_enter:
        mov     [spare+20],sp
        mov     bp,old_frame+8
        mov     word [old_frame+6],1111h
        mov     word [old_frame+4],2222h
        enter   6,0
        mov     ax,sp
        mov     bx,bp
        mov     cx,[bp]
        leave
        mov     dx,[spare+20]
        sub     dx,ax
        is      dx,8                    ; 1: old BP and 6 bytes
        mov     dx,[spare+20]
        sub     dx,bx
        is      dx,2
        is      cx,old_frame+8
        mov     ax,sp
        is      ax,[spare+20]
        is      bp,old_frame+8
        enter   4,3
        mov     ax,sp
        mov     bx,bp
        mov     cx,[bp-2]
        mov     si,[bp-4]
        mov     di,[bp-6]
        leave
        mov     dx,[spare+20]
        sub     dx,ax
        is      dx,12                   ; 6: old BP, two pointers, new pointer, 4 bytes
        is      cx,1111h
        is      si,2222h
        is      di,bx
        mov     dx,[spare+20]
        sub     dx,bx
        is      dx,2                    ; 10
        ret

t_immediate:
        push    byte -2
        pop     ax
        is      ax,0FFFEh
        push    word 1234h
        pop     ax
        is      ax,1234h
        mov     bx,1000
        imul    ax,bx,-3
        is      ax,-3000
        is      bx,1000
        imul    cx,bx,1234
        is      cx,(1234*1000)&0FFFFh
        ret

t_block_io:
        push    es
        inw     T2_MAX                  ; registers that can be read safely
        mov     bx,ax
        mov     di,spare
        mov     word [di+4],0
        mov     cx,2
        mov     dx,T2_MAX
        rep     insw
        is      [spare],bx
        is      [spare+2],bx
        is      [spare+4],0
        is      di,spare+4
        is      dx,T2_MAX
        is      cx,0
        mov     word [spare],1357h      ; OUTS with another segment: timer 1 is stopped
        mov     word [spare+2],2468h
        mov     si,spare
        mov     cx,2
        mov     dx,T1_MAX_B
        push    ds
        push    byte 0
        pop     ds
        db      0F3h,26h,6Fh            ; rep es: outsw
        pop     ds
        in      ax,dx
        is      ax,2468h                ; 7
        is      si,spare+4
        pop     es
        ret

t_escape:
        hook    7,trapped
        mov     si,.plain
        call    try
        is      [traps],0               ; 1: without the bit nothing happens
        mov     dx,RELOCATION
        in      ax,dx
        or      ah,80h
        out     dx,ax
        mov     si,.plain
        call    try
        is      [traps],1
        is      [trap_ip],.plain        ; 3: the address of the instruction
        mov     si,.prefix
        call    try
        is      [traps],1
        is      [trap_ip],.prefix       ; 5: or of its prefix
        ret
.plain: db      0DBh,0E3h
        ret
.prefix:
        db      26h,0D8h,06h
        dw      spare
        ret

t_step: hook    1,.handler
        mov     word [traps],0
        pushf
        pop     ax
        or      ax,0100h
        push    ax
        push    cs
        push    word .first
        xor     cx,cx
        iret
.first: inc     cx
.second:
        inc     cx
        is      cx,2
        is      [traps],1               ; 2: exactly one, as the handler clears the flag
        is      [trap_ip],.second
        is      [spare],0               ; 4: no trap flag, no interrupts inside
        is      [spare+2],0100h
        ret
.handler:
        push    bp
        mov     bp,sp
        push    ax
        pushf
        pop     ax
        and     ax,0300h
        mov     [cs:spare],ax
        inc     word [cs:traps]
        mov     ax,[bp+2]
        mov     [cs:trap_ip],ax
        mov     ax,[bp+6]
        and     ax,0100h
        mov     [cs:spare+2],ax
        and     word [bp+6],0FEFFh
        pop     ax
        pop     bp
        iret

t_software:
        hook    3,.break
        hook    4,.overflow
        mov     word [spare],0
        mov     si,.three
        call    try
        is      [traps],1
        is      [trap_ip],.three+1
        mov     si,.none
        call    try
        is      [traps],0               ; 3: INTO without an overflow
        mov     si,.over
        call    try
        is      [traps],1
        is      [trap_ip],.after
        is      [spare],0403h           ; 6: number 3 first, then number 4
        ret
.break: mov     byte [cs:spare],3
        jmp     trapped
.overflow:
        mov     byte [cs:spare+1],4
        jmp     trapped
.three: int3
        ret
.none:  xor     ax,ax
        into
        ret
.over:  mov     al,7Fh
        inc     al
        into
.after: ret

; Each row: the instruction, carry before, ax, bx, result, flags
FLAGS   equ 08D5h                       ; overflow, sign, zero, half carry, parity, carry
t_flags:
        mov     si,flag_table
.next:  mov     ax,[si]
        mov     [spare],ax
        mov     byte [spare+2],0C3h
        push    si
        mov     bx,[si+6]
        mov     cx,[si+2]
        mov     ax,[si+4]
        shr     cx,1                    ; the carry before
        call    spare
        pushf
        pop     dx
        and     dx,FLAGS
        pop     si
        is      ax,[si+8]
        dec     byte [step]             ; the code is the number of the row
        is      dx,[si+10]
        add     si,12
        cmp     si,flag_table_end
        jb      .next
        ret

flag_table:
        dw 0D801h,0,07FFFh,00001h,08000h,00894h   ; 1: add ax
        dw 0D801h,1,0FFFFh,00001h,00000h,00055h   ; 2: add ax
        dw 0D811h,1,0FFFFh,00000h,00000h,00055h   ; 3: adc ax
        dw 0D811h,1,07FFFh,08000h,00000h,00055h   ; 4: adc ax
        dw 0D829h,0,08000h,00001h,07FFFh,00814h   ; 5: sub ax
        dw 0D829h,0,00000h,00001h,0FFFFh,00095h   ; 6: sub ax
        dw 0D819h,1,01000h,00FFFh,00000h,00054h   ; 7: sbb ax
        dw 0D819h,1,00000h,0FFFFh,00000h,00055h   ; 8: sbb ax
        dw 0D839h,0,01234h,01235h,01234h,00095h   ; 9: cmp ax
        dw 0C0FFh,1,07FFFh,00000h,08000h,00895h   ; 10: inc ax
        dw 0C0FFh,0,0FFFFh,00000h,00000h,00054h   ; 11: inc ax
        dw 0C8FFh,1,08000h,00000h,07FFFh,00815h   ; 12: dec ax
        dw 0D8F7h,0,08000h,00000h,08000h,00885h   ; 13: neg ax
        dw 0D8F7h,1,00000h,00000h,00000h,00044h   ; 14: neg ax
        dw 0D800h,0,00088h,00088h,00010h,00811h   ; 15: add al
        dw 0D828h,1,0000Fh,000F0h,0001Fh,00001h   ; 16: sub al
        dw 0D818h,1,00080h,0007Fh,00000h,00854h   ; 17: sbb al
        dw 0D8F6h,0,00001h,00000h,000FFh,00095h   ; 18: neg al
flag_table_end:

; Adding and subtracting in decimal for every pair of numbers: the definition is the check.
t_decimal:
        xor     cx,cx                   ; ch = a, cl = b, 0 to 99
.pair:  mov     al,ch
        call    packed
        mov     bh,al
        mov     al,cl
        call    packed
        mov     bl,al
        mov     al,bh
        add     al,bl
        daa
        sbb     dl,dl
        mov     bp,ax                   ; found, with the carry in dl
        mov     al,ch
        add     al,cl
        xor     dh,dh
        cmp     al,100
        jb      .sum
        sub     al,100
        mov     dh,-1
.sum:   call    packed
        mov     ah,dh
        xchg    ax,bp
        mov     ah,dl
        code    1
        is      ax,bp
        mov     al,bh
        sub     al,bl
        das
        sbb     dl,dl
        mov     ah,dl
        mov     bp,ax
        mov     al,ch
        xor     ah,ah
        sub     al,cl
        jae     .diff
        add     al,100
        dec     ah
.diff:  call    packed
        code    2
        is      bp,ax
        inc     cl
        cmp     cl,100
        jb      .pair
        xor     cl,cl
        inc     ch
        cmp     ch,100
        jb      .pair

        xor     cx,cx                   ; AAM and AAD for every number
.each:  mov     al,cl
        aam
        mov     bx,ax
        mov     al,cl
        xor     ah,ah
        mov     dl,10
        div     dl
        xchg    al,ah
        code    3
        is      bx,ax
        mov     ax,bx
        aad
        code    4
        is      ax,cx
        inc     cl
        jnz     .each

        xor     cx,cx                   ; AAA and AAS for all digits
.digit: mov     al,ch
        xor     ah,ah
        add     al,cl
        aaa
        mov     bx,ax
        mov     al,ch
        add     al,cl
        aam
        code    5
        is      bx,ax
        mov     ax,0100h
        mov     al,ch
        sub     al,cl
        aas
        mov     bx,ax
        mov     al,ch
        add     al,10
        sub     al,cl
        aam                             ; 10 + a - b
        code    6
        is      bx,ax
        inc     cl
        cmp     cl,10
        jb      .digit
        xor     cl,cl
        inc     ch
        cmp     ch,10
        jb      .digit
        ret

packed: push    bx                      ; al = 0 to 99, as two digits. Keeps ah.
        push    ax
        aam
        shl     ah,4
        or      al,ah
        mov     bl,al
        pop     ax
        mov     al,bl
        pop     bx
        ret

t_multiply:
        mov     ax,0FFFFh
        mov     bx,ax
        mul     bx
        sbb     cx,cx
        is      ax,1
        is      dx,0FFFEh
        is      cx,-1                   ; 3: carry: the high half is needed
        mov     ax,0FFFFh
        mov     bx,ax
        imul    bx                      ; -1 * -1
        sbb     cx,cx
        is      ax,1
        is      dx,0
        is      cx,0
        mov     ax,-7
        cwd
        mov     bx,2
        idiv    bx
        is      ax,-3                   ; 7: towards zero, and the rest has the sign of -7
        is      dx,-1
        mov     ax,7
        cwd
        mov     bx,-2
        idiv    bx
        is      ax,-3
        is      dx,1
        mov     ax,1000
        mov     bl,7
        div     bl
        is      ax,6*256+142             ; 1000 = 142 * 7 + 6
        ret

t_strings:
        mov     si,spare
        mov     di,spare+20
        mov     word [di],7777h
        xor     cx,cx
        rep     movsw
        is      si,spare                ; 1: CX = 0 does nothing
        is      [spare+20],7777h
        mov     si,.one
        mov     di,.two
        mov     cx,8
        repe    cmpsb
        is      cx,4                    ; 3: stops after the first difference
        is      si,.one+4
        is      di,.two+4
        mov     al,'E'
        mov     di,.one+7
        mov     cx,8
        std
        repne   scasb
        cld
        is      cx,4                    ; 6: backwards
        is      di,.one+3
        call    interrupted             ; a copy that is interrupted all the time
        db      0F3h,0A4h,90h           ; rep movsb
        mov     bx,ax
        is      cx,0                    ; 8
        mov     cx,1000
        mov     si,copy_from
        mov     di,copy_to
        repe    cmpsb
        is      cx,0
        is      bx,0                    ; 10: it returned to the instruction
        ret
.one    db      'ABCDEFGH'
.two    db      'ABCxEFGH'

; Copy 1000 bytes with the three bytes after the call, while timer 1 interrupts.
; ax = where in the instruction an interrupt returned to (0 to 2), or -1
interrupted:
        pop     bx
        mov     ax,[bx]
        mov     [.do],ax
        mov     al,[bx+2]
        mov     [.do+2],al
        add     bx,3
        push    bx
        mov     word [trap_ip],-1
        mov     di,copy_from
        mov     cx,500
        mov     ax,4321h
.fill:  stosw
        add     ax,1357h
        loop    .fill
        mov     di,copy_to
        mov     cx,500
        xor     ax,ax
        rep     stosw
        hook    12h,.handler
        outw    T1_COUNT,0
        outw    T1_MAX_A,97
        outw    T1_CONTROL,0E001h
        mov     si,copy_from
        mov     di,copy_to
        mov     cx,1000
        jmp     short .do
.do:    nop
        nop
        nop
        mov     dx,T1_CONTROL
        mov     ax,4000h
        out     dx,ax
        mov     ax,[trap_ip]
        ret
.handler:
        push    bp
        mov     bp,sp
        push    ax
        push    dx
        mov     ax,[bp+2]
        sub     ax,.do
        cmp     ax,3
        jae     .no
        cmp     si,copy_from            ; not before the first byte: that proves nothing
        je      .no
        mov     [cs:trap_ip],ax
.no:    outw    EOI,8000h
        pop     dx
        pop     ax
        pop     bp
        iret

m_divide:                               ; where a division error returns to
        hook    0,trapped
        mov     si,.try
        call    try
        mov     ax,[trap_ip]
        sub     ax,.at
        jmp     measured
.try:   xor     cx,cx
.at:    div     cx
        ret

m_opcode:                               ; and an instruction that does not exist
        hook    6,trapped
        mov     word [spare],0C063h
        mov     word [spare+2],9090h
        mov     word [spare+4],0C390h
        mov     si,spare
        call    try
        mov     ax,[trap_ip]
        sub     ax,spare
        jmp     measured

m_push_sp:
        mov     bx,sp
        push    sp
        pop     ax
        sub     ax,bx
        jmp     measured

m_flags:                                ; the flags that MUL leaves undefined
        mov     ax,0
        push    ax
        popf
        mov     ax,1234h
        mov     bx,5
        mul     bx
        pushf
        pop     ax
        sti
        and     ax,00D4h
        jmp     measured

m_prefixes:
        call    interrupted
        db      0F3h,26h,0A4h           ; rep es: movsb
        jmp     measured

m_queue:                                ; how many bytes are fetched before they are needed
        mov     di,.changed
        mov     cx,12
        mov     al,42h                  ; inc dx
        rep     stosb
        mov     di,.changed
        mov     cx,12
        mov     al,90h                  ; nop
        xor     dx,dx
        cli
        jmp     short .go
        align   2
.go:    rep     stosb
.changed:
        times 12 nop
        sti
        mov     ax,dx
        jmp     measured

; ---------------------------------------------------------------- page 2: timers, interrupts, DMA

; Start timer 1: ax = control, bx = maximum A, cx = count
start_timer:
        push    ax
        outw    T1_CONTROL,4000h
        outw    T1_COUNT,cx
        outw    T1_MAX_A,bx
        pop     ax
        mov     dx,T1_CONTROL
        out     dx,ax
        ret

; ax = how far timer 1 counts while timer 0 counts bx, which is 200 or a little more
compare_timers:
        mov     dx,T0_COUNT
.low:   in      ax,dx                   ; not where timer 0 starts again
        cmp     ax,2000
        ja      .low
        call    both_timers
        mov     si,bx
        mov     di,cx
        add     bx,200
        mov     dx,T0_COUNT
.wait:  in      ax,dx
        cmp     ax,bx
        jb      .wait
        call    both_timers
        sub     bx,si
        mov     ax,cx
        sub     ax,di
        ret

; bx = timer 0, cx = timer 1, at the same moment, just after timer 0 counted. An interrupt between
; the two would spoil the result, so they are off here, for one step of timer 0 at most (15 us).
both_timers:
        cli
        mov     dx,T0_COUNT
        in      ax,dx
        mov     bx,ax
.edge:  in      ax,dx
        cmp     ax,bx
        je      .edge
        mov     bx,ax
        mov     dx,T1_COUNT
        in      ax,dx
        mov     cx,ax
        sti
        ret

t_rate: mov     ax,0C001h
        xor     bx,bx
        xor     cx,cx
        call    start_timer
        call    compare_timers
        mov     cx,ax
        inw     T2_MAX                  ; timer 0 counts when timer 2 starts again
        mul     bx
        mov     bx,ax
        near_to cx,bx,30
        ret

t_prescale:
        mov     ax,0C009h
        xor     bx,bx
        xor     cx,cx
        call    start_timer
        call    compare_timers
        near_to ax,bx,1
        ret

t_maximum:
        mov     ax,0C001h
        mov     bx,51
        xor     cx,cx
        call    start_timer
        xor     bx,bx
        mov     cx,4000
        mov     dx,T1_COUNT
.next:  in      ax,dx
        cmp     ax,bx
        jbe     .low
        mov     bx,ax
.low:   test    cl,7                    ; not always the same rhythm
        jnz     .loop
        nop
.loop:  loop    .next
        near_to bx,48,2                 ; 1: 46 to 50, but never 51
        ret

t_once: mov     ax,0C000h
        mov     bx,20
        xor     cx,cx
        call    start_timer
        call    a_while
        inw     T1_CONTROL
        is      ax,20h                  ; 1: stopped, and "maximum count" set
        inw     T1_COUNT
        is      ax,0
        outw    T1_CONTROL,0C001h       ; runs on: the program must clear it
        call    a_while
        inw     T1_CONTROL
        is      ax,8021h                ; 3
        ret

a_while:  mov     cx,60                   ; a little while: about 1000 clocks
        loop    $
        ret

t_inhibit:
        mov     ax,0C001h
        mov     bx,1000
        xor     cx,cx
        call    start_timer
        outw    T1_CONTROL,0001h
        in      ax,dx
        and     ax,0C000h
        is      ax,8000h                ; 1: still runs, and INH reads as 0
        outw    T1_CONTROL,4001h
        in      ax,dx
        and     ax,0C000h
        is      ax,0
        outw    T1_CONTROL,8001h
        in      ax,dx
        and     ax,0C000h
        is      ax,0                    ; 3: cannot be started without INH
        ret

t_two:  outw    T1_CONTROL,4000h
        outw    T1_COUNT,0
        outw    T1_MAX_A,400
        outw    T1_MAX_B,300
        cli
        outw    T1_CONTROL,0C002h
        in      ax,dx
        mov     bx,ax                   ; at once: register A
        mov     cx,115
        loop    $                       ; 400 counts are 1600 clocks
        in      ax,dx
        mov     si,ax                   ; register B
        sti
        call    a_while
        call    a_while
        in      ax,dx
        mov     di,ax
        and     bx,9000h
        is      bx,8000h
        and     si,9020h
        is      si,9020h                ; 2
        and     di,8020h
        is      di,0020h                ; 3: stopped after B
        outw    T1_CONTROL,5000h
        in      ax,dx
        and     ax,1000h
        is      ax,0                    ; 4: always 0 with one register, and read-only
        ret

t_beyond:
        mov     ax,0C001h               ; the count is already above the maximum
        mov     bx,4000h
        mov     cx,0FF00h
        cli                             ; for 170 us
        call    start_timer
.wait:  inw     T1_COUNT
        cmp     ax,0FF00h
        jae     .wait
        sti
        mov     bx,ax
        inw     T1_CONTROL
        and     ax,20h
        is      ax,0                    ; 1: it went through 0 without a sign
        near_to bx,64,64
        mov     ax,0C001h               ; maximum 0 is 65536
        xor     bx,bx
        mov     cx,0FF00h
        call    start_timer
        inw     T1_CONTROL
        and     ax,20h
        is      ax,0
.again: inw     T1_COUNT
        cmp     ax,0FF00h
        jae     .again
        inw     T1_CONTROL
        and     ax,20h
        is      ax,20h                  ; 4
        ret

; Interrupts: every handler writes its number to LOG
irq_timer:
        push    ax
        mov     al,12h
        call    log
        push    dx
        outw    EOI,8000h
        pop     dx
        pop     ax
        iret

irq_dma:
        push    ax
        push    dx
        mov     al,0Bh
        call    log
        inw     IN_SERVICE
        mov     [cs:spare],ax
        inw     REQUEST
        mov     [cs:spare+2],ax
        outw    EOI,8000h
        pop     dx
        pop     ax
        iret

log:    push    bx
        mov     bx,[cs:logged]
        and     bx,7
        mov     [cs:log_list+bx],al
        inc     word [cs:logged]
        pop     bx
        ret

new_log:
        xor     ax,ax
        mov     [logged],ax
        mov     [log_list],ax
        mov     [log_list+2],ax
        ret

; Handlers for timer 1 and DMA channel 1. ax = priority of the DMA interrupt, 8 more = masked
hooks:  push    ax
        hook    12h,irq_timer
        hook    0Bh,irq_dma
        call    new_log
        pop     ax
        mov     dx,DMA1_INT
        out     dx,ax
        ret

ask_dma:                                ; request the interrupt of DMA channel 1 by program
        inw     REQUEST
        or      al,8
        out     dx,ax
        ret
ask_timer:                              ; and that of timer 1. Interrupts must be off.
        mov     ax,0E000h
        mov     bx,2
        xor     cx,cx
        call    start_timer
        nop
        nop
        nop
        nop
        ret

t_timer_int:
        mov     ax,7
        call    hooks
        cli
        call    ask_timer
        inw     INT_STATUS
        mov     si,ax
        inw     REQUEST
        mov     di,ax
        sti
        nop
        nop
        inw     INT_STATUS
        and     si,2
        is      si,2                    ; 1: it says which timer
        and     di,1
        is      di,1
        is      [logged],1              ; 3: one interrupt, number 12h
        is      [log_list],0012h
        and     ax,2
        is      ax,0
        ret

t_mask: mov     ax,0Fh
        call    hooks
        inw     MASK
        and     ax,8
        is      ax,8                    ; 1: masked in one register, masked in the other
        outw    DMA1_INT,7
        inw     MASK
        and     ax,8
        is      ax,0
        inw     MASK
        or      al,8
        out     dx,ax
        inw     DMA1_INT
        is      ax,0Fh                  ; 3
        call    ask_dma
        nop
        nop
        is      [logged],0              ; 4: waits
        inw     REQUEST
        and     ax,8
        is      ax,8
        outw    DMA1_INT,7
        nop
        nop
        is      [logged],1              ; 6: comes when it is allowed
        is      [log_list],0Bh
        and     word [spare],8
        is      [spare],8               ; 8: in service inside the handler,
        and     word [spare+2],8
        is      [spare+2],0             ;    and not requested any more
        inw     IN_SERVICE
        and     ax,8
        is      ax,0                    ; 10
        ret

t_order:
        mov     ax,2
        call    both
        is      [log_list],120Bh        ; 1: DMA first (the first one is the low byte)
        mov     ax,7
        call    both
        is      [log_list],0B12h        ; 2: timer first
        ret
both:   call    hooks                   ; two interrupts that wait at the same time
        cli
        call    ask_timer
        call    ask_dma
        sti
        nop
        nop
        nop
        is      [logged],2
        dec     byte [step]
        ret

t_nested:
        mov     ax,7
        call    .run
        is      [log_list],120Bh        ; 1: the timer interrupts the other handler
        mov     ax,2
        call    .run
        is      [log_list],0BE0Bh       ; 2: the timer has to wait
        is      [log_list+2],0012h
        ret
.run:
        call    hooks
        hook    0Bh,.handler
        call    ask_dma
        nop
        nop
        nop
        ret
.handler:                               ; asks for the timer while it is in service
        pusha
        mov     al,0Bh
        call    log
        call    ask_timer
        sti
        nop
        nop
        nop
        nop
        cli
        mov     al,0BEh
        call    log
        outw    EOI,8000h
        popa
        iret

t_level:
        mov     ax,5
        call    hooks
        outw    PRIORITY,4
        call    ask_dma
        nop
        nop
        is      [logged],0              ; 1: 5 is not urgent enough
        outw    PRIORITY,5
        nop
        nop
        is      [logged],1
        ret

t_eoi:  mov     ax,5
        call    hooks
        cli
        outw    IN_SERVICE,88h          ; the DMA (5) and the keyboard (2)
        outw    EOI,8000h
        inw     IN_SERVICE
        mov     bx,ax
        outw    IN_SERVICE,88h
        outw    EOI,0Bh
        inw     IN_SERVICE
        mov     cx,ax
        outw    IN_SERVICE,81h
        outw    EOI,8                   ; the timers
        inw     IN_SERVICE
        mov     si,ax
        outw    IN_SERVICE,0
        sti
        is      bx,08h                  ; 1: the most urgent one
        is      cx,80h                  ; 2: the one that was named
        is      si,80h
        ret

t_poll: mov     ax,0
        call    hooks
        cli
        call    ask_dma
        inw     POLL_STATUS
        mov     bx,ax
        inw     REQUEST
        mov     cx,ax
        inw     POLL
        mov     si,ax
        inw     REQUEST
        mov     di,ax
        inw     IN_SERVICE
        mov     bp,ax
        outw    IN_SERVICE,0
        sti
        is      bx,800Bh                ; 1
        and     cx,8
        is      cx,8                    ; 2: looking at the status changes nothing
        is      si,800Bh
        and     di,8
        is      di,0                    ; 4: reading the poll register accepts it
        is      bp,8
        is      [logged],0
        ret

; Start DMA channel 1: si, di = addresses in this program, cx = count, ax = control
dma:    push    ax
        mov     ax,cs
        mov     bx,si
        call    linear
        mov     ax,bx
        push    dx
        mov     dx,DMA1
        out     dx,ax
        pop     ax
        add     dx,2
        out     dx,ax
        mov     ax,cs
        mov     bx,di
        call    linear
        mov     ax,bx
        push    dx
        mov     dx,DMA1+4
        out     dx,ax
        pop     ax
        add     dx,2
        out     dx,ax
        mov     ax,cx
        add     dx,2
        out     dx,ax
        pop     ax
        add     dx,2
        out     dx,ax
        nop
        nop
        ret

linear: push    cx                      ; dx:bx = the address ax:bx, 20 bits
        mov     dx,ax
        shr     dx,12
        shl     ax,4
        add     bx,ax
        adc     dx,0
        pop     cx
        ret

fresh:  mov     di,spare                ; 32 different bytes, then 32 zeros
        mov     ax,0201h
        mov     cx,16
.next:  stosw
        add     ax,0202h
        loop    .next
        xor     ax,ax
        mov     cx,16
        rep     stosw
        ret

; Did the pointers move by ax (source) and bx (destination)?
moved:  push    bx
        push    ax
        mov     ax,cs
        mov     bx,si
        call    linear
        pop     ax
        add     bx,ax
        inw     DMA1
        is      ax,bx
        mov     ax,cs
        mov     bx,di
        call    linear
        pop     ax
        add     bx,ax
        inw     DMA1+4
        is      ax,bx
        ret

t_dma:  call    fresh
        mov     si,spare
        mov     di,spare+32
        mov     cx,8
        mov     ax,0B607h               ; both forward, words, stop at 0
        call    dma
        is      [spare+32],0201h        ; 1
        is      [spare+46],100Fh
        is      [spare+48],0            ; 3: not too much
        inw     DMA1+8
        is      ax,0
        inw     DMA1+10
        and     ax,6
        is      ax,0                    ; 5: it has stopped
        mov     ax,16
        mov     bx,ax
        call    moved
        ret

t_dma_ways:
        call    fresh
        mov     si,spare+1
        mov     di,spare+47
        mov     cx,3
        mov     ax,0D606h               ; bytes, source forward, destination backward
        call    dma
        is      [spare+46],0203h        ; 1
        is      [spare+44],0400h
        mov     ax,3
        mov     bx,-3
        call    moved                   ; 3, 4
        call    fresh
        mov     si,spare+5
        mov     di,spare+40
        mov     cx,4
        mov     ax,0B206h               ; the source stays where it is
        call    dma
        is      [spare+40],0606h
        is      [spare+42],0606h
        is      [spare+44],0
        xor     ax,ax
        mov     bx,4
        call    moved                   ; 8, 9
        ret

t_dma_odd:
        call    fresh
        mov     si,spare+3
        mov     di,spare+33
        mov     cx,2
        mov     ax,0B607h
        call    dma
        is      [spare+32],0400h
        is      [spare+34],0605h
        is      [spare+36],0007h
        ret

t_dma_change:
        call    fresh
        mov     si,spare
        mov     di,spare+32
        mov     cx,2
        mov     ax,0B603h               ; start, but without the "change" bit
        call    dma
        is      [spare+32],0            ; 1: does not start
        inw     DMA1+10
        and     ax,6
        is      ax,0
        outw    DMA1+10,0B607h
        nop
        nop
        is      [spare+32],0201h
        in      ax,dx
        and     ax,4
        is      ax,0                    ; 4: reads as 0
        ret

t_dma_int:
        mov     ax,7
        call    hooks
        call    fresh
        mov     si,spare
        mov     di,spare+32
        mov     cx,2
        mov     ax,0B707h               ; both bits
        call    dma
        is      [logged],1
        is      [log_list],0Bh
        call    new_log
        mov     cx,2
        mov     ax,0B607h               ; only "stop"
        call    dma
        is      [logged],0
        mov     cx,2
        mov     ax,0B507h               ; only "interrupt"
        call    dma
        is      [logged],0              ; 4
        ret

t_dma_carry:                            ; a source that crosses a 64 KB line: only read, in low memory
        mov     si,spare
        mov     di,spare+32
        outw    DMA1+10,4
        outw    DMA1,0FFFEh
        outw    DMA1+2,0
        mov     ax,cs
        mov     bx,di
        call    linear
        mov     cx,dx
        outw    DMA1+4,bx
        outw    DMA1+6,cx
        outw    DMA1+8,2
        outw    DMA1+10,9607h           ; the destination stays
        nop
        nop
        inw     DMA1
        is      ax,2
        inw     DMA1+2
        and     ax,15
        is      ax,1
        outw    DMA1+10,4               ; the last 16 bytes of memory, in the BIOS ROM
        outw    DMA1,0FFF0h
        outw    DMA1+2,0Fh
        outw    DMA1+8,1
        outw    DMA1+10,9607h
        nop
        nop
        push    es
        mov     ax,0FFFFh
        mov     es,ax
        mov     bx,[es:0]
        pop     es
        is      [spare+32],bx           ; 3
        ret

; ax = the clocks that the code at si takes, in steps of 4
clocks: mov     bx,.nothing
        call    .time
        push    ax
        mov     bx,si
        call    .time
        pop     bx
        sub     ax,bx
        shl     ax,2
        ret
.time:  push    si
        push    bx
        mov     ax,0C001h
        xor     bx,bx
        xor     cx,cx
        call    start_timer
        pop     bx
        cli
        mov     dx,T1_COUNT
        in      ax,dx
        push    ax
        call    bx
        mov     dx,T1_COUNT
        in      ax,dx
        pop     bx
        sti
        sub     ax,bx
        pop     si
.nothing:
        ret

m_nops: mov     si,.nops
        call    clocks
        jmp     measured
.nops:  times 100 nop
        ret

m_dma:  mov     si,copy_from            ; everything but the start bit
        mov     di,copy_to
        mov     cx,100
        mov     ax,0B605h
        call    dma
        mov     si,.go
        call    clocks
        jmp     measured
.go:    outw    DMA1+10,0B607h
        ret

; ---------------------------------------------------------------- page 3: graphics chip

; Everything is drawn twice: by the graphics chip in PICTURE and dot by dot by MODEL in WANTED.

graphics:                               ; al = screen mode. Shows the name of the test.
        push    ax
        xor     ah,ah
        gfx     0
        mov     bx,1
        gfx     1
        mov     [depth],cl
        mov     al,1
        shl     al,cl
        dec     al
        mov     [dot],al
        mov     bx,[entry]
        call    name_only
        pop     ax

ordinary:                               ; the small picture is the destination, no special modes
        push    es
        mov     cx,ROW
        mov     dx,LINES
        mov     bx,drawn
        gfx     4
        pop     es
        xor     ax,ax
        mov     [op],ax
        mov     [flags],ax
        dec     ax
        mov     [write_mask],ax
        mov     [block.mask],ax
        mov     word [block.x],3
        mov     word [block.y],1
        mov     word [block.to_x],5
        mov     word [block.to_y],2
        mov     word [block.wide],19
        mov     word [block.high],3
        mov     word [block],source
        mov     [block+2],cs
        mov     word [block+4],ROW
        gfx     15h                     ; Get Clip Rectangle
        mov     [clip],si
        mov     [clip+2],di
        mov     [clip+4],cx
        mov     [clip+6],dx
        ret

random: mov     ax,[seed]
        shr     ax,1
        jnc     .even
        xor     ax,0B400h
.even:  mov     [seed],ax
        ret

noise:                                  ; new pictures; the source has many empty dots
        pusha
        mov     di,source
        mov     cx,PICTURE/2
.source:
        call    random
        mov     bx,ax
        call    random
        rol     ax,3
        and     ax,bx
        stosw
        loop    .source
        mov     di,drawn
        mov     cx,PICTURE/2
.drawn: call    random
        xor     ax,[seed+2]
        add     word [seed+2],1357h
        mov     [di+wanted-drawn],ax
        stosw
        loop    .drawn
        popa
        ret

set_modes:
        mov     bx,[op]                 ; low byte: way of combining, high byte: transparent
        gfx     2
        mov     bx,[write_mask]
        gfx     6
        ret

wait_gcp:                               ; al = ID, bx = collisions, cx = clips
        gfx     18h
        ret

draw:   call    set_modes
        mov     al,77h                  ; an ID
        mov     cx,1
        mov     dx,[flags]
        xor     si,si
        xor     di,di
        mov     bx,block
        gfx     8
        jmp     wait_gcp

both_draw:                              ; one drawing. [step] + 1 is the error code.
        call    noise
        call    draw
        call    model
compare:
        mov     si,drawn
        mov     di,wanted
        mov     cx,PICTURE/2
        repe    cmpsw
        is      [si-2],[di-2]
        ret

; The dot al = dot number ax of the line at si
get_dot:
        push    cx
        push    si
        push    dx
        mul     byte [depth]             ; al is enough: less than 256 dots
        mov     cx,ax
        shr     ax,3
        add     si,ax
        and     cl,7
        add     cl,[depth]
        mov     al,[si]
        rol     al,cl
        and     al,[dot]
        pop     dx
        pop     si
        pop     cx
        ret

; The same as DRAW, slowly, from the words of the Developer's Guide
model:  mov     word [row],0
.row:   mov     word [column],0
.dot:   mov     ax,[column]             ; the source dot
        add     ax,[block.x]
        mov     bx,[row]
        test    byte [flags],3          ; one from bottom to top, the other not
        jpe     .down
        neg     bx
        add     bx,[block.high]
        dec     bx
.down:  add     bx,[block.y]
        shl     bx,4
        lea     si,[bx+source]
        call    get_dot
        mov     dl,al
        mov     ax,[column]
        add     ax,[block.to_x]
        mov     bx,[row]
        add     bx,[block.to_y]
        call    model_dot
        inc     word [column]
        mov     ax,[column]
        cmp     ax,[block.wide]
        jb      .dot
        inc     word [row]
        mov     ax,[row]
        cmp     ax,[block.high]
        jb      .row
        ret

; Combine dot dl with the dot in column ax of line bx of WANTED
model_dot:
        cmp     ax,[clip]
        jl      .no
        cmp     ax,[clip+2]
        jg      .no
        cmp     bx,[clip+4]
        jl      .no
        cmp     bx,[clip+6]
        jg      .no
        cmp     byte [op+1],0
        je      .visible
        or      dl,dl
        jnz     .visible
.no:    ret
.visible:
        push    ax
        mov     si,block.mask           ; the masks repeat with every word
        call    mask_dot
        and     dl,al
        pop     ax
        push    ax
        mov     si,write_mask
        call    mask_dot
        mov     dh,al
        pop     ax
        shl     bx,4
        lea     si,[bx+wanted]
        push    ax
        call    get_dot
        mov     cl,al                   ; cl = what is there
        test    byte [op],4
        jz      .true
        not     dl
.true:  mov     al,[op]
        and     al,3
        jz      .put
        dec     al
        jnz     .not_and
        and     dl,cl
        jmp     short .put
.not_and:
        dec     al
        jnz     .xor
        or      dl,cl
        jmp     short .put
.xor:   xor     dl,cl
.put:   and     dl,dh
        not     dh
        and     cl,dh
        or      dl,cl
        and     dl,[dot]
        pop     ax
        mul     byte [depth]
        mov     cx,ax
        shr     ax,3
        add     si,ax
        and     cl,7
        add     cl,[depth]
        mov     al,[dot]
        ror     al,cl
        ror     dl,cl
        not     al
        and     [si],al
        or      [si],dl
.out:   ret

mask_dot:                               ; al = the bits of the mask word at si for column ax
        push    dx
        push    cx
        xor     dx,dx
        mov     cl,[depth]
        xor     ch,ch
        push    ax
        mov     ax,16
        div     cl
        mov     cl,al
        pop     ax
        div     cx
        mov     ax,dx
        pop     cx
        pop     dx
        jmp     get_dot

g_ops:  mov     al,0
        call    graphics
.next:  call    both_draw
        inc     byte [op]
        cmp     byte [op],8
        jb      .next
        ret

g_shifts:                               ; every position in a word, to every other one
        mov     al,0
        call    graphics
        mov     word [block.high],1
        mov     word [block.x],0
.from:  mov     word [block.to_x],0
.to:    mov     di,.widths
.wide:  mov     al,[di]
        cbw
        mov     [block.wide],ax
        push    di
        code    1
        call    both_draw
        pop     di
        inc     di
        cmp     di,.widths_end
        jb      .wide
        inc     word [block.to_x]
        cmp     word [block.to_x],16
        jb      .to
        inc     word [block.x]
        cmp     word [block.x],16
        jb      .from
        ret
.widths db      1,7,16,34
.widths_end:

g_transparent:
        mov     al,0                    ; 1, 2 and 4 bits for each dot
.mode:  push    ax
        call    graphics
        pop     ax
        push    ax
        mov     word [op],0100h         ; replace, XOR, NOT
        call    both_draw
        mov     byte [op],3
        call    both_draw
        mov     byte [op],4
        call    both_draw
        pop     ax
        inc     al
        cmp     al,3
        jb      .mode
        ret

; Whether the bits of a mask belong to the words of the picture or start with the rectangle, and
; which byte is on the left, is measured below. Here it makes no difference.
g_write_mask:
        mov     al,2
        call    graphics
        mov     word [block.to_x],4
        mov     si,.masks
.next:  lodsw
        mov     [write_mask],ax
        push    si
        call    both_draw
        pop     si
        cmp     si,.end
        jb      .next
        ret
.masks  dw      0F0Fh, 5A5Ah, 8181h, 0
.end:

g_source_mask:
        mov     al,2
        call    graphics
        mov     word [block.x],4
        mov     word [block.to_x],8
        mov     si,g_write_mask.masks
.next:  lodsw
        mov     [block.mask],ax
        push    si
        call    both_draw
        pop     si
        cmp     si,g_write_mask.end
        jb      .next
        ret

g_flip: mov     al,1
        call    graphics
        mov     byte [flags],1          ; read upwards, write downwards: upside down
        call    both_draw
        mov     byte [flags],3          ; both upwards, both leftwards: as usual
        call    both_draw
        mov     byte [flags],0Ch
        call    both_draw
        call    ordinary                ; onto itself, a little further to the right
        mov     byte [flags],0Ch
        mov     word [block.to_y],1
        call    .onto                   ; 4
        call    ordinary                ; and a little further down
        mov     byte [flags],3
        mov     word [block.to_x],3
        mov     word [block.high],5     ; 5. Not both at once: BIOS 1.07 makes a mistake there.
.onto:  mov     word [block],drawn
        mov     word [block.wide],30
        call    noise
        mov     si,drawn                ; MODEL reads from SOURCE
        mov     di,source
        mov     cx,PICTURE/2
        rep     movsw
        call    draw
        mov     byte [flags],0
        call    model
        jmp     compare

g_box:  mov     al,2
        call    graphics
        mov     word [box],1234h
        mov     word [box+2],5
        mov     word [box+4],1
        mov     word [box+6],11
        mov     word [box+8],4
        call    noise
        call    draw_box
        call    model_box
        call    compare
        mov     byte [op],3
        call    noise
        call    draw_box
        call    model_box
        jmp     compare

draw_box:
        call    set_modes
        mov     al,55h
        mov     cx,1
        xor     si,si
        xor     di,di
        mov     bx,box
        gfx     9
        jmp     wait_gcp

model_box:
        mov     word [row],0
.row:   mov     word [column],0
.dot:   mov     ax,[column]             ; the pattern starts at the left edge
        mov     si,box
        call    mask_dot
        mov     dl,al
        mov     ax,[column]
        add     ax,[box+2]
        mov     bx,[row]
        add     bx,[box+4]
        call    model_dot
        inc     word [column]
        mov     ax,[column]
        cmp     ax,[box+6]
        jb      .dot
        inc     word [row]
        mov     ax,[row]
        cmp     ax,[box+8]
        jb      .row
        ret

g_fill: mov     al,2
        call    graphics
        call    noise
        mov     word [guard],7777h
        mov     word [op],0103h         ; ignores the mode and the clip rectangle
        call    set_modes
        mov     si,5
        mov     di,9
        mov     cx,1
        mov     dx,2
        gfx     14h
        mov     bx,1234h
        gfx     1Eh
        call    wait_gcp
        mov     di,wanted
        mov     cx,PICTURE/2
        mov     ax,1234h
        rep     stosw
        call    compare
        is      [guard],7777h
        ret

g_fast: mov     al,2
        call    graphics
        mov     word [block.x],4
        mov     word [block.to_x],8
        mov     word [block.wide],12
        mov     word [op],0103h
        mov     byte [flags],10h
        call    noise
        call    draw
        mov     word [op],0             ; it copies, whatever is set
        call    model
        jmp     compare

g_clip: mov     al,2
        call    graphics
        mov     si,3                    ; inside the picture
        mov     di,17
        mov     cx,2
        mov     dx,5
        mov     [clip],si
        mov     [clip+2],di
        mov     [clip+4],cx
        mov     [clip+6],dx
        gfx     14h
        mov     word [block.x],1
        mov     word [block.y],0
        mov     word [block.to_x],-2
        mov     word [block.to_y],-1
        mov     word [block.wide],29
        mov     word [block.high],8
        call    noise
        call    draw
        mov     [spare],ax
        mov     [spare+2],cx
        call    model
        call    compare                 ; 1
        mov     al,[spare]
        xor     ah,ah
        is      ax,77h                  ; 2: the ID
        is      [spare+2],1             ; 3: clipped
        mov     word [block.to_x],5
        mov     word [block.to_y],2
        mov     word [block.wide],6
        mov     word [block.high],3
        call    noise
        call    draw
        is      cx,0                    ; 4: nothing to clip
        call    model
        jmp     compare

g_clip_limits:
        mov     al,2
        call    graphics
        gfx     15h
        is      si,0                    ; 1: a new destination sets it to the whole buffer
        is      di,31
        is      cx,0
        is      dx,7
        mov     si,-5
        mov     di,1000
        mov     cx,-5
        mov     dx,1000
        gfx     14h
        gfx     15h
        is      si,0                    ; 5: too large is cut
        is      di,31
        is      cx,0
        is      dx,7
        ret

g_lists:
        mov     al,2
        call    graphics
        call    noise
        mov     si,block                ; two, 22 bytes each, then the end
        mov     di,list
        mov     cx,10
        rep     movsw
        mov     ax,list+22
        stosw
        mov     si,block
        mov     cx,10
        rep     movsw
        mov     ax,-1
        stosw
        mov     word [list+22+8],0      ; the second one elsewhere
        mov     word [list+22+10],14
        mov     word [list+22+12],5
        mov     word [list+22+16],2
        mov     al,1
        gfx     22h
        call    set_modes
        mov     al,1
        mov     cx,9
        xor     dx,dx
        xor     si,si
        xor     di,di
        mov     bx,list
        gfx     8
        call    wait_gcp
        mov     al,0
        gfx     22h
        call    model
        mov     word [block.y],0
        mov     word [block.to_x],14
        mov     word [block.to_y],5
        mov     word [block.high],2
        call    model
        call    compare                 ; 1
        mov     word [block.wide],0     ; no width: nothing
        call    noise
        call    draw
        call    compare
        mov     word [block.wide],5
        mov     word [block.high],0
        call    noise
        call    draw
        jmp     compare

; Two boxes of color 5 on colors that the test chooses. bx = collisions
collide:                                ; ax = pattern and mask, dx = colors below
        push    dx
        mov     bx,ax
        mov     al,0
        gfx     12h
        pop     dx
        mov     di,drawn
        mov     cx,PICTURE/2
        mov     al,dl
        mov     ah,dl
        rep     stosw
        mov     [drawn+ROW+8],dh        ; the second box finds another color
        call    set_modes
        mov     al,2
        xor     bx,bx
        push    es
        mov     es,bx
        gfx     16h                     ; collisions on, no routine
        pop     es
        mov     al,1
        mov     cx,2
        xor     si,si
        xor     di,di
        mov     bx,boxes
        gfx     9
        jmp     wait_gcp
seed    dw      0ACE1h, 5
boxes   dw      5555h, 2,1, 6,1
        dw      5555h, 15,1, 5,1

g_collision:
        mov     al,2
        call    graphics
        mov     ax,0F03h                ; exactly color 3
        mov     dx,3322h
        call    collide
        is      bx,2                    ; 1: only the second box
        gfx     24h
        and     bx,4
        is      bx,4                    ; 2: the status of the last one
        mov     ax,0F03h
        mov     dx,2222h
        call    collide
        is      bx,0
        gfx     24h
        and     bx,4
        is      bx,0
        mov     ax,0F03h
        mov     dx,3333h
        call    collide
        is      bx,3                    ; 5: both
        mov     ax,0201h                ; bit 1 is 0, the others do not matter
        mov     dx,0DD66h
        call    collide
        is      bx,2
        mov     ax,0005h                ; nothing matters: always
        mov     dx,2222h
        call    collide
        is      bx,3                    ; 7
        ret

g_done: mov     al,2
        call    graphics
        call    new_log
        mov     al,5                    ; clip and "done"
        mov     bx,.routine
        gfx     16h
        mov     al,99h
        mov     cx,2
        xor     si,si
        xor     di,di
        mov     bx,boxes
        gfx     9
        call    wait_gcp
        call    frame                   ; give the last one a moment
        mov     al,1
        xor     bx,bx
        push    es
        mov     es,bx
        gfx     16h
        pop     es
        is      [logged],2              ; 1: one for each box
        mov     al,[spare]
        xor     ah,ah
        is      ax,99h                  ; 2: the ID
        mov     al,[spare+1]
        and     ax,40h
        is      ax,40h
        mov     ax,[spare+2]
        sub     ax,[spare+4]
        is      ax,1                    ; 4: the numbers of the boxes follow each other
        ret
.routine:
        push    ax
        mov     [cs:spare],ax
        mov     ax,[cs:spare+2]
        mov     [cs:spare+4],ax
        mov     [cs:spare+2],cx
        mov     al,1
        call    log
        pop     ax
        retf

g_save: mov     al,2
        call    graphics
        mov     bx,0106h
        gfx     2
        mov     bx,1357h
        gfx     6
        mov     al,0
        gfx     1Ch                     ; how much room?
        push    cx
        cmp     cx,copy_end-copy_from
        sbb     ax,ax
        is      ax,-1                   ; 1: it fits
        mov     al,1
        mov     bx,copy_from
        gfx     1Ch
        pop     cx
        xor     bx,bx
        gfx     2
        gfx     6
        mov     bx,copy_from
        gfx     1Dh
        gfx     3
        is      bx,0106h                ; 2
        gfx     7
        is      bx,1357h
        ret

g_screen:                               ; the same on the real screen memory
        mov     al,2
        call    graphics
        gfx     0Eh
        push    es
        mov     es,bx
        push    bx
        mov     cx,160
        mov     dx,200
        xor     bx,bx
        gfx     4
        pop     bx
        pop     es
        push    bx
        call    noise
        push    es                      ; background from WANTED, line by line
        mov     es,bx
        mov     si,wanted
        mov     di,160*100
        mov     bx,LINES
.line:  mov     cx,ROW/2
        rep     movsw
        add     di,160-ROW
        dec     bx
        jnz     .line
        pop     es
        call    set_modes
        mov     al,1
        mov     cx,1
        xor     dx,dx
        xor     si,si
        mov     di,100
        mov     bx,block
        gfx     8
        call    wait_gcp
        call    model
        pop     bx
        push    ds
        mov     ds,bx
        mov     si,160*100
        mov     di,drawn
        mov     bx,LINES
.back:  mov     cx,ROW/2
        rep     movsw
        add     si,160-ROW
        dec     bx
        jnz     .back
        pop     ds
        jmp     compare

g_access:                               ; the processor in the screen memory
        mov     al,2
        call    graphics
        gfx     0Eh
        push    es
        mov     es,bx
        mov     di,160*100
        mov     word [es:di],1234h
        mov     word [es:di+2],5678h
        mov     ax,[es:di+1]
        is      ax,7812h                ; 1: a word at an odd address
        mov     word [es:di+1],9ABCh
        is      [es:di],0BC34h
        is      [es:di+2],569Ah
        mov     byte [es:di],1
        is      [es:di],0BC01h          ; 4: one byte
        xor     word [es:di],0FFFFh
        is      [es:di],43FEh
        pop     es
        ret

; Does the source mask come before or after the decision about empty dots?
m_mask_order:                           ; 0 = the masked dots are left out, 1 = drawn as 0
        mov     al,2
        call    graphics
        mov     word [block.mask],0
        mov     word [op],0100h
        mov     di,source
        mov     ax,5555h
        mov     cx,PICTURE/2
        rep     stosw
        mov     di,drawn
        mov     cx,PICTURE/2
        mov     ax,0FFFFh
        rep     stosw
        call    draw
        xor     ax,ax
        cmp     word [drawn+2*ROW+4],0FFFFh
        je      .end
        inc     ax
.end:   jmp     measured

; Dots of color 15 from column 2 on, copied to column 1 on, with the mask FF00: the first word shows
; where the mask starts and which of its bytes is on the left.
m_write_mask:
        call    mask_picture
        mov     word [write_mask],0FF00h
        jmp     short mask_result
m_source_mask:
        call    mask_picture
        mov     word [block.mask],0FF00h
mask_result:
        call    draw
        mov     ax,[drawn+2*ROW]
        jmp     measured
mask_picture:
        mov     al,2
        call    graphics
        mov     word [block.x],2
        mov     word [block.to_x],1
        mov     di,source
        mov     ax,0FFFFh
        mov     cx,PICTURE/2
        rep     stosw
        mov     di,drawn
        mov     cx,PICTURE/2
        xor     ax,ax
        rep     stosw
        ret

; Microseconds are easier to compare than clocks here: timer 1 counts 3 in 2 of them.
box_time:                               ; bx = what to wait for. ax = microseconds
        push    bx
        mov     al,2
        call    graphics
        push    es
        gfx     0Eh
        mov     es,bx
        mov     cx,160
        mov     dx,200
        xor     bx,bx
        gfx     4
        pop     es
        call    frame
        mov     ax,0C001h
        xor     bx,bx
        xor     cx,cx
        call    start_timer
        mov     al,1
        mov     cx,1
        xor     si,si
        xor     di,di
        mov     bx,large
        gfx     9
        pop     bx
        call    bx
        inw     T1_COUNT
        xor     dx,dx
        shl     ax,1
        rcl     dx,1
        mov     bx,3
        div     bx
        ret
large   dw      5555h, 0,0, 160,100
no_wait:
        ret

m_box_done:
        mov     bx,wait_gcp
        call    box_time
        jmp     measured
m_box_call:
        mov     bx,no_wait
        call    box_time
        jmp     measured

; ---------------------------------------------------------------- page 4: display

; The routine for the display interrupt, and the one before the BIOS's flyback interrupt
on_line:
        push    ax
        push    dx
        inw     T1_COUNT
        mov     [cs:line_at],ax
        inc     word [cs:line_count]
        pop     dx
        pop     ax
        retf
on_flyback:
        push    ax
        push    dx
        inw     T1_COUNT
        mov     [cs:flyback_at],ax
        inc     word [cs:flyback_count]
        pop     dx
        pop     ax
        jmp     far [cs:vectors+0Dh*4]

watch:                                  ; al = screen mode: count both, with timer 1 as the clock
        call    graphics
watch_on:
        mov     byte [silent],0
        mov     bx,on_line
        gfx     0Fh
        hook    0Dh,on_flyback
        mov     ax,0C001h
        xor     bx,bx
        xor     cx,cx
        call    start_timer
        ret
unwatch:
        push    es
        xor     bx,bx
        mov     es,bx
        gfx     0Fh
        pop     es
        ret

; Wait until the word at si has changed, at most 1/3 second. If it did not, the interrupt is missing:
; then do not wait again until the next WATCH, so that the test fails soon.
changed:
        cmp     byte [silent],0
        jne     .silent
        push    es
        push    byte 40h
        pop     es
        push    ax
        push    bx
        mov     ax,[si]
        mov     bx,[es:6Ch]
        add     bx,6
.wait:  cmp     ax,[si]
        jne     .end
        cmp     bx,[es:6Ch]
        jne     .wait
        inc     byte [silent]
.end:   pop     bx
        pop     ax
        pop     es
.silent:
        ret
frame:  push    si                      ; the BIOS counts the clock, that is enough here
        push    es
        push    byte 40h
        pop     es
        mov     si,[es:6Ch]
        inc     si
        inc     si
.wait:  cmp     si,[es:6Ch]
        jne     .wait
        pop     es
        pop     si
        ret

set_line:                               ; al = the line of the display interrupt
        mov     bl,0
        mov     ah,7
        int     0EEh
        ret

; Averages of 32 frames, in counts of timer 1 (2/3 microsecond):
; [length] = one frame, [gap] = from the display interrupt to the flyback interrupt
measure:
        xor     ax,ax
        mov     [sum],ax
        mov     [sum+2],ax
        mov     [sum+4],ax
        mov     [sum+6],ax
        mov     si,flyback_count
        call    changed
        call    changed
        mov     si,line_count
        call    changed
        mov     cx,32
.next:  cli
        mov     bx,[line_at]
        sti
        mov     si,flyback_count
        call    changed
        mov     ax,[flyback_at]
        sub     ax,bx
        add     [sum+4],ax
        adc     word [sum+6],0
        mov     si,line_count
        call    changed
        mov     ax,[line_at]
        sub     ax,bx
        add     [sum],ax
        adc     word [sum+2],0
        loop    .next
        mov     cx,32
        mov     ax,[sum]
        mov     dx,[sum+2]
        div     cx
        mov     [length],ax
        mov     ax,[sum+4]
        mov     dx,[sum+6]
        div     cx
        mov     [gap],ax
        ret

d_frame:
        mov     al,2
        call    watch
        call    measure
        call    unwatch
        near_to [length],25025,150      ; 16.683 ms, 0.1 more or less
        ret

d_counts:
        mov     al,2
        call    watch
        mov     si,flyback_count
        call    changed
        mov     word [line_count],0
        mov     word [flyback_count],0
        mov     cx,20
.wait:  call    changed
        loop    .wait
        call    unwatch
        is      [flyback_count],20
        near_to [line_count],20,1
        ret

; ax = 1 on a Mindset II (BIOS 2 starts at F000), 0 on the first model (F800)
second_bios:
        push    es
        push    word 0FFFFh
        pop     es
        xor     ax,ax
        cmp     word [es:0Ah],0F000h
        jne     .end
        inc     ax
.end:   pop     es
        ret

d_modes:                                ; in every graphics mode, but not in text modes
        mov     al,0
.next:  push    ax
        call    watch
        mov     word [line_count],0
        mov     si,line_count
        call    changed
        call    unwatch
        cmp     word [line_count],1
        sbb     ax,ax
        is      ax,0                    ; 1 to 7
        pop     ax
        inc     al
        cmp     al,7
        jb      .next
        mov     ax,3
        int     10h
        call    watch_on
        mov     word [line_count],0
        mov     si,line_count
        call    changed
        call    unwatch
        call    second_bios             ; BIOS 2 calls it there too
        is      [line_count],ax         ; 8
        ret

lines:                                  ; bx = gap for line al, in mode 2
        push    ax
        mov     al,2
        call    watch
        pop     ax
        call    set_line
        call    measure
        call    unwatch
        mov     al,199
        call    set_line
        mov     bx,[gap]
        ret

d_default:                              ; a new mode sets the line to 199
        mov     al,199
        call    lines
        push    bx
        mov     al,50
        call    set_line
        mov     al,2
        call    watch
        call    measure
        call    unwatch
        pop     bx
        near_to [gap],bx,60
        ret

d_lines:
        mov     al,199
        call    lines
        mov     [spare],bx
        mov     al,0
        call    lines
        mov     [spare+2],bx
        mov     al,100
        call    lines
        mov     [spare+4],bx
        mov     ax,[length]             ; 1: from the end of the picture to its start: about 4 ms
        add     ax,[spare]
        sub     ax,[spare+2]
        near_to ax,6000,750
        mov     ax,[spare+2]            ; 2: all lines take the same time
        sub     ax,[spare]
        mov     bx,99
        mul     bx
        mov     bx,199
        div     bx
        add     ax,[spare]
        near_to [spare+4],ax,60
        ret

d_reset:                                ; everything that a new screen mode puts back
        mov     al,2
        call    graphics
        gfx     0Eh
        push    es
        mov     es,bx
        mov     word [es:160*100],1234h
        pop     es
        mov     bx,0105h
        gfx     2
        mov     bx,1234h
        gfx     6
        mov     al,1
        gfx     22h
        mov     al,2
        mov     bx,on_line
        gfx     16h
        mov     al,2
        gfx     0
        gfx     3
        is      bx,0                    ; 1: way of combining
        gfx     7
        is      bx,0FFFFh               ; 2: write mask
        gfx     23h
        xor     ah,ah
        is      ax,0                    ; 3: lists
        push    es
        gfx     17h
        pop     es
        xor     ah,ah
        and     al,3
        is      ax,1                    ; 4: clipping on, collisions off
        gfx     15h
        is      si,0
        is      di,319
        is      cx,0
        is      dx,199                  ; 8
        gfx     0Eh
        mov     [spare],bx
        push    es
        mov     es,bx
        mov     ax,[es:160*100]
        push    ax
        gfx     5
        mov     ax,es
        shl     ax,4
        add     ax,bx
        mov     bx,[spare+0]
        shl     bx,4
        pop     dx
        pop     es
        is      dx,0                    ; 9: an empty screen
        is      ax,bx                   ; 10: the first buffer is the destination
        ret

d_info: mov     bp,.table
        mov     al,0
.next:  push    ax
        xor     ah,ah
        gfx     0
        gfx     1
        test    bl,80h                  ; two buffers, interlaced
        jz      .small
        and     bl,0F7h                 ; with 128 KB of screen memory every mode has two
        or      bl,[bp+2]
.small: and     bx,48h
        xor     ah,ah
        pop     dx
        push    dx
        xor     dh,dh
        is      ax,dx                   ; the code is the mode + 1
        dec     byte [step]
        is      cx,[bp]
        dec     byte [step]
        is      bx,[bp+2]
        add     bp,4
        pop     ax
        inc     al
        cmp     al,7
        jb      .next
        ret
.table  dw      1,8, 2,8, 4,0, 1,8, 2,0, 2,40h, 1,40h

d_switch:
        mov     al,1
        call    watch
        gfx     1
        mov     [spare+4],bx
        and     bx,0400h
        push    bx
        mov     si,flyback_count
        call    changed
        gfx     11h
        gfx     1
        and     bx,0400h
        pop     ax
        push    ax
        test    byte [spare+4],80h      ; with 128 KB, BIOS 2 switches at once
        jnz     .wait
        is      bx,ax                   ; 1: not yet
.wait:
        call    changed
        call    changed
        call    changed
        gfx     1
        and     bx,0400h
        pop     ax
        xor     ax,0400h
        mov     [spare],ax
        mov     [spare+2],bx
        call    unwatch
        is      [spare+2],[spare]       ; 2: now
        ret

d_palette:
        mov     al,2
        call    graphics
        mov     di,spare                ; the colors now
        mov     bx,di
        mov     cx,16
        xor     dx,dx
        gfx     0Bh
        mov     word [spare+40],1234h
        mov     word [spare+42],5678h
        mov     al,3
        mov     cx,2
        mov     dx,7
        mov     bx,spare+40
        gfx     0Ah
        mov     bx,spare+44
        mov     cx,4
        mov     dx,6
        gfx     0Bh
        xor     ah,ah
        is      ax,3                    ; 1: the border
        is      [spare+44],[spare+12]
        is      [spare+46],1234h
        is      [spare+48],5678h
        is      [spare+50],[spare+18]
        ret

d_priorities:                           ; Table 3-1 of the guide
        mov     si,.table
.next:  lodsw
        mov     dx,ax
        in      ax,dx
        and     ax,7
        mov     bx,ax
        lodsw
        is      bx,ax
        cmp     si,.end
        jb      .next
        ret
.table  dw      0FF34h,1, 0FF3Eh,2, 0FF38h,3, TIMER_INT,4, 0FF3Ah,5, 0FF3Ch,6
.end:

d_control:                              ; the BIOS reads this register, changes it and writes it back
        mov     al,2
        call    graphics
        mov     dx,8322h
        cli
        in      ax,dx
        mov     bx,ax
        xor     ax,0070h
        out     dx,ax
        in      ax,dx
        mov     cx,ax
        mov     ax,bx
        out     dx,ax
        in      ax,dx
        mov     si,ax
        sti
        mov     ax,bx
        xor     ax,0070h
        and     ax,4F77h
        and     cx,4F77h
        is      cx,ax
        is      si,bx
        ret

m_frame:
        mov     al,2
        call    watch
        call    measure
        call    unwatch
        mov     ax,[length]
        jmp     measured
m_interlaced:
        mov     al,5
        call    watch
        call    measure
        call    unwatch
        mov     ax,[length]
        jmp     measured
m_flyback:
        mov     al,199
        call    lines
        mov     ax,bx
        jmp     measured
m_picture:
        mov     al,0
        call    lines
        push    bx
        mov     al,199
        call    lines
        pop     ax
        sub     ax,bx
        jmp     measured
m_status:
        mov     al,2
        call    graphics
        mov     dx,8322h
        cli
        in      ax,dx
        mov     bx,ax
        and     al,8Fh
        or      al,50h
        out     dx,ax
        mov     dx,8320h
        in      ax,dx
        mov     cx,ax
        mov     ax,bx
        mov     dx,8322h
        out     dx,ax
        sti
        mov     ax,cx
        jmp     measured

; ---------------------------------------------------------------- text

text_screen:
        mov     ax,3
        int     10h
        ret
print:  mov     ah,9
        int     21h
        ret
wait_key:
        mov     dx,key_text
        call    print
        mov     ah,0
        int     16h
        ret
char:   push    ax
        push    bx
        mov     bx,7
        mov     ah,0Eh
        int     10h
        pop     bx
        pop     ax
        ret
name_only:                              ; the name of the test at bx
        lea     si,[bx+2]
        xor     cx,cx
.next:  lodsb
        or      al,al
        jz      .end
        call    char
        inc     cx
        jmp     .next
.end:   ret
name:   call    name_only
        neg     cx
        add     cx,TEXT_AT
.pad:   mov     al,' '
        call    char
        loop    .pad
        ret
hex:    push    ax                      ; ax with 4 digits
        push    cx
        mov     cx,4
.next:  rol     ax,4
        push    ax
        and     al,15
        add     al,90h
        daa
        adc     al,40h
        daa
        call    char
        pop     ax
        loop    .next
        pop     cx
        pop     ax
        ret
decimal:                                ; ax
        pusha
        xor     cx,cx
        mov     bx,10
.next:  xor     dx,dx
        div     bx
        push    dx
        inc     cx
        or      ax,ax
        jnz     .next
.show:  pop     ax
        add     al,'0'
        call    char
        loop    .show
        popa
        ret

result: mov     bp,sp                   ; one line from the result that RUN_PAGE has saved
        mov     bp,[bp+2]
        mov     al,[bp]
        mov     dx,pass_text
        cmp     al,1
        je      .text
        cmp     al,3
        je      .value
        mov     dx,fail_text
        call    print
        mov     al,[bp+1]
        xor     ah,ah
        call    decimal
        mov     dx,found_text
        call    print
        mov     ax,[bp+2]
        call    hex
        mov     dx,expected_text
        call    print
        mov     ax,[bp+4]
        call    hex
        mov     dx,line_text
.text:  jmp     print
.value: mov     ax,[bp+2]
        call    hex
        mov     al,' '
        call    char
        mov     al,'='
        call    char
        mov     al,' '
        call    char
        mov     ax,[bp+2]
        call    decimal
        mov     dx,line_text
        jmp     print

; One line for a page: . for passed, the error code for failed (A = 10), ? for not run,
; then the measured values.
page_code:
        mov     al,[page]
        add     al,'1'
        call    char
        mov     al,' '
        call    char
        mov     byte [kind],0
.both:  mov     bl,[page]
        xor     bh,bh
        shl     bx,2
        mov     bp,[titles+bx+2]
        shr     bx,1
        mov     bx,[pages+bx]
.next:  cmp     word [bx],0
        je      .end
        mov     al,[bp]
        cmp     al,3
        je      .value
        cmp     byte [kind],0
        jne     .skip
        mov     ah,'?'
        or      al,al
        jz      .put
        mov     ah,'.'
        dec     al
        jz      .put
        mov     ah,[bp+1]
        add     ah,'0'
        cmp     ah,'9'
        jbe     .put
        add     ah,7
.put:   mov     al,ah
        call    char
        jmp     short .skip
.value: cmp     byte [kind],0
        je      .skip
        mov     al,' '
        call    char
        mov     ax,[bp+2]
        call    hex
.skip:  call    next_test
        jmp     .next
.end:   inc     byte [kind]
        cmp     byte [kind],2
        jb      .both
        mov     dx,line_text
        jmp     print

totals: mov     bp,results
        xor     bx,bx                   ; bh = failed, bl = passed
        xor     cx,cx                   ; measured
.next:  mov     al,[bp]
        cmp     al,1
        jne     .not_passed
        inc     bl
.not_passed:
        cmp     al,2
        jne     .not_failed
        inc     bh
.not_failed:
        cmp     al,3
        jne     .not_measured
        inc     cx
.not_measured:
        add     bp,RESULT
        cmp     bp,results_end
        jb      .next
        mov     al,bl
        xor     ah,ah
        call    decimal
        mov     dx,passed_text
        call    print
        mov     al,bh
        xor     ah,ah
        call    decimal
        mov     dx,failed_text
        call    print
        mov     ax,cx
        call    decimal
        mov     dx,measured_text
        jmp     print

menu_text   db  'MINDSET ACCURACY TEST',13,10,10
            db  '1  Processor',13,10
            db  '2  Timers, interrupts and DMA',13,10
            db  '3  Graphics chip',13,10
            db  '4  Display',13,10,10
            db  'A  All of them',13,10
            db  'S  Summary to send in',13,10
            db  'Esc  End',13,10,10,'$'
running_text db 'The picture changes for some seconds.',13,10,'$'
summary_text db 'MINDSET ACCURACY TEST',13,10,10
            db  '. passed   1-9, A-Z error code   ? not run   then the measured values',13,10,10,'$'
key_text    db  'Press a key.$'
pass_text   db  'pass'
line_text   db  13,10,'$'
fail_text   db  'FAIL $'
found_text  db  '  found $'
expected_text db ' not $'
passed_text db  ' passed, $'
failed_text db  ' failed, $'
measured_text db ' measured',13,10,'$'
title1      db  '1  PROCESSOR',13,10,'$'
title2      db  '2  TIMERS, INTERRUPTS AND DMA',13,10,'$'
title3      db  '3  GRAPHICS CHIP',13,10,'$'
title4      db  '4  DISPLAY',13,10,'$'

pages       dw  page1, page2, page3, page4
titles      dw  title1, results, title2, results+24*RESULT
            dw  title3, results+48*RESULT, title4, results+72*RESULT

page1:  test_   t_opcodes,'Opcodes that do not exist'
        test_   t_bound,'BOUND'
        test_   t_divide,'Division errors'
        test_   t_shifts,'Shift counts above 31'
        test_   t_edge,'Words at the end of a segment'
        test_   t_pusha,'PUSHA and POPA'
        test_   t_enter,'ENTER and LEAVE'
        test_   t_immediate,'PUSH and IMUL with a number'
        test_   t_block_io,'INS and OUTS'
        test_   t_escape,'Coprocessor instructions'
        test_   t_step,'Single step'
        test_   t_software,'INT 3 and INTO'
        test_   t_flags,'Flags'
        test_   t_decimal,'Decimal instructions'
        test_   t_multiply,'Multiply and divide'
        test_   t_strings,'String instructions'
        test_   m_divide,'Division error returns to +'
        test_   m_opcode,'Unknown opcode returns to +'
        test_   m_push_sp,'PUSH SP pushes SP +'
        test_   m_flags,'Undefined flags after MUL'
        test_   m_prefixes,'Interrupted copy resumes at prefix'
        test_   m_queue,'Bytes fetched in advance'
        dw      0
page2:  test_   t_rate,'Speed of the timers'
        test_   t_prescale,'Timer 1 behind timer 2'
        test_   t_maximum,'Maximum count'
        test_   t_once,'Run once'
        test_   t_inhibit,'INHIBIT bit'
        test_   t_two,'Two maximum counts'
        test_   t_beyond,'Count above the maximum, maximum 0'
        test_   t_timer_int,'Timer interrupt'
        test_   t_mask,'Masks and requests'
        test_   t_order,'Two interrupts at once'
        test_   t_nested,'Interrupt inside an interrupt'
        test_   t_level,'Priority mask'
        test_   t_eoi,'End of interrupt'
        test_   t_poll,'Poll registers'
        test_   t_dma,'DMA copies words'
        test_   t_dma_ways,'DMA directions'
        test_   t_dma_odd,'DMA at odd addresses'
        test_   t_dma_change,'DMA start bit'
        test_   t_dma_int,'DMA interrupt'
        test_   t_dma_carry,'DMA across 64 KB'
        test_   m_nops,'Clocks for 100 NOPs'
        test_   m_dma,'Clocks for 100 words of DMA'
        dw      0
page3:  test_   g_ops,'Eight ways of combining'
        test_   g_shifts,'Every position to every other'
        test_   g_transparent,'Transparent dots'
        test_   g_write_mask,'Write mask'
        test_   g_source_mask,'Source mask'
        test_   g_flip,'Directions'
        test_   g_box,'Boxes'
        test_   g_fill,'Fill the whole buffer'
        test_   g_fast,'Fast mode'
        test_   g_clip,'Clipping'
        test_   g_clip_limits,'Clip rectangle'
        test_   g_lists,'Linked lists, no size'
        test_   g_collision,'Collisions'
        test_   g_done,'Interrupt after drawing'
        test_   g_save,'Save and restore'
        test_   g_screen,'On the screen'
        test_   g_access,'Processor in the screen memory'
        test_   m_mask_order,'Masked dots: left out 0, drawn 1'
        test_   m_write_mask,'Write mask FF00'
        test_   m_source_mask,'Source mask FF00'
        test_   m_box_done,'Box 160 x 100, microseconds'
        test_   m_box_call,'  until the call returns'
        dw      0
page4:  test_   d_frame,'Length of a frame'
        test_   d_counts,'Interrupts in each frame'
        test_   d_modes,'Display interrupt in every mode'
        test_   d_default,'Line 199 after a new mode'
        test_   d_lines,'Line of the display interrupt'
        test_   d_reset,'What a new mode resets'
        test_   d_info,'Information about the mode'
        test_   d_switch,'Switching buffers'
        test_   d_palette,'Palette'
        test_   d_priorities,'Interrupt priorities'
        test_   d_control,'Display control register'
        test_   m_frame,'Frame, in 2/3 microseconds'
        test_   m_interlaced,'  interlaced'
        test_   m_flyback,'Line 199 to flyback'
        test_   m_picture,'Line 0 to line 199'
        test_   m_status,'Display register 5'
        dw      0
        align   2
end:                                    ; what follows is not part of the file

        absolute end
        alignb  2
bss:
results:        resb 96*RESULT
results_end:
vectors:        resw 40h
                resw STATE              ; must follow the vectors
test_sp:        resw 1
bp_now:         resw 1
entry:          resw 1
found:          resw 1
expected:       resw 1
traps:          resw 1
trap_ip:        resw 1
resume:         resw 1
resume_sp:      resw 1
logged:         resw 1
log_list:       resb 8
old_frame:      resw 8
spare:          resb 80
edge:           resb 48
row:            resw 1
column:         resw 1
op:             resw 1
flags:          resw 1
write_mask:     resw 1
clip:           resw 4
block:          resw 3                  ; a parameter block of BLT COPY
.x:             resw 1
.y:             resw 1
.to_x:          resw 1
.to_y:          resw 1
.wide:          resw 1
.high:          resw 1
.mask:          resw 1
box:            resw 5
list:           resw 22
silent:         resw 1
line_at:        resw 1
line_count:     resw 1
flyback_at:     resw 1
flyback_count:  resw 1
length:         resw 1
gap:            resw 1
sum:            resw 4
page:           resb 1
step:           resb 1
kind:           resb 1
depth:          resb 1
dot:            resb 1
                alignb 2                ; the graphics chip needs even addresses
source:         resb PICTURE
drawn:          resb PICTURE
guard:          resw 1
wanted:         resb PICTURE
copy_from:      resb 1000
copy_to:        resb 1000
copy_end:
bss_end:
                resb 600
stack_end:
