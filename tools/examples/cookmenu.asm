; COOK.COM, the menu of the cookbook disk that cookdisk.py makes: run an example, or read its source.
; Build:  yasm -f bin cookmenu.asm -o cookmenu.com      (nasm works too)
;
; cookdisk.py adds a table at the end, with the names, hints and sources. The examples are programs of
; their own: DOS, or the small MINIDOS.SYS of the disk, starts them.

        cpu     186
        org     100h

FIRST_ROW   equ 2                       ; of the list
HINT_ROW    equ 20
PAGE_LINES  equ 23                      ; of a source on the screen
ERASES      equ 1                       ; flag of an example: ask first

; an entry of the table
FILE    equ 0                           ; all are addresses, of texts that end with a 0
TITLE   equ 2
HINT    equ 4
ASM_    equ 6
C_      equ 8
FLAGS   equ 10
ENTRY   equ 12

start:  cld
        mov     bx,cs                   ; not over the table: the stack is behind it
        mov     ax,[stack_end]
        cli
        mov     ss,bx
        mov     sp,ax
        sti
        mov     bx,ax
        add     bx,15
        mov     cl,4
        shr     bx,cl
        mov     ah,4Ah                  ; DOS: give back the memory that we do not need
        int     21h

again:  xor     bx,bx                   ; an example may have left something behind
        mov     es,bx
        mov     ah,0Fh                  ; Set Display Int Address: none
        int     0EFh
        push    ds
        pop     es
        mov     si,silence
        mov     ax,2501h                ; Set Sound Registers
        mov     bx,0FFFFh
        xor     cx,cx
        int     0EEh
        mov     ax,3800h                ; beeper off
        int     0EEh
list:   call    clear
        mov     dx,0002h
        mov     si,heading
        mov     bl,0Fh
        call    print
        xor     cx,cx
.next:  call    line
        inc     cx
        cmp     cl,[count]
        jb      .next
        mov     dx,1702h
        mov     si,help
        mov     bl,07h
        call    print
        call    hint

wait_key:
        xor     ah,ah
        int     16h
        cmp     al,27
        jne     .arrows
        call    clear
        mov     ah,01h                  ; the cursor again
        mov     cx,0607h
        int     10h
        mov     ax,4C00h
        int     21h
.arrows:
        cmp     al,13
        je      run
        cmp     al,' '
        je      run
        cmp     ah,48h
        je      .up
        cmp     ah,50h
        je      .down
        mov     bx,ASM_
        or      al,20h
        cmp     al,'a'
        je      .read
        mov     bx,C_
        cmp     al,'c'
        jne     wait_key
.read:  call    entry
        mov     si,[si+bx]
        call    view
        jmp     list
.up:    mov     al,[chosen]
        dec     al
        jns     .choose
        mov     al,[count]
        dec     al
        jmp     short .choose
.down:  mov     al,[chosen]
        inc     ax
        cmp     al,[count]
        jb      .choose
        mov     al,0
.choose:
        mov     cl,[chosen]
        mov     [chosen],al
        call    line
        mov     cl,[chosen]
        call    line
        call    hint
        jmp     wait_key

; ---------------------------------------------------------------- start an example

run:    call    entry
        test    byte [si+FLAGS],ERASES
        jz      .start
        push    si
        mov     dx,HINT_ROW*256+2
        call    blank
        mov     si,ask
        mov     bl,0Fh
        call    print
        pop     si
        xor     ah,ah
        int     16h
        or      al,20h
        cmp     al,'y'
        je      .start
        call    hint
        jmp     wait_key
.start: mov     dx,[si+FILE]
        mov     ax,cs
        mov     [params+4],ax
        mov     [params+8],ax
        mov     [params+12],ax
        push    ds
        pop     es
        mov     bx,params
        mov     ax,4B00h                ; DOS: run a program
        int     21h
        mov     bx,cs                   ; DOS 2 keeps no registers
        mov     ds,bx
        mov     es,bx
        cli
        mov     ss,bx
        mov     sp,[stack_end]
        sti
        cld
        jnc     .back
        mov     dx,HINT_ROW*256+2
        call    blank
        mov     si,failed
        mov     bl,0Fh
        call    print
        xor     ah,ah
        int     16h
.back:  jmp     again

; ---------------------------------------------------------------- show the source at si

view:   mov     [text],si
        xor     ax,ax
        mov     [top],ax
.count: inc     ax                      ; its lines
        call    next_line
        cmp     byte [si],0
        jne     .count
        sub     ax,PAGE_LINES           ; the last line that can be at the top
        jns     .long
        xor     ax,ax
.long:  mov     [last],ax
.page:  call    clear
        mov     dx,1802h
        mov     si,view_help
        mov     bl,70h
        call    print
        xor     cx,cx
.line:  call    source_line
        inc     cx
        cmp     cx,PAGE_LINES
        jb      .line
.key:   xor     ah,ah
        int     16h
        cmp     al,27
        je      .end
        cmp     al,' '
        je      .page_down
        cmp     ah,51h
        je      .page_down
        cmp     ah,49h
        je      .page_up
        cmp     ah,50h
        je      .down
        cmp     ah,48h
        jne     .key
        cmp     word [top],0
        je      .key
        dec     word [top]
        mov     ah,07h
        call    scroll
        xor     cx,cx
        jmp     short .one
.down:  mov     ax,[top]
        cmp     ax,[last]
        je      .key
        inc     word [top]
        mov     ah,06h
        call    scroll
        mov     cx,PAGE_LINES-1
.one:   call    source_line
        jmp     .key
.page_down:
        mov     ax,[top]
        cmp     ax,[last]
        je      .key
        add     ax,PAGE_LINES-1
        cmp     ax,[last]
        jbe     .jump
        mov     ax,[last]
.jump:  mov     [top],ax
        jmp     .page
.page_up:
        mov     ax,[top]
        or      ax,ax
        jz      .key
        sub     ax,PAGE_LINES-1
        jns     .jump
        xor     ax,ax
        jmp     .jump
.end:   ret

; Print line [top]+cx of the source on row cx. Keeps cx.
source_line:
        push    cx
        mov     si,[text]
        mov     dh,cl
        mov     dl,0
        add     cx,[top]
        jcxz    .here
.skip:  cmp     byte [si],0
        je      .end                    ; a short text ends before the page does
        call    next_line
        loop    .skip
.here:  mov     bl,07h
        call    print
.end:   pop     cx
        ret

next_line:                              ; si = the line after the one at si
        push    ax
.next:  lodsb
        cmp     al,10
        je      .end
        cmp     al,0
        jne     .next
        dec     si
.end:   pop     ax
        ret

; ---------------------------------------------------------------- the screen

clear:  mov     ax,3
        int     10h
        mov     ah,01h                  ; no cursor
        mov     cx,2000h
        int     10h
        ret

scroll: mov     al,1                    ; the page by one line, up (ah = 6) or down (7)
        mov     bh,07h
        xor     cx,cx
        mov     dx,(PAGE_LINES-1)*256+79
        int     10h
        ret

blank:  push    dx                      ; empty the row dh
        mov     ax,0600h
        mov     bh,07h
        mov     ch,dh
        mov     cl,0
        mov     dl,79
        int     10h
        pop     dx
        ret

hint:   mov     dx,HINT_ROW*256+2       ; what the chosen example does
        call    blank
        call    entry
        mov     si,[si+HINT]
        mov     bl,07h
        jmp     print

entry:  mov     al,[chosen]             ; si = its place in the table
        mov     ah,ENTRY
        mul     ah
        add     ax,table
        mov     si,ax
        ret

line:   push    cx                      ; line cl of the list. Keeps cx
        mov     bl,07h
        cmp     cl,[chosen]
        jne     .plain
        mov     bl,70h
.plain: mov     al,ENTRY
        mul     cl
        add     ax,table+TITLE
        mov     si,ax
        mov     si,[si]
        mov     dh,cl
        add     dh,FIRST_ROW
        mov     dl,2
        call    print
        pop     cx
        ret

; Print the text at si, up to a 0 or the end of the line, at row dh and column dl in color bl.
print:  push    cx
        mov     bh,0
        mov     ah,02h
        int     10h
        mov     di,si
        xor     cx,cx
.next:  mov     al,[di]
        cmp     al,0
        je      .end
        cmp     al,10
        je      .end
        inc     di
        inc     cx
        jmp     .next
.end:   jcxz    .none
        mov     ah,01h                  ; Write TTY String with Attributes
        int     0EEh
.none:  pop     cx
        ret

heading     db 'MINDSET COOKBOOK',0
help        db 'Up, Down   Enter: run it   A: read it in assembly   C: in C   Esc: end',0
view_help   db ' Up, Down, PgUp, PgDn   Esc: back ',0
ask         db 'This ERASES the RAM cartridge in the right slot. Start it? Y / N',0
failed      db 'It does not start. Is the disk in? Press a key.',0
params      dw 0, 80h, 0, 5Ch, 0, 6Ch, 0    ; for DOS: no command line
silence     times 26 db 0
chosen      db 0
text        dw 0
top         dw 0
last        dw 0

; cookdisk.py fills in the rest.
stack_end   dw 0                        ; behind all texts
count       db 0
table:
