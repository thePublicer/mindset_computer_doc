; TEST.COM: the menu of the test disk that testdisk.py makes.
; Build:  yasm -f bin testdisk.asm -o test.com      (nasm works too)
;
; It starts the other programs on the disk and writes what they show to RESULT.TXT. They need no
; change for that: this program takes over INT 16h, the keyboard. When a program waits for a key, its
; screen is complete. Then this one keeps the text on the screen and answers with the next key of a
; list, so nobody has to press anything.

        cpu     186
        org     100h

BUFFER  equ     24000           ; bytes of text between two visits to the disk
KEEP    equ     80h             ; with a key in a list: first keep the screen
ESC_    equ     27

%macro  say 1                   ; print a text that ends in $
        mov     dx,%1
        mov     ah,09h
        int     21h
%endmacro
%macro  log 1                   ; add a text that ends in $ to the results
        mov     si,%1
        call    add_text
%endmacro

start:  cld
        mov     sp,stack_end
        mov     bx,(stack_end-start+100h+15)/16
        mov     ah,4Ah          ; DOS: give back the memory that we do not need
        int     21h
        mov     ax,cs
        mov     [params+4],ax
        mov     [params+8],ax
        mov     [params+12],ax
        mov     word [filled],0
        mov     ax,3
        int     10h
        mov     dx,first_file   ; are we in the right place?
        mov     ax,3D00h
        int     21h
        jnc     .found
        say     lost_text
        jmp     exit
.found: mov     bx,ax
        mov     ah,3Eh
        int     21h
        log     head_text
        call    facts
        call    save            ; finds out right away if the disk is write-protected
        jc      exit

menu:   mov     ax,3
        int     10h
        say     menu_text
.key:   mov     ah,0
        int     16h
        cmp     al,ESC_
        je      quit
        sub     al,'1'
        cmp     al,8
        jae     .key
        cbw
        mov     bx,ax
        shl     bx,1
        push    bx
        call    [items+bx]
        pop     bx
        jc      menu            ; not done
        mov     bx,[marks+bx]
        mov     byte [bx],'*'
        jmp     menu

quit:   mov     ax,3
        int     10h
        say     bye_text
exit:   mov     ax,4C00h
        int     21h

items:  dw      automatic, look, programs, undocumented, note, mouse
        dw      keys_and_mouse, two
marks:  dw      mark1, mark2, mark3, mark4, mark5, mark6, mark7, mark8

; ---------------------------------------------------------------- the eight parts

automatic:
        mov     ax,3
        int     10h
        say     auto_text
        call    get_key
        cmp     al,ESC_
        je      .not
        mov     si,auto_list
        call    run_list
        mov     ax,3
        int     10h
        say     auto_end
        call    get_key
        clc
        ret
.not:   stc
        ret

undocumented:
        mov     ax,3
        int     10h
        say     danger_text
        call    get_key
        or      al,20h
        cmp     al,'y'
        je      .yes
        stc
        ret
.yes:   mov     si,danger_list
        call    run_list
        clc
        ret

; These ask for keys themselves, and their last screen goes to the results when they end.
keys_and_mouse:
        mov     si,keys_list
        jmp     short own_keys
two:    mov     si,two_list
        jmp     short own_keys
mouse:  mov     si,mouse_list
own_keys:
        call    run_list
        clc
        ret

; Start the programs of the list at si: file, title, keys.
run_list:
        cmp     word [si],0
        je      .end
        push    si
        mov     bx,si
        mov     dx,[bx]
        mov     ax,[bx+4]
        mov     [script],ax
        mov     byte [mode],1
        mov     si,[bx+2]
        call    run
        pop     si
        add     si,6
        jmp     run_list
.end:   ret

look:   mov     si,look_list
        jmp     short ask_list
programs:
        mov     si,program_list

; The same for programs that a person has to look at: file, title, first key or 0, question.
ask_list:
        cmp     word [si],0
        je      .end
        push    si
        mov     ax,3
        int     10h
        mov     bx,[si+2]
        call    show_line
        say     go_text
        call    get_key
        pop     si
        cmp     al,ESC_
        je      .stop
        push    si
        cmp     al,'s'          ; skip
        je      .next
        mov     bx,si
        mov     dx,[bx]
        mov     ax,[bx+4]
        mov     [script],ax
        mov     byte [mode],2
        or      ax,ax
        jnz     .start
        mov     byte [mode],0
.start: mov     si,[bx+2]
        call    run
        jc      .next
        call    question
.next:  pop     si
        add     si,6
        jmp     ask_list
.end:   clc
        ret
.stop:  stc
        ret

question:
        mov     ax,3
        int     10h
        say     right_text
        call    get_key
        or      al,20h
        mov     si,yes_text
        cmp     al,'y'
        je      .add
        mov     si,no_text
        cmp     al,'n'
        je      .wrong
        mov     si,unsure_text
.add:   call    add_text
        jmp     save
.wrong: call    add_text
        say     wrong_text
        jmp     short line

note:   mov     ax,3
        int     10h
        say     note_text
        log     note_title
line:   mov     byte [typed],76         ; DOS: forget earlier keys, then read a line
        mov     dx,typed
        mov     ax,0C0Ah
        int     21h
        mov     cl,[typed+1]
        xor     ch,ch
        mov     si,typed+2
        jcxz    .end
.next:  lodsb
        call    add_char
        loop    .next
.end:   log     line_end
        jmp     save

; ---------------------------------------------------------------- facts that no test shows

facts:  mov     ah,30h                  ; DOS version
        int     21h
        push    ax
        log     dos_text
        pop     ax
        or      al,al
        jnz     .dos
        log     none_text               ; minidos.asm says 0
        jmp     short .memory
.dos:   push    ax
        xor     ah,ah
        call    decimal
        mov     al,'.'
        call    add_char
        pop     ax
        mov     al,ah
        xor     ah,ah
        call    decimal
.memory:
        log     memory_text
        int     12h
        call    decimal
        log     equipment_text
        int     11h
        call    hex4

        log     rom_text                ; the ROM's segment, from the reset address
        mov     ax,0FFFFh
        mov     es,ax
        mov     ax,[es:000Ah]
        push    ax
        call    hex4
        log     sum_text
        pop     ax
        push    ds
        mov     ds,ax
        mov     cx,4000h                ; words: 32 KB
        cmp     ax,0F000h
        jne     .size
        mov     cx,8000h
.size:  xor     si,si
        xor     dx,dx
.sum:   lodsw
        rol     dx,1
        add     dx,ax
        loop    .sum
        pop     ds
        mov     ax,dx
        call    hex4
        log     tail_text
        mov     si,0
.tail:  mov     ax,0FFFFh
        mov     es,ax
        mov     al,[es:si]
        call    hex2
        mov     al,' '
        call    add_char
        inc     si
        cmp     si,16
        jb      .tail

        log     ports_text              ; how the BIOS answers for ports of a PC
        mov     dx,201h
        call    port
        log     port2_text
        mov     cx,4
.port:  mov     dx,3DAh
        call    port
        loop    .port
        log     line_end
        ret

port:   xor     ax,ax
        in      al,dx
        nop                             ; the BIOS answers with an interrupt
        nop
        nop
        call    hex2
        mov     al,' '
        jmp     add_char

; ---------------------------------------------------------------- starting a program

; dx = file, si = title, [mode] and [script] = what to do with the keyboard. Carry = not started.
run:    mov     [program],dx
        push    si
        log     star_text
        pop     si
        call    add_text
        log     line_end
        call    save                    ; so that it is on the disk even if the machine stops
        jc      .end
        mov     ax,3
        int     10h
        mov     byte [peeked],0
        mov     word [menu_at],0
        mov     word [menu_at+2],0
        mov     ax,3516h                ; DOS: get and set INT 16h
        int     21h
        mov     [old],bx
        mov     [old+2],es
        mov     dx,keyboard
        mov     ax,2516h
        int     21h
        push    cs
        pop     es
        mov     dx,[program]
        mov     bx,params
        mov     [our_sp],sp
        mov     ax,4B00h                ; DOS: run a program
        int     21h
        mov     bx,cs                   ; DOS 2 keeps no registers
        cli
        mov     ss,bx
        mov     sp,[cs:our_sp]
        sti
        mov     ds,bx
        mov     es,bx
        cld
        pushf
        push    ax
        lds     dx,[old]
        mov     ax,2516h
        int     21h
        push    cs
        pop     ds
        pop     ax
        popf
        jc      .failed
        cmp     byte [mode],1           ; a program that ends without waiting for a key
        jne     .good
        call    keep_screen
.good:  call    save
        clc
.end:   ret
.failed:
        push    ax
        log     fail_text
        pop     ax
        call    decimal
        log     line_end
        call    save
        mov     ax,3
        int     10h
        say     missing_text
        call    get_key
        stc
        ret

