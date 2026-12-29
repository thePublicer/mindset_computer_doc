; Measures how long the graphics calls of the BIOS (INT EFh) take, in all seven screen modes.
; gfxspeed.py writes it as a .COM or as a cartridge.
; Build:  yasm -f bin gfxspeed.asm -o gfxspeed.com      (nasm works too)
;
; Everything is measured twice: how long one call after the other takes, and how long a call keeps
; the processor busy. A call often returns while the graphics chip is still drawing.

        cpu     186
        org     100h

TIMER       equ 0FF50h                  ; 80186 timer 0: counts 65217 times a second
MODES       equ 7
LONG_ENOUGH equ 11000                   ; timer counts for each measurement: 1/6 second

%macro  gfx 1                           ; a call of the graphics BIOS
        mov     ah,%1
        int     0EFh
%endmacro

start:  cld
        push    byte 40h
        pop     es
        mov     dx,TIMER+2
        in      ax,dx
        mov     [timer_top],ax
        push    ds
        pop     es
        mov     di,pattern              ; something to draw: no color 0, for the worst case
        mov     cx,4000
        mov     ax,0EEBBh
        rep     stosw
        call    make_lists

        mov     byte [mode],0
.mode:  call    set_mode
        mov     word [routine],nothing     ; what measuring itself costs
        mov     word [overhead],0
        mov     word [overhead+2],0
        call    chain
        mov     [overhead],ax
        call    single
        mov     [overhead+2],ax
        mov     bx,tests
.test:  push    bx
        call    set_mode                ; also puts back everything a test has changed
        pop     bx
        push    bx
        mov     ax,[bx]
        mov     [routine],ax
        call    [bx+2]                  ; its preparation
        call    chain
        call    keep
        mov     [bx],ax
        call    single
        call    keep
        mov     [bx+tests_end-tests],ax
        pop     bx
        add     bx,TEST_SIZE
        cmp     bx,tests_end
        jb      .test
        mov     ah,1                    ; Esc stops
        int     16h
        jz      .go_on
        xor     ah,ah
        int     16h
        cmp     al,27
        je      quit
.go_on: inc     byte [mode]
        cmp     byte [mode],MODES
        jb      .mode

.show:  mov     dx,title_chain
        mov     bp,results
        call    table
        cmp     al,27
        je      quit
        mov     dx,title_single
        mov     bp,results+tests_end-tests
        call    table
        cmp     al,27
        jne     .show
quit:   mov     ax,3
        int     10h
        mov     ax,4C00h
        int     21h

; ax = microseconds for the test at [sp+2]. Gives bx = where to keep it.
keep:   mov     bp,sp
        mov     bx,[bp+2]
        sub     bx,tests
        mov     cl,[mode]
        xor     ch,ch
        shl     cx,1
        add     bx,cx
        add     bx,results
        ret

; ---------------------------------------------------------------- measuring

; ax = timer counts, modulo 65536
now:    push    dx
        push    es
        push    byte 40h
        pop     es
.again: mov     dx,TIMER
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
        ret

; One call after the other, until the last one is really done.
; ax = tenths of a microsecond for [overhead], or microseconds for each thing drawn
chain:  mov     word [calls],0
        call    wait_gcp
        call    now
        mov     [began],ax
.next:  call    [routine]
        inc     word [calls]
        call    now
        sub     ax,[began]
        cmp     ax,LONG_ENOUGH
        jb      .next
        call    wait_gcp
        call    now
        sub     ax,[began]
        mov     bx,[overhead]
        jmp     short average

; Only until the call returns, with the graphics chip idle before.
single: mov     word [calls],0
        mov     word [total],0
        call    now
        mov     [began],ax
.next:  call    wait_gcp
        call    now
        push    ax
        call    [routine]
        call    now
        pop     dx
        sub     ax,dx
        add     [total],ax
        inc     word [calls]
        call    now
        sub     ax,[began]
        cmp     ax,LONG_ENOUGH
        jb      .next
        mov     ax,[total]
        mov     bx,[overhead+2]

; ax = timer counts for [calls] calls, bx = tenths of a microsecond to take off each
average:
        mov     cx,460                  ; a count is 46/3 microseconds
        mul     cx
        mov     cx,3
        call    divide
        mov     cx,[calls]
        call    divide
        sub     ax,bx
        sbb     dx,0
        jnc     .more
        xor     ax,ax
        cwd
.more:  cmp     word [routine],nothing
        je      .end
        mov     cx,10                   ; tenths are only for the overhead
        call    divide
        mov     bp,sp                   ; the test's table entry is on the stack
        mov     bx,[bp+2]
        mov     cl,[bx+4]
        xor     ch,ch
        push    cx
        shr     cx,1                    ; to the nearest
        add     ax,cx
        adc     dx,0
        pop     cx
        call    divide
.end:   ret

; dx:ax / cx
divide: push    bx
        mov     bx,ax
        mov     ax,dx
        xor     dx,dx
        div     cx
        xchg    ax,bx
        div     cx
        mov     dx,bx
        pop     bx
        ret

wait_gcp:
        push    bx
        gfx     18h                     ; GCP Wait
        pop     bx
nothing:
        ret

; ---------------------------------------------------------------- preparing

set_mode:
        mov     al,[mode]
        gfx     00h                     ; Set Screen Mode
        gfx     01h                     ; Get Screen Mode
        mov     [bpp],cx
        mov     ax,320
        cmp     byte [mode],3
        jb      .width
        cmp     byte [mode],5
        je      .width
        mov     ax,640
.width: mul     cx
        shr     ax,3
        mov     [screen_row],ax
        mov     ax,cx
        shl     ax,1
        mov     [sprite+4],ax           ; bytes in a row of 16 dots
        mov     [sprite_odd+4],ax
        mov     di,sprites
        mov     cx,32
.each:  mov     [di+4],ax
        add     di,20
        loop    .each
        mov     cx,10
        mul     cx
        mov     [picture+4],ax          ; and of 160
        mov     ax,[screen_row]
        mov     [scroll+4],ax
        mov     ax,[bpp]                ; the font: 32 characters of 8 dots in one row
        shl     ax,5
        mov     [font+6],ax
        mov     [font+10],ds
        mov     bx,font
        gfx     1Fh                     ; Set Font Pointer
        ret

make_lists:
        mov     [sprite+2],ds
        mov     [sprite_odd+2],ds
        mov     [picture+2],ds
        mov     [text+8],ds
        mov     di,points
        mov     cx,64
        mov     ax,10
.point: stosw
        stosw
        add     ax,2
        loop    .point
        mov     di,sprites              ; 32 sprites, 8 in a row
        xor     bx,bx
.next:  mov     si,sprite
        push    di
        mov     cx,10
        rep     movsw
        pop     di
        mov     ax,bx
        and     ax,7
        shl     ax,5
        mov     [di+10],ax
        mov     ax,bx
        and     ax,18h
        shl     ax,2
        mov     [di+12],ax
        add     di,20
        inc     bx
        cmp     bx,32
        jb      .next
        ret

transparent:
        mov     bx,0100h
        gfx     02h                     ; Set Transfer Mode
        ret

small_clip:
        mov     si,100                  ; left, right, top, bottom
        mov     di,159
        mov     cx,50
        mov     dx,99
        gfx     14h                     ; Set Clip Rectangle
        ret

; ---------------------------------------------------------------- the tests

%macro  origin 0
        xor     si,si
        xor     di,di
        mov     al,1                    ; BLT ID
%endmacro

t_empty:
        gfx     01h                     ; Get Screen Mode
        ret
t_point:
        mov     cx,1
        jmp     short points_
t_points:
        mov     cx,64
points_: origin
        mov     bx,points
        mov     dh,0FFh                 ; the color
        gfx     0Ch                     ; BLT Polypoint
        ret
t_across:
        mov     bx,across
        jmp     short line
t_down: mov     bx,down
        jmp     short line
t_slanted:
        mov     bx,slanted
line:   origin
        mov     cx,2
        mov     dx,0FF01h               ; dh = the color, dl = 1: one line for two points
        gfx     0Dh                     ; BLT Polyline
        ret
t_box:  mov     bx,box
        jmp     short boxes
t_big_box:
        mov     bx,big_box
boxes:  origin
        mov     cx,1
        gfx     09h                     ; BLT Copy Word
        ret
t_screen:
        mov     bx,0AAAAh
        gfx     1Eh                     ; Fill Dest Buffer
        ret
t_sprite:
        mov     bx,sprite
        jmp     short copy
t_odd:  mov     bx,sprite_odd
        jmp     short copy
t_picture:
        mov     bx,picture
        jmp     short copy
t_fast: mov     bx,picture
        mov     dx,10h                  ; fast mode
        mov     cx,1
        jmp     short copies
t_scroll:
        mov     bx,scroll
copy:   mov     cx,1
        xor     dx,dx
copies: origin
        gfx     08h                     ; BLT Copy
        ret
t_sprites:
        mov     bx,sprites
        mov     cx,32
        xor     dx,dx
        jmp     copies

; The same without the graphics chip, for an even place on the screen
t_cpu_sprite:
        mov     bx,[bpp]                ; words in a row
        mov     dx,16
        jmp     short by_cpu
t_cpu_picture:
        mov     bx,[bpp]
        imul    bx,bx,10
        mov     dx,100
by_cpu: push    es
        push    word 0B800h
        pop     es
        mov     si,pattern
        mov     di,[screen_row]
        imul    di,di,20
        mov     ax,[screen_row]
        sub     ax,bx
        sub     ax,bx
.row:   mov     cx,bx
        rep     movsw
        add     di,ax
        dec     dx
        jnz     .row
        pop     es
        ret
t_triangle:
        origin
        mov     bx,triangle
        mov     cx,3
        mov     dx,0101h
        gfx     19h                     ; BLT Polygon
        ret
t_ellipse:
        mov     ah,1Ah                  ; BLT Filled Ellipses
        jmp     short ellipses
t_outline:
        mov     ah,1Bh                  ; BLT Hollow Ellipses
ellipses:
        origin
        mov     bx,ellipse
        mov     cx,1
        mov     dx,0101h
        int     0EFh
        ret
t_text: origin
        mov     bx,text
        mov     cx,0100h                ; one string
        mov     dx,00FFh
        gfx     21h                     ; BLT String
        ret

%macro  entry 4                         ; routine, preparation, things drawn, name
        dw      %1,%2
        db      %3
        db      %4
        times   TEST_SIZE-($-tests)%TEST_SIZE db 0
%endmacro
TEST_SIZE   equ 30

tests:  entry   t_empty,nothing,1,      'A call that does nothing'
        entry   t_point,nothing,1,      'Point'
        entry   t_points,nothing,64,    '  64 in a call, each'
        entry   t_across,nothing,1,     'Line 100 across'
        entry   t_down,nothing,1,       'Line 100 down'
        entry   t_slanted,nothing,1,    'Line 100 x 60'
        entry   t_box,nothing,1,        'Box 16 x 16'
        entry   t_big_box,nothing,1,    'Box 160 x 100'
        entry   t_screen,nothing,1,     'Whole screen'
        entry   t_sprite,nothing,1,     'Sprite 16 x 16'
        entry   t_sprite,transparent,1, '  transparent'
        entry   t_odd,nothing,1,        '  odd position'
        entry   t_sprites,nothing,32,   '  32 in a call, each'
        entry   t_cpu_sprite,nothing,1, '  by the processor'
        entry   t_picture,nothing,1,    'Picture 160 x 100'
        entry   t_fast,nothing,1,       '  fast mode'
        entry   t_scroll,nothing,1,     '  from the screen'
        entry   t_cpu_picture,nothing,1,'  by the processor'
        entry   t_triangle,nothing,1,   'Triangle 60 x 50'
        entry   t_triangle,small_clip,1,'  small clip rectangle'
        entry   t_ellipse,nothing,1,    'Filled ellipse 40 x 40'
        entry   t_text,nothing,20,      '20 characters, each'
tests_end:

; ---------------------------------------------------------------- showing

; dx = title, bp = results. Gives al = the key that ended it.
table:  push    dx
        mov     ax,3
        int     10h
        pop     dx
        call    print
        mov     bx,tests
.row:   push    bx
        lea     si,[bx+5]
        mov     cx,25
.name:  lodsb
        test    al,al
        jnz     .char
        dec     si
        mov     al,' '
.char:  call    char
        loop    .name
        mov     cx,MODES
        mov     di,bx
        sub     di,tests
.value: mov     ax,[ds:bp+di]
        inc     di
        inc     di
        call    number
        loop    .value
        mov     dx,line_end
        call    print
        pop     bx
        add     bx,TEST_SIZE
        cmp     bx,tests_end
        jb      .row
        mov     dx,keys
        call    print
        xor     ah,ah
        int     16h
        ret

; ax in 7 columns
number: pusha
        mov     bx,10
        xor     cx,cx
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
.out:   pop     ax
        add     al,'0'
        call    char
        loop    .out
        popa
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

title_chain     db 'Microseconds, mode:            0      1      2      3      4      5      6'
line_end        db 13,10,'$'
title_single    db '... until it returns           0      1      2      3      4      5      6',13,10,'$'
keys            db 'Any key: the other table. Esc: end$'

        align   2
; offset and segment of the picture, bytes in a row, x, y there; x, y on the screen, size, mask
sprite      dw pattern,0,0, 0,0, 96,48, 16,16, 0FFFFh
sprite_odd  dw pattern,0,0, 0,0, 97,48, 16,16, 0FFFFh
picture     dw pattern,0,0, 0,0, 80,48, 160,100, 0FFFFh
scroll      dw 0,0B800h,0, 0,0, 80,100, 160,100, 0FFFFh
box         dw 0FFFFh, 96,48, 16,16
big_box     dw 0FFFFh, 80,48, 160,100
across      dw 100,50, 199,50
down        dw 100,50, 100,149
slanted     dw 100,50, 199,109
triangle    dw 130,50, 159,99, 100,99
ellipse     dw 130,80, 20,20, 0,0, 0,0
text        dw 80,50, 20, letters,0
letters     db 'MINDSET GRAPHICS 123'
font        db 0,0                      ; fixed, no space between characters
            dw 8,8, 0, pattern,0
            db 0,255
mode        db 0

        align   2
end:                                    ; what follows is not part of the file

        absolute end
timer_top   resw 1
bpp         resw 1
screen_row  resw 1
routine     resw 1
calls       resw 1
began       resw 1
total       resw 1
overhead    resw 2
results     resb (tests_end-tests)*2    ; more than needed: the same step as the table of tests
points      resw 128
sprites     resw 320
pattern     resb 8000
