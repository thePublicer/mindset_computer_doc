; Measures how fast a Mindset reads its cartridges, with and without the wait state, and whether
; the chips keep up. cartspeed.py writes it as a .COM or as a cartridge. It runs in RAM either way.
; Build:  yasm -f bin cartspeed.asm -o cartspeed.com      (nasm works too)

        cpu     186
        org     100h

FRAMES  equ     60                      ; one second for each measurement

start:  cld
        mov     dx,title
        call    print
        mov     ax,350Dh                ; count frames
        int     21h
        mov     [old],bx
        mov     [old+2],es
        mov     dx,on_frame
        mov     ax,250Dh
        int     21h

        mov     word [window],0        ; what everything is compared with
        mov     dx,ram_text
        call    print
        call    speed
        call    show_speed
        mov     word [window],0F800h
        mov     dx,rom_text
        call    print
        call    speed
        call    show_speed
        mov     word [window],0B800h
        mov     dx,vram_text
        call    print
        call    speed
        call    show_speed
        push    cs
        pop     word [code+2]
        mov     word [code],mixture
        call    run_code
        mov     [ram_code],ax

        mov     al,0
        call    cartridge
        mov     al,1
        call    cartridge

        push    ds
        lds     dx,[old]
        mov     ax,250Dh
        int     21h
        pop     ds
        mov     dx,end_text
        call    print
        mov     ax,0C08h                ; wait for a key, so that a cartridge shows its results
        int     21h
        mov     ax,4C00h
        int     21h

on_frame:
        inc     word [cs:frames]
        jmp     far [cs:old]

; ---------------------------------------------------------------- one slot, 0 or 1 in al

cartridge:
        mov     [slot],al
        add     al,'1'
        mov     [slot_digit],al
        mov     dx,slot_text
        call    print
        mov     ax,8000h
        cmp     byte [slot],0
        je      .segment
        mov     ax,0C000h
.segment:
        mov     [window],ax
        call    status                  ; let the BIOS set the wait state the header asks for
        mov     es,[window]
        cmp     word [es:0],'AD'
        mov     dx,none_text
        je      .there
        jmp     print
.there:
        mov     al,[es:4]               ; size of the first half in 4 KB units
        and     ax,3Fh
        jnz     .size
        inc     ax
.size:  cmp     ax,16
        jbe     .small
        mov     ax,16
.small: shl     ax,11
        mov     [words],ax
        mov     dx,asks_text
        call    print
        mov     al,[es:2]
        shr     al,5
        and     al,1
        add     al,'0'
        call    putc
        mov     dx,line_text
        call    print

        mov     bl,1                    ; what is right: read slowly
        call    set_wait
        call    add_up
        mov     [good],ax
        test    ax,ax
        jz      .sum_ok
        mov     dx,sum_text
        call    print
.sum_ok:
        mov     bl,0
        mov     dx,fast_text
        call    one_speed
        mov     bl,1
        mov     dx,slow_text
        call    one_speed

        ; Put the BIOS's choice back. The status call reads the header again.
status: mov     ah,14h
        mov     al,[slot]
        push    ds
        int     0EEh
        pop     ds
        ret

; Read speed, errors and code speed with wait state bl. Nothing is printed until the wait state is
; back on: in a cartridge, even the DOS calls are code in the chips under test.
one_speed:
        push    dx
        call    set_wait
        pop     dx
        jnc     .answered
        mov     dx,mcu_text
        jmp     print
.answered:
        push    dx
        call    speed
        mov     [read_speed],ax
        call    errors
        mov     word [code_speed],0
        cmp     word [wrong],0          ; running wrong bytes would crash
        jne     .show
        call    find_code
        jnc     .show
        call    run_code
        mov     bx,100                  ; percent of the speed in RAM
        mul     bx
        mov     bx,[ram_code]
        shr     bx,1
        add     ax,bx
        adc     dx,0
        div     word [ram_code]
        mov     [code_speed],ax
.show:  mov     bl,1
        call    set_wait
        pop     dx
        call    print
        mov     ax,[read_speed]
        call    show_speed
        mov     dx,code_text
        cmp     word [code_speed],0
        je      .errors
        call    print
        mov     ax,[code_speed]
        call    show_number
        mov     dx,percent_text
        call    print
.errors:
        mov     dx,wrong_text
        call    print
        mov     ax,[wrong]
        call    show_number
        mov     dx,of_text
        call    print
        mov     ax,[passes]
        call    show_number
        mov     dx,line_text
        jmp     print

; ---------------------------------------------------------------- measuring

; Start a second at the start of a frame.
begin:  mov     ax,[frames]
.same:  cmp     ax,[frames]
        je      .same
        mov     word [frames],0
        ret

; ax = KB read from [window] in one second, a word at a time as fast as the CPU can.
speed:  call    begin
        xor     bx,bx
        mov     dx,[window]
.block: push    ds
        mov     ds,dx
        xor     si,si
        mov     cx,512
        rep     lodsw
        pop     ds
        inc     bx
        cmp     word [frames],FRAMES
        jb      .block
        mov     ax,bx
        ret

; ax = the sum of the words in the first half of the cartridge
add_up: push    ds
        mov     cx,[words]
        mov     ds,[window]
        xor     si,si
        xor     dx,dx
.word:  lodsw
        add     dx,ax
        loop    .word
        pop     ds
        mov     ax,dx
        ret

; Read the cartridge again and again for two seconds and count how often the sum was wrong.
errors: call    begin
        mov     word [passes],0
        mov     word [wrong],0
.pass:  call    add_up
        inc     word [passes]
        cmp     ax,[good]
        je      .right
        inc     word [wrong]
.right: cmp     word [frames],2*FRAMES
        jb      .pass
        ret

; Is a copy of the routine below in the cartridge? It is in the one that cartspeed.py makes.
; Carry set and [code] = its address if so.
find_code:
        push    word [window]
        pop     word [code+2]
        mov     es,[window]
        xor     bx,bx
.try:   mov     si,mixture
        mov     di,bx
        mov     cx,mixture_end-mixture
        repe    cmpsb
        je      .found
        inc     bx
        cmp     bx,3F00h
        jb      .try
        clc
        ret
.found: mov     [code],bx
        stc
        ret

run_code:
        call    begin
        xor     ax,ax
        call    far [code]
        ret

; Everyday instructions, for one second. It runs at any address and counts its rounds in ax.
mixture:
%rep 4
        mov     bx,1234h
        add     bx,[frames]
        mov     cx,bx
        shl     cx,2
        xor     cx,5555h
        push    cx
        pop     dx
        cmp     dx,bx
        je      $+3
        nop
        mov     [scratch],dx
        and     dx,0FF0h
        sub     bx,dx
%endrep
        inc     ax
        cmp     word [frames],FRAMES
        jae     .end
        jmp     near mixture
.end:   retf
mixture_end:

; ---------------------------------------------------------------- the wait state

; bl = 0 or 1. The System MCU's output P2.3 switches it for both slots. Carry = no answer.
; Always runs from RAM: code in a cartridge could stop here if its chips are too slow.
set_wait:
        mov     dx,0FF28h               ; keep the keyboard out, as the BIOS does
        in      ax,dx
        push    ax
        or      al,80h
        out     dx,ax
        mov     al,1
        call    get
        jc      .end
        and     ah,0F7h
        test    bl,bl
        jz      .put
        or      ah,8
.put:   mov     al,1
        call    put
        jc      .end
        mov     al,1                    ; the BIOS sends it twice, too
        call    put
.end:   pop     ax
        mov     dx,0FF28h
        out     dx,ax
        ret

; Send command al to the System MCU. get: the answer in ah. put: then send ah.
; Carry = no answer. Memory refresh is an interrupt and must go on, so this raises the priority
; mask instead of using cli.
get:    push    bx
        mov     bl,8                    ; wait until the answer is in
        jmp     short talk
put:    push    bx
        mov     bl,0Ah                  ; wait until the command was taken
talk:   push    cx
        push    dx
        mov     bh,al
        mov     cx,ax                   ; ch = the byte to send
        mov     dx,0FF2Ah               ; 80186 interrupt priority mask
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
        pop     bx                      ; keep the carry flag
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

; ---------------------------------------------------------------- text

show_speed:
        call    show_number
        mov     dx,kbs_text
print:  mov     ah,9
        int     21h
        ret

putc:   mov     dl,al
        mov     ah,2
        int     21h
        ret

; ax as a decimal number, at least five places wide
show_number:
        mov     di,number+5
        mov     bx,10
.digit: xor     dx,dx
        div     bx
        add     dl,'0'
        dec     di
        mov     [di],dl
        test    ax,ax
        jnz     .digit
.blank: cmp     di,number
        je      .print
        dec     di
        mov     byte [di],' '
        jmp     .blank
.print: mov     dx,number
        jmp     print

number      db '     $'
title       db 'CARTRIDGE SPEED',13,10,13,10,'$'
ram_text    db 'RAM            $'
rom_text    db 'BIOS ROM       $'
vram_text   db 'Display memory $'
kbs_text    db ' KB/s',13,10,'$'
slot_text   db 13,10,'Cartridge '
slot_digit  db '1: $'
none_text   db 'none',13,10,'$'
asks_text   db 'asks for wait states: $'
sum_text    db 'Its checksum is wrong.',13,10,'$'
fast_text   db ' No wait: read$'
slow_text   db ' 1 wait:  read$'
of_text     db ' of$'
wrong_text  db '          bad $'
code_text   db '          code$'
percent_text db '% of RAM speed',13,10,'$'
line_text   db 13,10,'$'
mcu_text    db ' the System MCU does not answer',13,10,'$'
end_text    db 13,10,'Press a key.$'

frames      dw 0
old         dw 0,0
code        dw 0,0
window      dw 0
words       dw 0
good        dw 0
passes      dw 0
wrong       dw 0
ram_code    dw 1
read_speed  dw 0
code_speed  dw 0
scratch     dw 0
slot        db 0