; INT 16h while another program runs.
keyboard:
        sti
        cmp     byte [cs:mode],0
        je      .pass
        cmp     ah,1
        je      .peek
        or      ah,ah
        jnz     .pass
        cmp     byte [cs:mode],1
        jne     .person
        cmp     byte [cs:peeked],0      ; it knows that a real key is there
        mov     byte [cs:peeked],0
        jne     .pass
        push    si
        mov     si,[cs:script]
        mov     al,[cs:si]
        or      al,al
        jnz     .more
        mov     al,ESC_                 ; the list is over: get out
        jmp     short .got
.more:  inc     word [cs:script]
        test    al,KEEP
        jz      .got
        and     al,7Fh
        call    keep_screen
.got:   mov     ah,0
        pop     si
        iret

; The first call is the program's own menu: choose a test there. When the same place asks again, the
; test is over: leave.
.person:
        push    bp
        mov     bp,sp
        push    bx
        mov     bx,[bp+2]
        cmp     word [cs:menu_at],0
        jne     .again
        mov     [cs:menu_at],bx
        mov     ax,[cs:script]
        jmp     short .answer
.again: cmp     bx,[cs:menu_at]
        mov     ax,ESC_
        je      .answer
        pop     bx
        pop     bp
        mov     ah,0
.pass:  jmp     far [cs:old]
.answer:
        pop     bx
        pop     bp
        iret

.peek:  pushf
        call    far [cs:old]
        mov     byte [cs:peeked],0
        jz      .none
        mov     byte [cs:peeked],1
        push    ax
        or      al,1                    ; not zero again
        pop     ax
.none:  sti
        retf    2                       ; with our flags

; Add the text on the screen to the results, without the spaces at the end. Keeps all registers.
keep_screen:
        pusha
        push    ds
        push    es
        push    cs
        pop     es
        cld
        push    byte 40h
        pop     ds
        mov     al,[49h]
        cmp     al,3
        jbe     .text
        push    cs
        pop     ds
        log     picture_text
        jmp     short .end
.text:  mov     dl,[4Ah]                ; characters in a line. BIOS 1.07 leaves something else in the
        xor     dh,dh                   ; byte behind it
        mov     si,[4Eh]                ; where the page starts
        push    cs
        pop     ds
        mov     word [blank_lines],0
        mov     cx,25
.line:  push    cx
        mov     bx,dx                   ; how long is this line?
.length:
        or      bx,bx
        jz      .empty
        dec     bx
        push    bx
        shl     bx,1
        call    character
        pop     bx
        cmp     al,' '
        je      .length
        inc     bx
.gap:   cmp     word [blank_lines],0    ; empty lines count only if something follows
        je      .copy
        dec     word [blank_lines]
        push    si
        log     line_end
        pop     si
        jmp     .gap
.copy:  mov     cx,bx
        xor     bx,bx
.next:  call    character
        call    add_char
        inc     bx
        inc     bx
        loop    .next
        push    si
        log     line_end
        pop     si
        jmp     short .down
.empty: inc     word [blank_lines]
.down:  add     si,dx
        add     si,dx
        pop     cx
        loop    .line
        log     line_end
.end:   pop     es
        pop     ds
        popa
        ret

; al = the character at screen address si+bx
character:
        push    ds
        push    word 0B800h
        pop     ds
        mov     al,[si+bx]
        pop     ds
        or      al,al
        jnz     .some
        mov     al,' '
.some:  cmp     al,' '
        jb      .odd
        cmp     al,'~'
        jbe     .end
.odd:   mov     al,'#'
.end:   ret

; ---------------------------------------------------------------- the results

add_text:
        lodsb
        cmp     al,'$'
        je      .end
        call    add_char
        jmp     add_text
.end:   ret

add_char:
        push    di
        mov     di,[filled]
        cmp     di,BUFFER
        jae     .full
        mov     [buffer+di],al
        inc     word [filled]
.full:  pop     di
        ret

decimal:                                ; ax as a decimal number
        pusha
        mov     bx,10
        xor     cx,cx
.divide:
        xor     dx,dx
        div     bx
        push    dx
        inc     cx
        or      ax,ax
        jnz     .divide
.digit: pop     ax
        add     al,'0'
        call    add_char
        loop    .digit
        popa
        ret

hex4:   xchg    al,ah
        call    hex2
        xchg    al,ah
hex2:   push    ax
        shr     al,4
        call    .digit
        pop     ax
        push    ax
        and     al,15
        call    .digit
        pop     ax
        ret
.digit: add     al,'0'
        cmp     al,'9'
        jbe     add_char
        add     al,7
        jmp     add_char

; Write the buffer to the end of RESULT.TXT. Carry = given up.
save:   mov     dx,result_file
        mov     ax,3D02h                ; DOS: open, for reading and writing
        int     21h
        jnc     .open
        xor     cx,cx
        mov     ah,3Ch                  ; or create
        int     21h
        jc      .trouble
.open:  mov     bx,ax
        xor     cx,cx
        xor     dx,dx
        mov     ax,4202h                ; go to the end
        int     21h
        mov     cx,[filled]
        mov     dx,buffer
        mov     ah,40h                  ; write
        int     21h
        pushf
        push    ax
        mov     ah,3Eh                  ; close
        int     21h
        pop     ax
        popf
        jc      .trouble
        cmp     ax,[filled]
        jne     .trouble
        mov     word [filled],0
        clc
        ret
.trouble:
        mov     ax,3
        int     10h
        say     trouble_text
        call    get_key
        cmp     al,ESC_
        jne     save
        stc
        ret

get_key:                                ; forget earlier keys, then wait for one
        mov     ah,1
        int     16h
        jz      .wait
        mov     ah,0
        int     16h
        jmp     get_key
.wait:  mov     ah,0
        int     16h
        ret

show_line:                              ; print the text at bx
        mov     dx,bx
        mov     ah,09h
        int     21h
        ret

; ---------------------------------------------------------------- what to start

auto_list:
        dw      settings_file, settings_title, no_keys
        dw      first_file, hw_title, hw_keys
        dw      accuracy_file, accuracy_title, accuracy_keys
        dw      cpu_file, cpu_title, speed_keys
        dw      speed_file, speed_title, speed_keys
        dw      0
danger_list:
        dw      accuracy_file, danger_title, danger_keys
        dw      0
mouse_list:
        dw      mouse_file, mouse_title, no_keys
        dw      0
keys_list:
        dw      keys_file, keys_title, no_keys
        dw      0
two_list:
        dw      hires_file, hires_title, no_keys
        dw      0
look_list:
        dw      first_file, look2, '2'
        dw      first_file, look3, '3'
        dw      first_file, look4, '4'
        dw      first_file, look5, '5'
        dw      first_file, look6, '6'
        dw      first_file, look7, '7'
        dw      0
program_list:
        dw      card_file, card_title, 0
        dw      ode_file, ode_title, 0
        dw      pointer_file, pointer_title, 0
        dw      catch_file, catch_title, 0
        dw      0

no_keys         db 0
hw_keys         db '1', KEEP|ESC_, ESC_, 0
accuracy_keys   db '1', KEEP|' ', '2', KEEP|' ', '3', KEEP|' ', '4', KEEP|' ', '5', KEEP|' '
                db '8', KEEP|' ', 's', KEEP|' ', ESC_, 0
danger_keys     db '6', 'y', KEEP|' ', '7', 'y', KEEP|' ', ESC_, 0
speed_keys      db KEEP|' ', KEEP|ESC_, 0

result_file     db 'RESULT.TXT',0
first_file      db 'HWTEST.COM',0
settings_file   db 'SETTINGS.COM',0
accuracy_file   db 'ACCURACY.COM',0
cpu_file        db 'CPUSPEED.COM',0
speed_file      db 'GFXSPEED.COM',0
card_file       db 'CARD.COM',0
ode_file        db 'ODE.COM',0
pointer_file    db 'POINTER.COM',0
mouse_file      db 'MOUSTEST.COM',0
keys_file       db 'KEYMOUSE.COM',0
hires_file      db 'HIRES.COM',0
catch_file      db 'CATCH.COM',0

settings_title  db 'Saved settings$'
hw_title        db 'Hardware$'
accuracy_title  db 'Accuracy$'
cpu_title       db 'Processor speed$'
speed_title     db 'Graphics speed$'
danger_title    db 'Undocumented behavior$'
look2           db 'Picture$'
look3           db 'Sound$'
look4           db 'Keyboard. Esc ends this test$'
look5           db 'Joystick and mouse$'
look6           db 'Disk drives$'
look7           db 'Lights on the front$'
card_title      db 'Test card: 16 color bars and patterns in a thin white frame. A key ends it$'
ode_title       db 'Ode to Joy, played by the sound chip$'
pointer_title   db 'A ball and a mouse pointer that must not flicker. Space: flicker. Esc: end$'
mouse_title     db 'Mouse$'
keys_title      db 'Keys and mouse$'
hires_title     db '640x400 with 4 colors$'
catch_title     db 'The game Star Catcher: arrow keys or joystick. Esc: end$'

menu_text       db 'MINDSET TEST DISK',13,10,13,10
                db 'The results go to RESULT.TXT on this disk.',13,10,13,10
mark1           db '  1  Automatic tests, about 4 minutes. Please start with this',13,10
mark2           db '  2  Picture, sound, keyboard, joystick, disks and lights',13,10
mark3           db '  3  Small programs to look at',13,10
mark4           db '  4  Undocumented behavior. This can stop the machine, so do it last',13,10
mark5           db '  5  Write a note, such as your model and monitor',13,10
mark6           db '  6  Mouse, if you have one: does slow movement get lost?',13,10
mark7           db '  7  Keys and mouse, if you have one: do keys get lost?',13,10
mark8           db '  8  Mindset II only: a picture of 640x400 with 4 colors',13,10,13,10
                db 'Esc  End',13,10,'$'
lost_text       db 'HWTEST.COM is not here. Go to the drive with the test disk first,',13,10
                db 'for example B: and Enter, then type TEST.',13,10,'$'
auto_text       db 'AUTOMATIC TESTS',13,10,13,10
                db 'This takes about 4 minutes. The screen will flicker and show patterns.',13,10
                db 'You have to do only two things:',13,10,13,10
                db '- Leave a disk in drive A. Nothing is written to it unless it is this one.',13,10
                db '- Hold the space bar for two seconds when the screen asks for it.',13,10,13,10
                db 'Do not switch off in between: one test sets the clock and puts it back.',13,10
                db 'Press no other keys. Any key: start. Esc: back',13,10,'$'
auto_end        db 'The automatic tests are done, and the results are saved. Thank you!',13,10,13,10
                db 'Any key: back to the menu$'
danger_text     db 'UNDOCUMENTED BEHAVIOR',13,10,13,10
                db 'This tries things that no manual describes. It can stop the machine. Then',13,10
                db 'switch it off and on. Your earlier results are already saved.',13,10,13,10
                db 'Y: start. Any other key: back$'
go_text         db 13,10,13,10,'Any key: start. S: skip. Esc: back to the menu$'
right_text      db 'Was everything right?',13,10,13,10
                db 'Y: yes. N: no. Any other key: not sure$'
wrong_text      db 13,10,13,10,'What was wrong? Type one line, then Enter:',13,10,'$'
note_text       db 'Type one line, then Enter. For example: M1001, composite TV, 256 KB',13,10,'$'
trouble_text    db 'Cannot write RESULT.TXT. Is the test disk in its drive, not full and not',13,10
                db 'write-protected?',13,10,13,10
                db 'Any key: try again. Esc: give up$'
missing_text    db 'The program did not start. Is the test disk still in its drive?',13,10
                db 'Any key: go on$'
bye_text        db 'Your results are in RESULT.TXT on this disk. Thank you!',13,10,'$'

head_text       db '==== Mindset test disk, version 9 ====',13,10,'$'
star_text       db 13,10,'**** $'
note_title      db 13,10,'**** Note',13,10,'$'
yes_text        db 'Seen: right',13,10,'$'
no_text         db 'Seen: WRONG. $'
unsure_text     db 'Seen: not sure',13,10,'$'
fail_text       db 'Did not start, DOS error $'
picture_text    db '(a picture)',13,10,'$'
dos_text        db 'DOS $'
none_text       db 'none, started from this disk$'
memory_text     db 13,10,'Memory (KB): $'
equipment_text  db 13,10,'Equipment: $'
rom_text        db 13,10,'BIOS at $'
sum_text        db ', sum $'
tail_text       db 13,10,'Last bytes: $'
ports_text      db 13,10,'Port 201: $'
port2_text      db ' Port 3DA: $'
line_end        db 13,10,'$'

mode            db 0            ; keyboard: 0 = leave it alone, 1 = from a list, 2 = one key and then a person
peeked          db 0
        align   2
params          dw 0            ; for DOS: same environment, command line, two file control blocks
                dw no_command,0, 5Ch,0, 6Ch,0
no_command      db 0,13

        align   2
end:                            ; what follows is not part of the file
        absolute end
script          resw 1
menu_at         resw 2
old             resw 2
our_sp          resw 1
program         resw 1
filled          resw 1
blank_lines     resw 1
typed           resb 80
buffer          resb BUFFER
stack           resb 512
stack_end:
