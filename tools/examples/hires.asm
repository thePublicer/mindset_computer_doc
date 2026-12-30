; HIRES.COM: 640x400 with 4 colors on a Mindset II. For the disk of testdisk.py.
; Build:  yasm -f bin hires.asm -o hires.com      (nasm works too)
;
; The even lines are at B800:0 and the odd ones at A800:0, and a routine tells the BIOS in each frame
; which half comes next (see docs/graphics-vdp-gcp.md). That needs port 8200h, which we only know from
; the code of BIOS 2.10 and of PC Paintbrush II. So this picture has one word that is only in the even
; lines and one that is only in the odd lines. Who sees both has a port that works as we think.
;
; A schematic changed by hand chooses the half with the auxiliary output instead (see docs/mindset-ii.md).
; So a second picture leaves the port alone and switches that output about once a second. If the words
; take turns, the drawing shows how the machine was built.

        cpu     186
        org     100h

EVEN_   equ     0B800h
ODD_    equ     0A800h
SAMPLE  equ     37              ; ticks, about 2 seconds
SIZE    equ     10              ; dots for each dot of a letter
TURN    equ     16              ; ticks between two changes of the auxiliary output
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
        mov     ax,4000h        ; BIOS 2.10 answers 0A02h, 1.07 leaves ax alone
        int     0EEh
        cld
        push    cs
        pop     es
        mov     [version],ax
        cmp     ax,4000h
        jne     .two
        say     one_text
        call    get_key
        jmp     quit
.two:   say     intro
        call    get_key
        jz      quit
.look:  call    show
        mov     ax,3
        int     10h
        say     words_text
        mov     cl,4
        call    choose
        jz      quit
        jc      .look
        mov     [words],ax
        say     lines_text
        mov     cl,3
        call    choose
        jz      quit
        jc      .look
        mov     [slanted],ax
        say     flicker_text
        mov     cl,3
        call    choose
        jz      quit
        jc      .look
        mov     [flicker],ax
        mov     word [turns],4          ; not tried
        say     second_text
        call    get_key
        jz      .done
.other: call    show_second
        mov     ax,3
        int     10h
        say     turns_text
        mov     cl,4
        call    choose
        jz      .done
        jc      .other
        mov     [turns],ax
.done:  call    aux_off
        call    results
        say     end_text
        call    get_key
quit:   mov     ax,4C00h        ; the results stay on the screen: TEST.COM reads them there
        int     21h

; Wait for a digit from 1 to cl and give it back in ax, from 0. Zero flag: Esc. Carry: V, look again.
choose: push    cx
        call    get_key
        pop     cx
        jz      .end
        mov     ah,al
        or      ah,20h
        cmp     ah,'v'
        je      .again
        sub     al,'1'
        cmp     al,cl
        jae     choose
        push    ax
        add     al,'1'
        call    letter
        pop     ax
        xor     ah,ah
        or      cl,cl           ; neither zero nor carry
.end:   ret
.again: or      cl,cl
        stc
        ret

; ---------------------------------------------------------------- the picture

paint:  mov     ax,0004h                ; Set Screen Mode: 640x200, 4 colors
        int     0EFh
        mov     bx,palette
        mov     cx,4
        xor     dx,dx
        mov     ax,0A00h                ; Set Palette, from color 0
        int     0EFh
        cld
        jmp     draw

show:   call    paint
        call    count_parts
        push    cs
        pop     es
        xor     ax,ax
        mov     [halves],ax
        mov     [halves+2],ax
        mov     [twice],ax
        mov     byte [last],2
        mov     bx,frame
        mov     ah,0Fh                  ; Set Display Int Address
        int     0EFh
        mov     ax,0604h                ; Set Sync Mode: interlaced
        int     0EEh

        push    byte 40h
        pop     es
        call    next_tick               ; count the half pictures for two seconds
        cli
        push    word [halves]
        push    word [halves+2]
        push    word [twice]
        sti
        mov     cx,SAMPLE
.tick:  call    next_tick
        loop    .tick
        cli
        mov     bx,[twice]
        mov     dx,[halves+2]
        mov     ax,[halves]
        sti
        pop     cx
        sub     bx,cx
        pop     cx
        sub     dx,cx
        pop     cx
        sub     ax,cx
        mov     [seen_twice],bx
        mov     [seen_even],dx
        mov     [seen_odd],ax
        call    get_key

        xor     bx,bx
        mov     es,bx
        mov     ah,0Fh                  ; no routine any more
        int     0EFh
        mov     ax,4201h                ; the usual half of the memory, at once
        int     0EEh
        mov     ax,0600h                ; no interlacing
        int     0EEh
        cld
        push    cs
        pop     es
        ret

; The same picture with 200 lines from one half. Only the auxiliary output changes, until a key comes.
show_second:
        call    paint
        mov     ax,4201h                ; the usual half
        int     0EEh
        push    byte 40h
        pop     es
        mov     bl,0
.turn:  mov     al,bl
        mov     ah,32h                  ; Set Auxiliary Output Port
        int     0EEh
        xor     bl,1
        mov     cx,TURN
.tick:  call    next_tick
        loop    .tick
        mov     ah,1
        int     16h
        jz      .turn
        mov     ah,0                    ; take the key away
        int     16h
        call    aux_off
        cld
        push    cs
        pop     es
        ret

; As it is after switching on. The BIOS turns the value around, so 0 makes the chip's pin high. In the
; drawing that is the usual half of the memory. The socket gets the opposite of the pin.
aux_off:
        mov     ax,3200h
        int     0EEh
        ret

next_tick:
        mov     ax,[es:6Ch]
.wait:  cmp     ax,[es:6Ch]
        je      .wait
        ret

; The BIOS calls this in each frame. Bit 8 of ax = 0: show the odd lines next.
frame:  push    ax
        push    bx
        mov     bl,ah
        and     bx,1
        cmp     bl,[cs:last]
        jne     .other
        inc     word [cs:twice]
.other: mov     [cs:last],bl
        shl     bx,1
        inc     word [cs:halves+bx]
        test    ah,1
        mov     ax,4210h
        jz      .set
        inc     ax                      ; 4211h: the even lines
.set:   int     0EEh
        pop     bx
        pop     ax
        retf

; Is the screen memory really 128 KB? Write another number into each 32 KB, and read them back.
count_parts:
        push    es
        mov     bx,parts
        mov     cx,4
.write: mov     es,[bx]
        mov     [es:0],bx
        inc     bx
        inc     bx
        loop    .write
        mov     word [separate],0
        mov     bx,parts
        mov     cx,4
.read:  mov     es,[bx]
        cmp     [es:0],bx
        jne     .no
        inc     word [separate]
.no:    inc     bx
        inc     bx
        loop    .read
        pop     es
        ret

draw:   mov     ax,EVEN_                ; all black
        call    clear
        mov     ax,ODD_
        call    clear

        mov     dx,0                    ; a white frame, one dot wide
        call    whole_line
        mov     dx,399
        call    whole_line
        mov     dx,1
.side:  mov     cx,0
        mov     al,3
        call    dot
        mov     cx,639
        call    dot
        inc     dx
        cmp     dx,399
        jb      .side

        mov     dx,20                   ; the four colors next to each other, 140 dots each
.bars:  call    line_address
        add     di,10
        mov     bx,4
        xor     ax,ax
.bar:   mov     cx,35
        rep     stosb
        add     al,55h
        dec     bx
        jnz     .bar
        inc     dx
        cmp     dx,80
        jb      .bars

        mov     si,even_word            ; red, only in the even lines
        mov     bp,4
        mov     cx,24
        mov     dx,110
        mov     al,1
        call    word_
        mov     si,odd_word             ; green, only in the odd lines
        mov     bp,3
        mov     cx,376
        mov     dx,111
        mov     al,2
        call    word_

        mov     dx,210                  ; slanted lines: 4 dots across for 1 down
.slant: mov     cx,dx
        sub     cx,210
        shl     cx,2
        add     cx,20
        mov     bx,cx
.run:   mov     cx,bx
        mov     ah,4
