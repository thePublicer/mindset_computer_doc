; The start menu of a cartridge with several programs. "makecart.py pack" puts it in front of them.
; Build:  yasm -f bin cartmenu.asm -o cartmenu.com      (nasm works too)
;
; It runs in RAM like any other program on a cartridge. makecart.py adds a table at the end: what
; is where in the cartridge.
;
; With -D DISK it becomes PLAY.COM, the menu of the games disk. makegames.py builds that one: DOS starts
; the programs, and the table has the names of their files.

        cpu     186
        org     100h

SEG_BIG     equ 0800h                   ; as in makecart.py: where programs run,
SP_SMALL    equ 6700h                   ; and the top of their stack with 32 KB of memory
LEAVING     equ 47h                     ; in the prefix: 1 = go on to the disk after the end
TEXT        equ 32                      ; characters in a title
FIRST_ROW   equ 3

start:  cld
%ifdef DISK
        mov     sp,(stack_end-start)+100h
        mov     bx,((stack_end-start)+100h+15)/16
        mov     ah,4Ah                  ; DOS: give back the memory that we do not need
        int     21h
again:
%endif
        xor     bx,bx                   ; the last program may have left something behind
        mov     es,bx
        mov     ah,0Fh                  ; Set Display Int Address: none
        int     0EFh
%ifndef DISK
        mov     ax,[es:82h]             ; the loader's INT 20h: the cartridge's segment
        mov     [cart],ax
%endif
        push    ds
        pop     es
        mov     si,silence
        mov     ax,2501h                ; Set Sound Registers, on-board chip
        mov     bx,0FFFFh
        xor     cx,cx
        int     0EEh
        mov     ax,0001h                ; 40 columns, readable on a TV
        int     10h
        mov     ah,01h                  ; no cursor
        mov     cx,2000h
        int     10h

        mov     dx,0104h
        mov     si,heading
        mov     bl,07h
        call    print
        xor     cl,cl
.list:  call    line
        inc     cl
        cmp     cl,[count]
        jb      .list
        mov     dx,1701h
        mov     si,help
        mov     bl,07h
        call    print
        call    joystick                ; a button that is still down does not count
        mov     [held],al

wait_input:
        mov     ah,01h
        int     16h
        jz      .stick
        xor     ah,ah
        int     16h
        cmp     al,13
        je      .run
        cmp     al,' '
        je      .run
        cmp     al,27
%ifdef DISK
        jne     .arrows                 ; quit is too far away for one jump
        jmp     quit
.arrows:
%else
        je      quit
%endif
        cmp     ah,48h
        je      up
        cmp     ah,50h
        je      down
        cmp     al,'a'                  ; 1 to 9, then A to I
        jb      .digit
        and     al,0DFh
.digit: sub     al,'1'
        jb      wait_input
        cmp     al,9
        jb      .number
        sub     al,'A'-'1'-9
        cmp     al,9
        jb      wait_input
.number:
        cmp     al,[count]
        jae     wait_input
        call    choose
.run:   jmp     run
.stick: mov     ah,00h                  ; look at the joysticks about 18 times a second
        int     1Ah
        cmp     dl,[tick]
        je      wait_input
        mov     [tick],dl
        call    joystick
        mov     ah,[held]
        mov     [held],al
        not     ah
        and     al,ah                   ; only what is new
        test    al,1
        jnz     up
        test    al,2
        jnz     down
        test    al,30h
        jz      wait_input
        jmp     short run

up:     mov     al,[chosen]
        dec     al
        jns     move
        mov     al,[count]
        dec     al
        jmp     short move
down:   mov     al,[chosen]
        inc     ax
        cmp     al,[count]
        jb      move
        xor     al,al
move:   call    choose
        jmp     wait_input

quit:
%ifdef DISK
        mov     ax,0003h
        int     10h
%else
        mov     byte [LEAVING],1
%endif
        int     20h

%ifdef DISK
run:    mov     ax,0003h                ; what DOS programs expect
        int     10h
        mov     al,[chosen]
        call    entry
        mov     dx,[si]                 ; the name of its file
        mov     ax,cs
        mov     [params+4],ax
        mov     [params+8],ax
        mov     [params+12],ax
        mov     bx,params
        mov     ax,4B00h                ; DOS: run a program
        int     21h
        mov     bx,cs                   ; DOS 2 keeps no registers
        cli
        mov     ss,bx
        mov     sp,(stack_end-start)+100h
        sti
        mov     ds,bx
        mov     es,bx
        cld
        jc      .failed
        jmp     again
.failed:
        mov     dx,0104h
        mov     si,failed
        mov     bl,07h
        call    print
        xor     ah,ah
        int     16h
        jmp     again
%else

run:    mov     al,[chosen]
        call    entry
        mov     dx,0FFFEh               ; the top of its stack
        mov     ax,cs
        cmp     ax,SEG_BIG
        je      .fits
        mov     dx,SP_SMALL
        mov     ax,[si+2]
        cmp     ax,(SP_SMALL-200h-100h)/2
        jbe     .fits
        mov     dx,1604h                ; too big for a machine with 32 KB
        mov     si,small
        mov     bl,07h
        call    print
        jmp     wait_input
.fits:  push    si
        push    dx
        mov     ax,0003h                ; what DOS programs expect
        int     10h
        pop     dx
        pop     si
        mov     cx,[si+2]
        mov     si,[si]
        push    ds
        pop     es
        push    word [cart]             ; copy_program must not overwrite itself, so it runs in
        mov     ax,[here]               ; the cartridge
        add     ax,copy_program-start
        push    ax
        retf

; Runs in the cartridge. si = the program there, cx = its words, es = where to, dx = its stack.
copy_program:
        push    cs
        pop     ds
        mov     di,100h
        rep     movsw
        mov     sp,dx
        push    es
        pop     ds
        push    byte 0                  ; a plain ret finds INT 20h
        push    es
        push    word 100h
        xor     ax,ax
        xor     bx,bx
        xor     dx,dx
        xor     si,si
        xor     di,di
        xor     bp,bp
        retf
%endif

; al = the new choice
choose: mov     cl,[chosen]
        mov     [chosen],al
        call    line
        mov     cl,[chosen]
        call    line
        ret

; Draw line cl of the list. Keeps cl.
line:   mov     bl,07h
        cmp     cl,[chosen]
        jne     .plain
        mov     bl,70h
.plain: mov     al,cl
        add     al,'1'
        cmp     al,'9'
        jbe     .key
        add     al,'A'-'9'-1
.key:   mov     [key],al
        mov     dh,cl
        add     dh,FIRST_ROW
        mov     dl,3
        mov     si,key_text
        call    print
        mov     al,cl
        call    entry
        add     si,4
        ; and print it behind the key

; Print the text at si, up to a 0 byte, at row dh and column dl in color bl. Keeps cx.
print:  push    cx
.next:  mov     ah,02h
        mov     bh,0
        int     10h
        lodsb
        test    al,al
        jz      .end
        mov     ah,09h
        mov     cx,1
        int     10h
        inc     dl
        jmp     .next
.end:   pop     cx
        ret

; si = table entry al
entry:  mov     ah,TEXT+1+4
        mul     ah
        add     ax,table
        mov     si,ax
        ret

; al = switches of both joysticks that are pressed: 1 up, 2 down, 10h and 20h the buttons
joystick:
        push    cx
        mov     ah,1Fh                  ; Joystick / Mouse I/O
        int     0EEh
        mov     cl,ah
        call    .port
        xchg    al,cl
        call    .port
        or      al,cl
        pop     cx
        ret
.port:  not     al
        and     al,3Fh
        mov     ah,al
        and     ah,0Fh                  ; all four directions at once: that is a mouse
        cmp     ah,0Fh
        jne     .end
        and     al,30h
.end:   ret

%ifdef DISK
help        db 'Arrows and Enter, or its key. Esc: end',0
failed      db 'It does not start. Is the disk in? Press a key.',0
params      dw 0, 80h, 0, 5Ch, 0, 6Ch, 0    ; for DOS: no command line
%else
help        db 'Arrows and Enter, or its key. Esc: disk',0
%endif
small       db 'Needs the expansion unit',27h,'s memory.',0
key_text    db ' '
key         db '1  ',0
silence     times 26 db 0
cart        dw 0
tick        db 0
held        db 0
chosen      db 0

; makecart.py fills in the rest.
here        dw 0                        ; where this program is in the cartridge
count       db 0
heading     times TEXT+1 db 0
table:                                  ; for each: offset, words, title

%ifdef DISK
stack_end   equ $$+2000                 ; room for the table, and the stack
%endif