.four:  cmp     cx,620
        jae     .out
        mov     al,3
        call    dot
        inc     cx
        dec     ah
        jnz     .four
.out:   add     bx,80
        cmp     bx,620
        jb      .run
        inc     dx
        cmp     dx,380
        jb      .slant
        ret

clear:  push    es
        mov     es,ax
        xor     di,di
        xor     ax,ax
        mov     cx,16000
        rep     stosw
        pop     es
        ret

whole_line:
        call    line_address
        mov     cx,80
        mov     ax,0FFFFh
        rep     stosw
        ret

; es:di = start of line dx. Changes bx.
line_address:
        mov     bx,EVEN_
        test    dl,1
        jz      .even
        mov     bx,ODD_
.even:  mov     es,bx
        mov     bx,dx
        shr     bx,1
        imul    di,bx,160
        ret

; Letters of 8 x 8 dots at si, bp of them, at cx, dx in color al. Only each second line is drawn.
word_:  mov     [color],al
        mov     [left],cx
        mov     bx,8                    ; rows
.row:   push    bx
        mov     ah,SIZE/2
.line:  mov     cx,[left]
        push    si
        mov     di,bp
.letter:
        mov     bl,[si]
        mov     bh,8
.bit:   push    di
        mov     di,SIZE
        shl     bl,1
        jnc     .skip
.wide:  mov     al,[color]
        call    dot
        inc     cx
        dec     di
        jnz     .wide
        jmp     short .done
.skip:  add     cx,di
.done:  pop     di
        dec     bh
        jnz     .bit
        add     si,8
        dec     di
        jnz     .letter
        pop     si
        inc     dx
        inc     dx
        dec     ah
        jnz     .line
        inc     si
        pop     bx
        dec     bx
        jnz     .row
        ret

; The dot at cx, dx gets color al. Keeps all registers.
dot:    pusha
        push    es
        call    line_address
        mov     bx,cx
        shr     bx,2
        add     di,bx
        and     cl,3                    ; the left one is in the highest bits
        shl     cl,1
        mov     ah,0C0h
        shr     ah,cl
        not     ah
        shl     al,6
        shr     al,cl
        and     [es:di],ah
        or      [es:di],al
        pop     es
        popa
        ret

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
        mov     ax,[version]
        call    hex4
        say     parts_text
        mov     ax,[separate]
        call    small
        say     frames_text
        mov     ax,[seen_even]
        call    small
        mov     ax,[seen_odd]
        call    small
        mov     ax,[seen_twice]
        call    small
        say     saw_words
        mov     bx,[words]
        shl     bx,1
        mov     si,[word_answers+bx]
        call    print
        say     saw_lines
        mov     bx,[slanted]
        shl     bx,1
        mov     si,[line_answers+bx]
        call    print
        say     saw_flicker
        mov     bx,[flicker]
        shl     bx,1
        mov     si,[flicker_answers+bx]
        call    print
        say     saw_turns
        mov     bx,[turns]
        shl     bx,1
        mov     si,[turn_answers+bx]
        call    print
        mov     si,works_text
        mov     ax,[words]
        or      ax,[slanted]
        jz      .say
        mov     si,fails_text
.say:   jmp     print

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

; ax without a sign, and spaces before it to make 4 characters
small:  pusha
        mov     di,digits_end
        mov     cx,4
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
        jcxz    .show
.space: mov     al,' '
        call    letter
        loop    .space
.show:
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

; ---------------------------------------------------------------- data

palette dw      0000h,0C007h,0A038h,0F1FFh
parts   dw      0A000h,0A800h,0B000h,0B800h
word_answers    dw both,only_even,only_odd,something
line_answers    dw straight,ragged,something
flicker_answers dw hardly,little,strongly
turn_answers    dw in_turns,only_even,only_odd,something,not_tried

even_word       db 0FEh,0C0h,0C0h,0F8h,0C0h,0C0h,0FEh,0        ; E
                db 0C6h,0C6h,0C6h,0C6h,0C6h,6Ch,38h,0          ; V
                db 0FEh,0C0h,0C0h,0F8h,0C0h,0C0h,0FEh,0        ; E
                db 0C6h,0E6h,0F6h,0DEh,0CEh,0C6h,0C6h,0        ; N
odd_word        db 7Ch,0C6h,0C6h,0C6h,0C6h,0C6h,7Ch,0          ; O
                db 0F8h,0CCh,0C6h,0C6h,0C6h,0CCh,0F8h,0        ; D
                db 0F8h,0CCh,0C6h,0C6h,0C6h,0CCh,0F8h,0

one_text        db '640x400 WITH 4 COLORS',13,10,13,10
                db 'This needs a Mindset II. This machine has no BIOS 2.10.',13,10,13,10
                db 'Any key: back',13,10,0
intro           db '640x400 WITH 4 COLORS',13,10,13,10
                db 'Can a Mindset II show 400 lines in 4 colors, in the way that we worked out?',13,10
                db 'You will see a picture. Please look at these three things:',13,10,13,10
                db '- Which big words are in the middle? There should be EVEN and ODD.',13,10
                db '- The slanted lines below: are they straight, or ragged like a comb?',13,10
                db '- Does the picture flicker?',13,10,13,10
                db 'A photo of it helps us a lot. Any key ends the picture after 2 seconds.',13,10,13,10
                db 'If the monitor does not show it, press Space, and then 4 and 3.',13,10,13,10
                db 'Any key: show the picture. Esc: back',13,10,0
words_text      db 'Which words did you see?',13,10,13,10
                db '1: EVEN and ODD. 2: only EVEN. 3: only ODD. 4: something else',13,10
                db 'V: show the picture again. Esc: stop',13,10,0
lines_text      db 13,10,13,10,'The slanted lines?',13,10,13,10
                db '1: straight. 2: ragged, like a comb or a saw. 3: something else',13,10,0
flicker_text    db 13,10,13,10,'Did it flicker?',13,10,13,10
                db '1: no, or hardly. 2: a little. 3: strongly',13,10,0
second_text     db 13,10,13,10,'One more picture. An old drawing does this with the AUX OUT socket at the',13,10
                db 'back. The program now switches that socket on and off, about once a second.',13,10
                db 'Unplug what you may have there. Please watch the big words for 5 seconds.',13,10,13,10
                db 'Any key: show the picture. Another key ends it. Esc: leave it out',13,10,0
turns_text      db 'Which words did you see?',13,10,13,10
                db '1: EVEN and ODD, in turns. 2: always EVEN. 3: always ODD. 4: something else',13,10
                db 'V: show the picture again. Esc: leave it out',13,10,0

title           db '640x400 WITH 4 COLORS',13,10,13,10,'BIOS call 40: ',0
parts_text      db 13,10,'Separate parts of screen memory, of 4:',0
frames_text     db 13,10,'Frames in 2 seconds, even, odd, the same twice:',0
saw_words       db 13,10,'Words: ',0
saw_lines       db 13,10,'Slanted lines: ',0
saw_flicker     db 13,10,'Flicker: ',0
saw_turns       db 13,10,'Auxiliary output: ',0
both            db 'EVEN and ODD',0
only_even       db 'only EVEN',0
only_odd        db 'only ODD',0
in_turns        db 'the words take turns',0
not_tried       db 'not tried',0
something       db 'something else',0
straight        db 'straight',0
ragged          db 'ragged',0
hardly          db 'hardly',0
little          db 'a little',0
strongly        db 'strongly',0
works_text      db 13,10,'Result: all 400 lines are there',13,10,0
fails_text      db 13,10,'Result: NOT THE PICTURE THAT WE EXPECTED',13,10,0
end_text        db 13,10,'Any key: end',0

digits          db '     '
digits_end      db 0

        align   2
end:                            ; what follows is not part of the file
        absolute end
cleared:
version         resw 1
separate        resw 1
halves          resw 2          ; frames with bit 8 = 0 and 1, since the picture appeared
twice           resw 1
last            resw 1
seen_even       resw 1
seen_odd        resw 1
seen_twice      resw 1
words           resw 1
slanted         resw 1
flicker         resw 1
turns           resw 1
left            resw 1
color           resw 1
cleared_end:
