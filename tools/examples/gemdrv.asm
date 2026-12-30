; A GEM screen driver for the Mindset. It replaces a driver such as TD1000H3.SYS of GEM 1.2.
; Build the ones you want (nasm works too):
;   yasm -f bin -D LINES=200 gemdrv.asm -o MINDC200.SYS      640x200, 4 colors
;   yasm -f bin -D LINES=400 gemdrv.asm -o MINDM400.SYS      640x400, 2 colors, interlaced
;   yasm -f bin -D WIDTH=320 gemdrv.asm -o MINDC320.SYS      320x200, 16 colors
;   yasm -f bin -D LINES=400 -D DEEP=2 gemdrv.asm -o MINDC400.SYS
;                                                            640x400, 4 colors, interlaced, Mindset II
;
; ASSIGN.SYS then says "01 MINDC200;Mindset". The driver reads the Mindset's own mouse, 60 times a
; second, so GEM needs no mouse driver.
;
; GEMVDI loads the file like an EXE and calls its first byte for each VDI function, with ds:dx at
; five far pointers (contrl, intin, ptsin, intout, ptsout) and ax = the segment that holds the
; settings of the workstation, or 0. Everything here lives in one segment. The settings of the
; workstation in use are copied to "ws", and back when another one comes along.
;
; Pixels are packed. A color is a word that repeats its bits, such as 0, 5555h or 0FFFFh. All
; drawing comes down to   screen = (screen AND keep) XOR flip   for each word, where the pattern P
; gives   flip = (P AND a1) XOR c1   and   keep = (P AND a2) XOR c2   (see set_mode).

        cpu     186

%ifndef LINES
%define LINES 200
%endif
%ifndef WIDTH
%define WIDTH 640
%endif
%if WIDTH == 320
%define DEEP 4                          ; bits per pixel
MODE        equ 2                       ; for INT EFh, AH=00h
PIXEL_W     equ 338                     ; size of a pixel in 1/1000 mm
PIXEL_H     equ 372
%elif LINES == 200
%define DEEP 2
MODE        equ 4
PIXEL_W     equ 169
PIXEL_H     equ 372
%else
%ifndef DEEP
%define DEEP 1
%endif
%if DEEP == 2
%define LACED                           ; even and odd lines are 64 KB apart
MODE        equ 4                       ; 640x200, and the rest is done here: see graphics_on
%else
MODE        equ 6
%endif
PIXEL_W     equ 169
PIXEL_H     equ 186
%endif
DEPTH       equ DEEP
ROW         equ WIDTH/8*DEPTH           ; bytes in a line of the screen
COLORS      equ 1<<DEPTH

MAX_INTIN   equ 256
MAX_PTS     equ 128
TEXT_BUF    equ 4096                    ; two of these: small, for GEM on 256 KB
TEXT_W      equ WIDTH+40                 ; longest text at once, in pixels
LINE_BUF    equ 164                     ; words in the buffer for a line of a picture
%if DEEP == 4
MONO_WORDS  equ LINE_BUF/4              ; of a picture with one bit for each pixel
%else
MONO_WORDS  equ LINE_BUF
%endif
STACK_SIZE  equ 1024
FRAME_STACK equ 512

; With LACED, line y is line y/2 of one of two pictures with 200 lines: the even lines are at B800h,
; the odd ones at A800h. Bit 12 of the segment tells them apart.
%macro to_line 1                        ; es:di = where line %1 of the screen begins
%ifdef LACED
        mov     di,%1
        and     di,1
        add     di,di
        mov     es,[screen+di]
        mov     di,%1
        sar     di,1
        imul    di,di,ROW
%else
        mov     es,[screen]
        imul    di,%1,ROW
%endif
%endmacro

%macro next_line 1                      ; es:di: one line down. LACED changes the register %1x
%ifdef LACED
        mov     %1 %+ x,es
        xor     %1 %+ h,10h
        mov     es,%1 %+ x
        test    %1 %+ h,10h
        jz      %%odd
%endif
        add     di,ROW
%%odd:
%endmacro

%macro line_row 0                       ; es:di: to the next line, up or down, for "line"
%ifdef LACED
        xor     byte [ln_half+1],10h
        test    byte [ln_half+1],10h
        mov     es,[ln_half]
        jz      %%odd
        add     di,[ln_even]
        jmp     short %%end
%%odd:  add     di,[ln_odd]
%%end:
%else
        add     di,[ln_row]
%endif
%endmacro

        section .header start=0
        db      "MZ"
        dw      (file_end-entry+32) % 512, (file_end-entry+32+511) / 512
        dw      0                       ; no relocations
        dw      2                       ; paragraphs of header
        dw      0, 0FFFFh, 0, 0, 0, 0, 0, 20h, 0, 0, 0

        section .text start=32 vstart=0

; ---------------------------------------------------------------- the way in and out

entry:  pushf
        push    si
        push    di
        push    bp
        push    ds
        push    es
        cli
        mov     [cs:old_ss],ss
        mov     [cs:old_sp],sp
        mov     cx,cs
        mov     ss,cx
        mov     sp,stack_top
        sti
        cld
        mov     es,cx
        mov     si,dx
        mov     di,pblock
        mov     cx,10
        rep     movsw
        push    ax
        lds     si,[cs:pblock]
        mov     di,contrl
        mov     cx,12
        rep     movsw
        push    cs
        pop     ds
        mov     cx,[contrl+6]           ; numbers in intin
        cmp     cx,MAX_INTIN
        jbe     .few
        mov     cx,MAX_INTIN
        mov     [contrl+6],cx
.few:   lds     si,[pblock+4]
        mov     di,intin
        rep     movsw
        push    cs
        pop     ds
        mov     cx,[contrl+2]           ; points in ptsin
        cmp     cx,MAX_PTS
        jbe     .ok
        mov     cx,MAX_PTS
        mov     [contrl+2],cx
.ok:    add     cx,cx
        lds     si,[pblock+8]
        mov     di,ptsin
        rep     movsw
        push    cs
        pop     ds
        xor     ax,ax
        mov     [contrl+4],ax           ; no answer yet
        mov     [contrl+8],ax
        mov     [back],ax
        pop     ax
        or      ax,ax
        jnz     .known
        mov     ax,cs
        add     ax,(ws0-entry)/16
.known: call    use_ws

        mov     bx,[contrl]
        cmp     bx,39
        jbe     .low
        sub     bx,100
        cmp     bx,31
        ja      .none
        add     bx,40
.low:   add     bx,bx
        call    [ops+bx]
.none:
        push    cs
        pop     ds
        cld
        les     di,[pblock]
        mov     ax,[contrl+4]
        mov     [es:di+4],ax
        mov     ax,[contrl+8]
        mov     [es:di+8],ax
        test    byte [back],1
        jz      .no7
        mov     si,contrl+14
        add     di,14
        mov     cx,4
        rep     movsw
.no7:   les     di,[pblock+12]
        mov     si,intout
        mov     cx,[contrl+8]
        rep     movsw
        les     di,[pblock+16]
        mov     si,ptsout
        mov     cx,[contrl+4]
        add     cx,cx
        rep     movsw
        mov     ax,[back]               ; not 0: sizes, which GEMVDI must not turn upside down
        and     ax,2
        cli
        mov     ss,[old_ss]
        mov     sp,[old_sp]
        pop     es
        pop     ds
        pop     bp
        pop     di
        pop     si
        popf
        retf

; Make ax the workstation in use.
use_ws: cmp     ax,[cur_ws]
        je      nothing
        push    ax
        mov     ax,[cur_ws]
        or      ax,ax
        jz      .load
        mov     es,ax
        xor     di,di
        mov     si,ws
        mov     cx,(ws_end-ws)/2
        rep     movsw
.load:  pop     ax
        mov     [cur_ws],ax
        push    cs
        pop     es
        mov     di,ws
        mov     cx,(ws_end-ws)/2
        push    ds
        mov     ds,ax
        xor     si,si
        rep     movsw
        pop     ds
nothing:
        ret

ops:    dw      nothing, open_work, close_work, clear_work, nothing, escape, polyline, polymarker, text, fill_area
        dw      nothing, gdp, set_height, set_rotation, set_color, line_type, line_width, line_color, marker_type, marker_height
        dw      marker_color, text_font, text_color, fill_interior, fill_style, fill_color, get_color, nothing, locator, valuator
        dw      choice, string, write_mode, input_mode, nothing, get_line, get_marker, get_fill, get_text, text_align
        dw      open_virtual, close_virtual, extended, nothing, fill_border, get_pixel, text_effects, set_point, line_ends, copy_raster
        dw      transform, pointer_form, fill_user, line_user, fill_rect, get_input_mode, text_extent, char_width, timer_vector, load_fonts
        dw      unload_fonts, copy_mono, show_pointer, hide_pointer, get_mouse, button_vector, move_vector, pointer_vector, get_shift, set_clip
        dw      font_name, font_info

; ax is the only answer.
one:    mov     [intout],ax
        mov     word [contrl+8],1
        ret

; ---------------------------------------------------------------- opening and closing

open_work:
        call    find_bios
        jnc     .found
        jmp     .fail
.found:
%ifdef LACED
        mov     ax,4000h                ; only the BIOS of the Mindset II answers with its version
        int     0EEh
        cmp     ax,4000h
        jne     .second
        mov     dx,only_second          ; GEM would hang without a screen: end it
        mov     ah,9
        int     21h
        mov     ax,4C01h
        int     21h
.second:
%endif
        mov     ah,0Fh
        int     10h
        and     al,7Fh
        cmp     al,3
        jbe     .mode
        mov     al,3
.mode:  mov     [text_mode],al
        call    make_tables
        call    make_fonts
        xor     ax,ax
        mov     [more_fonts],ax
        mov     [more_fonts+2],ax
        mov     [timer_on],al
        mov     word [hidden],1
        mov     word [move_to],far_return
        mov     word [button_to],far_return
        mov     word [draw_to],place_pointer
        mov     word [tick_to],interrupt_return
        mov     ax,cs
        mov     [move_to+2],ax
        mov     [button_to+2],ax
        mov     [draw_to+2],ax
        mov     [tick_to+2],ax
        mov     word [mouse_x],WIDTH/2
        mov     word [mouse_y],LINES/2
        mov     word [point_x],WIDTH/2
        mov     word [point_y],LINES/2
        call    find_mouse
        call    graphics_on
        mov     ax,cs
        add     ax,(ws0-entry)/16
        mov     [contrl+14],ax
        mov     word [contrl+16],ws_end-ws
        or      byte [back],1
        jmp     short new_ws
.fail:  mov     word [contrl+12],0
        les     di,[pblock]
        mov     word [es:di+12],0
        ret

open_virtual:
new_ws: push    ds
        pop     es
        mov     di,ws
        mov     cx,(ws_end-ws)/2
        xor     ax,ax
        rep     stosw
        mov     word [w_mode],1
        mov     word [l_user],0FFFFh
        mov     word [l_width],1
        mov     word [m_height],MARKER_H
        mov     word [t_id],1
        mov     word [t_kind],1
        mov     word [t_want],10
        mov     word [clip_x2],WIDTH-1
        mov     word [clip_y2],LINES-1
        mov     word [f_border],1
        mov     ax,0101h
        mov     [in_modes],ax
        mov     [in_modes+2],ax
        mov     ax,[intin+2]
        call    line_type.set
        mov     ax,[intin+4]
        call    good_color
        mov     [l_color],ax
        mov     ax,[intin+6]
        call    marker_type.set
        mov     ax,[intin+8]
        call    good_color
        mov     [m_color],ax
        mov     ax,[intin+12]
        call    good_color
        mov     [t_color],ax
        mov     ax,[intin+14]
        call    fill_interior.set
        mov     ax,[intin+16]
        call    fill_style.set
        mov     ax,[intin+18]
        call    good_color
        mov     [f_color],ax
        call    pick_font
        push    ds
        pop     es
        mov     si,work_out
answer_57:
        or      byte [back],2
        mov     di,intout
        mov     cx,45
        rep     movsw
        mov     di,ptsout
        mov     cx,12
        rep     movsw
        mov     word [contrl+4],6
        mov     word [contrl+8],45
        ret

close_work:
        call    graphics_off
        call    timer_off
close_virtual:
        mov     word [cur_ws],0         ; its memory goes away
        ret

clear_work:
clear_screen:
%ifdef LACED
        mov     es,[screen+2]
        call    .half
%endif
        mov     es,[screen]
%ifdef LACED
.half:
%endif
        xor     di,di
        xor     ax,ax
%ifdef LACED
        mov     cx,ROW*LINES/4
%else
        mov     cx,ROW*LINES/2
%endif
        rep     stosw
        ret

extended:
        push    ds
        pop     es
        mov     si,work_out
        cmp     word [intin],0
        je      answer_57
        mov     si,extended_out
        jmp     answer_57

; GEM takes INT EFh for itself, so the driver needs the BIOS's own handler. Both BIOS versions fill
; in the vector with   mov word [es:3BCh],offset   and   mov word [es:3BEh],segment.  Carry: failed.
find_bios:
        mov     ax,0F000h
        mov     es,ax
        xor     di,di
        mov     cx,0FFF0h
.next:  mov     al,26h
        repne   scasb
        jne     .fail
        cmp     word [es:di],06C7h
        jne     .next
        cmp     word [es:di+2],3BCh
        jne     .next
        cmp     word [es:di+6],0C726h
        jne     .next
        cmp     word [es:di+9],3BEh
        jne     .next
        mov     ax,[es:di+4]
        mov     [bios_ef],ax
        mov     ax,[es:di+11]
        mov     [bios_ef+2],ax
        clc
        ret
.fail:  stc
        ret

; INT EFh as the BIOS does it. It may change ax, bx, cx, dx, si, di and es.
bios:   pushf
        call    far [bios_ef]
        cld
        ret

graphics_on:
        mov     ax,MODE
        call    bios
        mov     ah,0Eh
        call    bios
        mov     [screen],bx
%ifdef LACED
        sub     bh,10h
        mov     [screen+2],bx           ; the odd lines
%endif
        push    ds
        pop     es
        mov     bx,palette
        mov     cx,COLORS
        xor     dx,dx
        mov     ax,0A00h                ; border in color 0
        call    bios
        call    clear_screen
        mov     byte [drawn],0
        mov     byte [graphics],1
        push    cs
        pop     es
        mov     bx,frame                ; the BIOS calls it once in each frame
        mov     ah,0Fh
%ifdef LACED
        call    bios
        mov     ax,0604h                ; send the frames interlaced; "frame" chooses the half to show
        int     0EEh
        cld
        ret
%else
        jmp     bios
%endif

graphics_off:
        cmp     byte [graphics],0
        je      .done
        mov     byte [graphics],0
        xor     bx,bx
        mov     es,bx
        mov     ah,0Fh
        call    bios
%ifdef LACED
        mov     ax,0600h                ; not interlaced
        int     0EEh
%endif
        mov     al,[text_mode]
        xor     ah,ah
        int     10h
        cld
        mov     byte [drawn],0
.done:  ret

; expand: each bit of a byte twice, in the order of the screen's bytes
make_tables:
        push    ds
        pop     es
        mov     di,expand
        xor     bx,bx
.byte:  mov     dl,bl
        mov     cx,8
.bit:   shl     dl,1
        pushf
        rcl     ax,1
        popf
        rcl     ax,1
        loop    .bit
        xchg    al,ah
        stosw
        inc     bl
        jnz     .byte
%if DEEP == 4
        mov     di,wide_bits            ; and each bit four times
        xor     dl,dl
.four:  mov     bl,dl
        shr     bl,3
        and     bx,1Eh
        mov     ax,[nibbles+bx]
        stosw
        mov     bl,dl
        and     bl,15
        add     bl,bl
        mov     ax,[nibbles+bx]
        stosw
        inc     dl
        jnz     .four
%endif
        ret

; ---------------------------------------------------------------- colors and patterns

good_color:                             ; ax = color number -> one that exists
        cmp     ax,COLORS
        jb      .ok
        mov     ax,1
.ok:    ret

; ax = color number -> ax = word full of it
pixel:  mov     bx,ax
        add     bx,bx
        mov     ax,[pixels+bx]
        ret

; ax = color where the pattern is 1, dx = where it is 0, bx = writing mode:
; 1 replace, 2 transparent (only the 1s), 3 xor, 4 only the 0s
set_mode:
        mov     cx,0FFFFh
        dec     bx
        jz      .replace
        dec     bx
        jz      .trans
        dec     bx
        jz      .xor
        mov     [a1],dx
        mov     [c1],dx
        mov     [a2],cx
        mov     word [c2],0
        ret
.replace:
        xor     ax,dx
        mov     [a1],ax
        mov     [c1],dx
        xor     ax,ax
        mov     [a2],ax
        mov     [c2],ax
        ret
.trans: mov     [a1],ax
        mov     word [c1],0
        mov     [a2],cx
        mov     [c2],cx
        ret
.xor:   mov     [a1],cx
        mov     [c2],cx
        xor     ax,ax
        mov     [c1],ax
        mov     [a2],ax
        ret

; ax = color number, for lines, text and areas in the current writing mode
one_color:
        call    pixel
        xor     dx,dx
        mov     bx,[w_mode]
        cmp     bl,4
        jne     set_mode
        mov     dx,ax
        jmp     set_mode

solid:  mov     word [pat],full
        mov     word [pat_mask],0
        ret

; Get ready to fill an area.
start_fill:
        mov     ax,[f_color]
        call    one_color
        mov     word [pat_mask],14      ; 8 rows
        mov     bx,[f_int]
        dec     bx
        jz      solid
        js      .hollow
        dec     bx
        jz      .pattern
        dec     bx
        jz      .hatch
        mov     word [pat],f_pattern
        mov     word [pat_mask],30
        ret
.hollow:
        mov     word [pat],empty
        mov     word [pat_mask],0
        ret
.hatch: mov     ax,hatches-16
        jmp     short .which
.pattern:
        mov     ax,patterns-16
.which: mov     bx,[f_style]
        shl     bx,4
        add     ax,bx
        mov     [pat],ax
        ret

; dx = y -> row_fk: flip and keep for even words, then for odd words. Changes ax, bx, cx.
; With 16 colors, 16 pixels are four words, so there are four pairs.
row_pattern:
        mov     bx,dx
        add     bx,bx
        and     bx,[pat_mask]
        add     bx,[pat]
%if DEPTH > 1
        cmp     word [pat],f_pattern
        jne     .one_color
        cmp     word [f_planes],0
        jne     color_row
.one_color:
%endif
        mov     ax,[bx]
%if DEEP == 4
        mov     bl,al
        xor     bl,ah
        mov     [wide],bl               ; not 0: the left and right 8 pixels differ
        push    si
        mov     si,row_fk
.word:  rol     ax,4
        mov     bx,ax
        and     bx,15
        add     bx,bx
        mov     bx,[nibbles+bx]
        mov     cx,bx
        and     bx,[a1]
        xor     bx,[c1]
        mov     [si],bx
        and     cx,[a2]
        xor     cx,[c2]
        mov     [si+2],cx
        add     si,4
        cmp     si,row_fk+16
        jb      .word
        pop     si
        ret
%else
%if DEEP == 2
        mov     bl,ah
        xor     bh,bh
        xor     ah,ah
        add     bx,bx
        mov     cx,[expand+bx]
        mov     bx,ax
        add     bx,bx
        mov     ax,[expand+bx]
%else
        xchg    al,ah
        mov     cx,ax
%endif
        mov     bx,ax
        and     ax,[a1]
        xor     ax,[c1]
        mov     [row_fk+4],ax
        and     bx,[a2]
        xor     bx,[c2]
        mov     [row_fk+6],bx
        mov     bx,cx
        and     cx,[a1]
        xor     cx,[c1]
        mov     [row_fk],cx
        and     bx,[a2]
        xor     bx,[c2]
        mov     [row_fk+2],bx
        ret
%endif

%if DEPTH > 1
; The same for a pattern in colors: bx = the row in the first plane, 32 bytes before the next plane.
; The colors come from the pattern, not from the fill color. Color 0 counts as the 0s of a pattern.
color_row:
        push    dx
        push    si
        push    di
        push    bp
        mov     si,row_fk
%if DEEP == 4
        mov     byte [wide],1
        mov     cl,12                   ; 4 pixels for each word, the left ones first
.word:  mov     di,96
        mov     bp,8888h                ; the bit of this plane in each pixel
        xor     dx,dx
.plane: mov     ax,[bx+di]
        shr     ax,cl
        and     ax,15
        add     ax,ax
        push    bx
        mov     bx,ax
        mov     ax,[nibbles+bx]
        pop     bx
        and     ax,bp
        or      dx,ax
        shr     bp,1
        sub     di,32
        jns     .plane
        call    .modes
        sub     cl,4
        jnc     .word
%else
        mov     cx,[bx]
        mov     bp,[bx+32]
        mov     al,ch                   ; the left 8 pixels
        mov     dx,bp
        mov     dl,dh
        call    .half
        mov     al,cl
        mov     dx,bp
        call    .half
%endif
        pop     bp
        pop     di
        pop     si
        pop     dx
        ret
%if DEEP == 2
.half:  mov     bl,al
        xor     bh,bh
        add     bx,bx
        mov     ax,[expand+bx]
        and     ax,5555h
        mov     bl,dl
        xor     bh,bh
        add     bx,bx
        mov     dx,[expand+bx]
        and     dx,0AAAAh
        or      dx,ax
%endif
; dx = the pixels of a word -> flip and keep at si, for the writing mode
.modes: mov     ax,dx
        mov     di,dx                   ; dx: 1s in each pixel that is not 0
        shr     di,1
        or      dx,di
%if DEEP == 4
        shr     di,1
        or      dx,di
        shr     di,1
        or      dx,di
        and     dx,1111h
        mov     di,dx
        shl     dx,4
        sub     dx,di
%else
        and     dx,5555h
        mov     di,dx
        add     dx,dx
        or      dx,di
%endif
        mov     di,[w_mode]
        dec     di
        jz      .replace
        dec     di
        jz      .through
        dec     di
        jz      .flip
        mov     ax,dx                   ; only the 0s
        not     ax
        jmp     short .put
.replace:
        xor     dx,dx
        jmp     short .put
.through:
        not     dx
        jmp     short .put
.flip:  mov     dx,0FFFFh
.put:   mov     [si],ax
        mov     [si+2],dx
        add     si,4
        ret
%endif

%if DEEP == 4
PAIRS       equ 4
%else
PAIRS       equ 2
%endif

%macro next_pair 0                      ; si = the pair in row_fk for the next word
%if DEEP == 4
        add     si,4
        and     si,~16                  ; row_fk is at a multiple of 32
%else
        xor     si,4
%endif
%endmacro

; Fill from x = ax to bx in line dx, on the screen, with row_fk. Keeps dx.
span:   push    dx
%if DEEP == 4
        shl     ax,2
        shl     bx,2
        add     bx,3
%elif DEEP == 2
        add     ax,ax
        add     bx,bx
        inc     bx
%endif
        to_line dx
        mov     cl,al
        and     cl,15
        mov     si,0FFFFh
        shr     si,cl
        mov     cl,bl
        not     cl
        and     cl,15
        mov     bp,0FFFFh
        shl     bp,cl
        shr     ax,4
        shr     bx,4
        sub     bx,ax                   ; words after the first
        add     di,ax
        add     di,ax
%if DEEP == 4
        and     ax,3
%else
        and     ax,1
%endif
        shl     ax,2
        xchg    ax,si                   ; ax = pixels of the first word, si = its half of row_fk
        add     si,row_fk
        or      bx,bx
        jnz     .long
        and     ax,bp
        call    .edge
        pop     dx
        ret
.long:  call    .edge
        dec     bx
        jz      .last
        push    bp
        mov     cx,bx
%if DEEP == 4
        cmp     byte [wide],0
        je      .narrow
.each:  mov     ax,[es:di]
        and     ax,[si+2]
        xor     ax,[si]
        stosw
        next_pair
        loop    .each
        pop     bp
        jmp     short .last
.narrow:                                ; the pairs repeat after two words
%endif
        mov     ax,[si]
        mov     bx,[si+2]
        xor     si,4
        mov     bp,[si]
        mov     dx,[si+2]
        test    cl,1
        jnz     .odd
        xor     si,4
.odd:   push    si
        mov     si,bx
        or      si,dx
        jnz     .mix
        cmp     ax,bp
        jne     .two
        rep     stosw
        jmp     short .end
.two:   stosw
        xchg    ax,bp
        loop    .two
        jmp     short .end
.mix:   mov     si,ax
.word:  mov     ax,[es:di]
        and     ax,bx
        xor     ax,si
        stosw
        xchg    bx,dx
        xchg    si,bp
        loop    .word
.end:   pop     si
        pop     bp
.last:  mov     ax,bp
        call    .edge
        pop     dx
        ret
.edge:  xchg    al,ah                   ; ax = which pixels of the word to change
        mov     dx,[si]
        and     dx,ax
        not     ax
        mov     cx,[si+2]
        or      cx,ax
        mov     ax,[es:di]
        and     ax,cx
        xor     ax,dx
        stosw
        next_pair
        ret

; Line dx from x = ax to bx, clipped, with the current pattern. Keeps dx.
clipped_span:
        cmp     dx,[clip_y1]
        jl      .no
        cmp     dx,[clip_y2]
        jg      .no
        cmp     ax,bx
        jle     .order
        xchg    ax,bx
.order: cmp     ax,[clip_x1]
        jge     .left
        mov     ax,[clip_x1]
.left:  cmp     bx,[clip_x2]
        jle     .right
        mov     bx,[clip_x2]
.right: cmp     ax,bx
        jg      .no
        push    ax
        push    bx
        call    row_pattern
        pop     bx
        pop     ax
        jmp     span
.no:    ret

; Rectangle ax, bx - cx, dx, clipped, with the current pattern
rectangle:
        cmp     ax,cx
        jle     .x
        xchg    ax,cx
.x:     cmp     bx,dx
        jle     .y
        xchg    bx,dx
.y:     cmp     ax,[clip_x1]
        jge     .x1
        mov     ax,[clip_x1]
.x1:    cmp     bx,[clip_y1]
        jge     .y1
        mov     bx,[clip_y1]
.y1:    cmp     cx,[clip_x2]
        jle     .x2
        mov     cx,[clip_x2]
.x2:    cmp     dx,[clip_y2]
        jle     .y2
        mov     dx,[clip_y2]
.y2:    cmp     ax,cx
        jg      .out
        cmp     bx,dx
        jle     .some
.out:   ret
.some:
; Everything that is the same in each line is worked out once: a table has an entry of 32 bytes for
; each row of the pattern.
R_MIDDLE    equ 0                       ; pairs of flip and keep for the words between the edges
R_LEFT      equ 16                      ; a pair for the first word, with its mask
R_RIGHT     equ 20                      ; and for the last
R_KIND      equ 24                      ; which loop to use for the middle
        sub     dx,bx
        inc     dx
        mov     [r_lines],dx
        mov     [r_y],bx
        to_line bx
        mov     bx,cx
%if DEEP == 4
        shl     ax,2
        shl     bx,2
        add     bx,3
%elif DEEP == 2
        add     ax,ax
        add     bx,bx
        inc     bx
%endif
        mov     cl,al
        and     cl,15
        mov     si,0FFFFh
        shr     si,cl
        mov     cl,bl
        not     cl
        and     cl,15
        mov     bp,0FFFFh
        shl     bp,cl
        shr     ax,4
        shr     bx,4
        add     di,ax
        add     di,ax
        sub     bx,ax                   ; words after the first
        jnz     .several
        and     si,bp
.several:
        mov     [r_words],bx
        mov     [r_start],di
        mov     cx,si
        xchg    cl,ch
        mov     [r_first],cx
        mov     cx,bp
        xchg    cl,ch
        mov     [r_last],cx
        and     ax,PAIRS-1
        mov     [r_phase],ax
        mov     cx,[pat_mask]           ; 0, 14 or 30: 1, 8 or 16 rows
        shr     cx,1
        inc     cx
        cmp     cx,[r_lines]
        jbe     .rows
        mov     cx,[r_lines]
.rows:  mov     bp,buf_2                ; at a multiple of 32
.entry: push    cx
        call    .prepare
        pop     cx
        inc     word [r_y]
        add     bp,32
        loop    .entry
        mov     [r_end],bp

        mov     di,[r_start]
        mov     si,buf_2
        mov     cx,[r_words]
        jcxz    .single
        dec     cx
        mov     [r_words],cx            ; between the edges
        inc     cx
        inc     cx
        add     cx,cx
%ifndef LACED
        sub     cx,ROW
%endif
        neg     cx
        mov     [r_skip],cx
.line:  mov     ax,[es:di]
        and     ax,[si+R_LEFT+2]
        xor     ax,[si+R_LEFT]
        stosw
        mov     cx,[r_words]
        jcxz    .right
        mov     bx,[si+R_KIND]
        jmp     [.kinds+bx]
.right: mov     ax,[es:di]
        and     ax,[si+R_RIGHT+2]
        xor     ax,[si+R_RIGHT]
        stosw
        add     di,[r_skip]
%ifdef LACED
        next_line a
%endif
        add     si,32
        cmp     si,[r_end]
        jne     .more
        mov     si,buf_2
.more:  dec     word [r_lines]
        jnz     .line
.no:    ret
; One word wide, such as a vertical line
.single:
        mov     cx,[r_lines]
        mov     bp,[r_end]
.s_line:
        mov     ax,[es:di]
        and     ax,[si+R_LEFT+2]
        xor     ax,[si+R_LEFT]
        mov     [es:di],ax
        next_line a
        add     si,32
        cmp     si,bp
        jne     .s_more
        mov     si,buf_2
.s_more:
        loop    .s_line
        ret
.kinds: dw      .plain, .repeat, .same, .mix
.plain: mov     ax,[si]                 ; the same word everywhere
        rep     stosw
        jmp     .right
.repeat:                                ; words that repeat: the first ones, then copy them onwards
        push    si
        mov     dx,PAIRS
.r_word:
        lodsw
        stosw
        inc     si
        inc     si
        dec     cx
        jz      .r_end
        dec     dx
        jnz     .r_word
        push    ds
        push    es
        pop     ds
        lea     si,[di-PAIRS*2]
        rep     movsw
        pop     ds
.r_end: pop     si
        jmp     .right
.same:  mov     bx,[si+2]               ; what is there matters, but all words change alike
        mov     dx,[si]
.m_word:
        mov     ax,[es:di]
        and     ax,bx
        xor     ax,dx
        stosw
        loop    .m_word
        jmp     .right
.mix:   mov     bx,si
.x_word:
        mov     ax,[es:di]
        and     ax,[bx+2]
        xor     ax,[bx]
        stosw
%if PAIRS == 4
        add     bx,4
        and     bx,~16
%else
        xor     bx,4
%endif
        loop    .x_word
        jmp     .right

; Fill in the entry at bp for line r_y.
.prepare:
        mov     dx,[r_y]
        call    row_pattern
        mov     bx,[r_phase]
        call    .pair                   ; ax = flip, dx = keep
        mov     cx,[r_first]
        call    .masked
        mov     [ds:bp+R_LEFT],ax
        mov     [ds:bp+R_LEFT+2],dx
        mov     bx,[r_phase]
        add     bx,[r_words]
        call    .pair
        mov     cx,[r_last]
        call    .masked
        mov     [ds:bp+R_RIGHT],ax
        mov     [ds:bp+R_RIGHT+2],dx
        xor     si,si
        xor     di,di                   ; di: flips that differ from the first
        xor     cx,cx                   ; cl, ch: all keeps
        mov     [r_differ],si
.p_pair:
        mov     bx,si
        shr     bx,2
        inc     bx
        add     bx,[r_phase]
        call    .pair
        mov     [ds:bp+si],ax
        mov     [ds:bp+si+2],dx
        or      cx,dx
        xor     ax,[ds:bp]
        or      di,ax
        xor     dx,[ds:bp+2]
        or      [r_differ],dx
        add     si,4
        cmp     si,PAIRS*4
        jb      .p_pair
        xor     ax,ax
        jcxz    .cover
        mov     al,4
        or      di,[r_differ]
.cover: or      di,di
        jz      .kind
        inc     ax
        inc     ax
.kind:  mov     [ds:bp+R_KIND],ax
        ret
.pair:  and     bx,PAIRS-1
        shl     bx,2
        mov     ax,[row_fk+bx]
        mov     dx,[row_fk+bx+2]
        ret
.masked:
        and     ax,cx
        not     cx
        or      dx,cx
        ret

fill_rect:
        call    start_fill
ptsin_rectangle:
        mov     ax,[ptsin]
        mov     bx,[ptsin+2]
        mov     cx,[ptsin+4]
        mov     dx,[ptsin+6]
        jmp     rectangle

set_clip:
        mov     word [clip_x1],0
        mov     word [clip_y1],0
        mov     word [clip_x2],WIDTH-1
        mov     word [clip_y2],LINES-1
        cmp     word [intin],0
        je      .done
        mov     ax,[ptsin]
        mov     bx,[ptsin+4]
        cmp     ax,bx
        jle     .x
        xchg    ax,bx
.x:     mov     cx,[ptsin+2]
        mov     dx,[ptsin+6]
        cmp     cx,dx
        jle     .y
        xchg    cx,dx
.y:     or      ax,ax
        js      .x1
        mov     [clip_x1],ax
.x1:    or      cx,cx
        js      .y1
        mov     [clip_y1],cx
.y1:    cmp     bx,WIDTH-1
        jge     .x2
        mov     [clip_x2],bx
.x2:    cmp     dx,LINES-1
        jge     .done
        mov     [clip_y2],dx
.done:  ret

; ---------------------------------------------------------------- lines

polyline:
        mov     cx,[contrl+2]
        mov     si,ptsin
        call    start_line
        cmp     word [l_width],1
        jbe     .thin
        jmp     thick_lines
.thin:
; cx points at si, joined with thin lines
join:   dec     cx
        jle     .done
.next:  push    cx
        push    si
        mov     ax,[si]
        mov     bx,[si+2]
        mov     cx,[si+4]
        mov     dx,[si+6]
        call    line
        pop     si
        pop     cx
        add     si,4
        loop    .next
.done:  ret

start_line:
        push    cx
        mov     ax,[l_color]
        call    one_color
        mov     bx,[l_type]
        add     bx,bx
        mov     ax,[styles-2+bx]
        cmp     bx,14
        jne     .set
        mov     ax,[l_user]
.set:   mov     [style],ax
        pop     cx
        ret

; Thin line ax, bx - cx, dx in "style"
line:   cmp     bx,dx
        jne     .no_row
        cmp     ax,cx
        jle     .row
        xchg    ax,cx
.row:   xchg    bx,cx                   ; ax - bx in line cx
        mov     dx,cx
        mov     cl,al
        mov     si,[style]
        ror     si,cl                   ; the style starts at the left end
        mov     [one_row],si
        mov     word [pat],one_row
        mov     word [pat_mask],0
        jmp     clipped_span
.no_row:
        cmp     ax,cx
        jne     .order
        cmp     word [style],0FFFFh
        jne     .order
        call    solid
        jmp     rectangle
.order: cmp     ax,cx                   ; from left to right
        jle     .right
        xchg    ax,cx
        xchg    bx,dx
.right: cmp     ax,[clip_x2]
        jle     .on_right
        jmp     .off
.on_right:
        cmp     cx,[clip_x1]
        jge     .on_left
        jmp     .off
.on_left:
        mov     byte [ln_clip],0
        cmp     ax,[clip_x1]
        jl      .clip
        cmp     cx,[clip_x2]
        jg      .clip
        mov     si,[clip_y1]
        mov     di,[clip_y2]
        cmp     bx,si
        jl      .clip
        cmp     bx,di
        jg      .clip
        cmp     dx,si
        jl      .clip
        cmp     dx,di
        jle     .inside
.clip:  mov     byte [ln_clip],1
.inside:
        mov     [ln_x],ax
        mov     [ln_y],bx
        sub     cx,ax                   ; cx = width
        mov     si,1
        mov     di,ROW
        sub     dx,bx                   ; dx = height
        jns     .down
        neg     dx
        neg     si
        neg     di
.down:  mov     [ln_sy],si
%ifdef LACED
        xor     ax,ax                   ; the offset changes on every second line
        or      di,di
        js      .from_below
        xchg    ax,di
.from_below:
        mov     [ln_even],ax            ; when an even line comes next
        mov     [ln_odd],di
%else
        mov     [ln_row],di
%endif
        push    dx
        mov     dx,[c1]                 ; what to do with a pixel: dl flip, dh keep
        mov     dh,[c2]
        mov     [dot_off],dx
        mov     ax,[a1]
        xor     dl,al
        xor     dh,[a2]
        mov     [dot_on],dx
        pop     dx
        to_line bx
%ifdef LACED
        mov     [ln_half],es
%endif
        mov     ax,[ln_x]
        mov     bx,ax
%if DEEP == 4
        sar     bx,1
        add     di,bx
        and     al,1
        shl     al,2
        mov     ah,0F0h
%elif DEEP == 2
        sar     bx,2
        add     di,bx
        and     al,3
        add     al,al
        mov     ah,0C0h
%else
        sar     bx,3
        add     di,bx
        and     al,7
        mov     ah,80h
%endif
        push    cx
        mov     cl,al
        shr     ah,cl                   ; ah = the pixel's bits
        pop     cx
        mov     bp,[style]
        cmp     bp,0FFFFh
        jne     .general
        cmp     byte [ln_clip],0
        jne     .general
        jmp     quick_line
.general:
        cmp     cx,dx
        jl      .steep
        mov     si,dx                   ; si = error
        add     si,si
        mov     [ln_less],si
        sub     si,cx
        mov     bx,cx
        add     bx,bx
        mov     [ln_more],bx
        inc     cx
.x:     call    dot
        dec     cx
        jz      .last
        or      si,si
        js      .same_row
        line_row
        mov     bx,[ln_sy]
        add     [ln_y],bx
        sub     si,[ln_more]
.same_row:
        add     si,[ln_less]
        inc     word [ln_x]
        ror     ah,DEPTH
        adc     di,0
        jmp     .x
.last:  ret
.steep: mov     si,cx
        add     si,si
        mov     [ln_less],si
        sub     si,dx
        mov     bx,dx
        add     bx,bx
        mov     [ln_more],bx
        mov     cx,dx
        inc     cx
.y:     call    dot
        dec     cx
        jz      .off
        or      si,si
        js      .same_x
        sub     si,[ln_more]
        inc     word [ln_x]
        ror     ah,DEPTH
        adc     di,0
.same_x:
        add     si,[ln_less]
        line_row
        mov     bx,[ln_sy]
        add     [ln_y],bx
        jmp     .y
.off:   ret

; One pixel: es:di = its byte, ah = its bits, bp = style. Changes al, bx, dx.
dot:    mov     bx,[dot_on]
        rol     bp,1
        jc      .set
        mov     bx,[dot_off]
.set:   cmp     byte [ln_clip],0
        je      .draw
        mov     dx,[ln_x]
        cmp     dx,[clip_x1]
        jl      .no
        cmp     dx,[clip_x2]
        jg      .no
        mov     dx,[ln_y]
        cmp     dx,[clip_y1]
        jl      .no
        cmp     dx,[clip_y2]
        jg      .no
.draw:  mov     al,ah
        and     bl,al
        not     al
        or      bh,al
        and     [es:di],bh
        xor     [es:di],bl
.no:    ret

; The most usual case: without gaps, and all of it is visible. ah = the pixel's bits, es:di = its
; byte, cx = width, dx = height
quick_line:
        mov     bx,[dot_on]             ; bl = flip, bh = keep
        cmp     cx,dx
        jl      .steep
        mov     si,dx                   ; si = error
        add     si,si
        mov     bp,si                   ; bp = less
        sub     si,cx
        mov     dx,cx
        add     dx,dx                   ; dx = more
        inc     cx
.x:     mov     al,ah
        not     al
        or      al,bh
        and     [es:di],al
        mov     al,ah
        and     al,bl
        xor     [es:di],al
        dec     cx
        jz      .done
        or      si,si
        js      .same_row
        line_row
        sub     si,dx
.same_row:
        add     si,bp
        ror     ah,DEPTH
        adc     di,0
        jmp     .x
.steep: mov     si,cx
        add     si,si
        mov     bp,si
        sub     si,dx
        mov     cx,dx
        add     dx,dx
        inc     cx
.y:     mov     al,ah
        not     al
        or      al,bh
        and     [es:di],al
        mov     al,ah
        and     al,bl
        xor     [es:di],al
        dec     cx
        jz      .done
        or      si,si
        js      .same_x
        sub     si,dx
        ror     ah,DEPTH
        adc     di,0
.same_x:
        add     si,bp
        line_row
        jmp     .y
.done:  ret

; Lines wider than a pixel: a rectangle for each, and a disc where two meet
thick_lines:
        mov     word [style],0FFFFh
        mov     [th_left],cx
        dec     cx
        jle     .done
        mov     [th_at],si
        cmp     word [l_begin],2
        jne     .next
        call    .disc
.next:  mov     si,[th_at]
        call    thick
        add     word [th_at],4
        dec     word [th_left]
        cmp     word [th_left],1
        je      .last
        call    .disc
        jmp     .next
.last:  cmp     word [l_end],2
        je      .disc
.done:  ret
.disc:  mov     si,[th_at]
        mov     ax,[si]
        mov     [g_x],ax
        mov     ax,[si+2]
        mov     [g_y],ax
        mov     ax,[l_width]
        shr     ax,1
        mov     [g_rx],ax
        call    to_height
        mov     [g_ry],ax
        call    solid
        call    full_circle
        jmp     fill_shape

; ax = a distance across -> the same distance in lines. Changes bx, dx.
to_height:
        mov     bx,PIXEL_W
        imul    bx
        add     ax,PIXEL_H/2
        adc     dx,0
        mov     bx,PIXEL_H
        idiv    bx
        ret

; Wide line between the two points at si
thick:  mov     ax,[si]
        mov     bx,[si+2]
        mov     cx,[si+4]
        mov     dx,[si+6]
        call    solid
        cmp     ax,cx
        jne     .not_down
        mov     di,[l_width]
        shr     di,1
        sub     ax,di
        mov     cx,ax
        add     cx,[l_width]
        dec     cx
        jmp     rectangle
.not_down:
        cmp     bx,dx
        jne     .slanted
        push    ax
        push    bx
        push    dx
        mov     ax,[l_width]
        call    to_height
        or      ax,ax
        jnz     .some
        inc     ax
.some:  mov     di,ax
        pop     dx
        pop     bx
        pop     ax
        mov     si,di
        shr     si,1
        sub     bx,si
        mov     dx,bx
        add     dx,di
        dec     dx
        jmp     rectangle
.slanted:
        sub     cx,ax                   ; cx = across, dx = down, both as distances across
        sub     dx,bx
        push    si
        push    cx
        mov     ax,dx
        mov     bx,PIXEL_H
        imul    bx
        mov     bx,PIXEL_W
        idiv    bx
        pop     cx
        mov     di,ax                   ; di = down
        imul    ax
        mov     si,ax
        mov     bp,dx
        mov     ax,cx
        imul    ax
        add     ax,si
        adc     dx,bp
        call    root                    ; bx = length
        or      bx,bx
        jnz     .long
        inc     bx
.long:  mov     ax,[l_width]
        push    dx
        imul    di
        add     bx,bx
        idiv    bx
        mov     [th_dx],ax              ; half the width, square to the line
        mov     ax,[l_width]
        imul    cx
        idiv    bx
        call    to_height
        mov     [th_dy],ax
        pop     dx
        pop     si
        mov     di,shape
        mov     cx,2
.corner:                                ; two corners at each end
        mov     ax,[si]
        mov     bx,[si+2]
        mov     dx,ax
        add     ax,[th_dx]
        sub     dx,[th_dx]
        mov     [di],ax
        mov     [di+12],dx
        mov     dx,bx
        sub     bx,[th_dy]
        add     dx,[th_dy]
        mov     [di+2],bx
        mov     [di+14],dx
        add     si,4
        cmp     cl,2
        jne     .second
        add     di,4                    ; order: 0, 1 on one side, 2, 3 back on the other
        mov     ax,[shape+12]
        mov     [th_x],ax
        mov     ax,[shape+14]
        mov     [th_y],ax
.second:
        loop    .corner
        ; the second end wrote its far corner to shape+16: put it at 2, the first end's at 3
        mov     ax,[shape+16]
        mov     [shape+8],ax
        mov     ax,[shape+18]
        mov     [shape+10],ax
        mov     ax,[th_x]
        mov     [shape+12],ax
        mov     ax,[th_y]
        mov     [shape+14],ax
        mov     word [shape_n],4
        jmp     fill_shape

; dx:ax -> bx = its square root
root:   push    si
        push    di
        push    cx
        xor     bx,bx
        mov     cx,8000h
.bit:   or      bx,cx
        push    ax
        push    dx
        mov     ax,bx
        mul     bx
        mov     si,ax
        mov     di,dx
        pop     dx
        pop     ax
        cmp     di,dx
        ja      .less
        jb      .keep
        cmp     si,ax
        jbe     .keep
.less:  xor     bx,cx
.keep:  shr     cx,1
        jnz     .bit
        pop     cx
        pop     di
        pop     si
        ret

; ---------------------------------------------------------------- areas

fill_area:
        mov     cx,[contrl+2]
        cmp     cx,2
        jb      .no
        mov     [shape_n],cx
        push    ds
        pop     es
        mov     si,ptsin
        mov     di,shape
        add     cx,cx
        rep     movsw
        jmp     draw_shape
.no:    ret

; Fill the shape in the area's pattern, and draw its border if wanted.
draw_shape:
        call    start_fill
        call    fill_shape
        cmp     word [f_border],0
        je      fill_area.no
border: mov     word [style],0FFFFh     ; the color is set already; hollow areas have it too
        call    close_shape
        mov     cx,[shape_n]
        mov     si,shape
        jmp     join

close_shape:
        mov     bx,[shape_n]
        shl     bx,2
        mov     ax,[shape]
        mov     [shape+bx],ax
        mov     ax,[shape+2]
        mov     [shape+2+bx],ax
        inc     word [shape_n]
        ret

; Fill the shape with the current pattern: in each line, between the 1st and 2nd edge, the 3rd and
; 4th, and so on.
fill_shape:
        mov     cx,[shape_n]
        mov     si,shape
        mov     ax,[si+2]
        mov     bx,ax
.size:  mov     dx,[si+2]
        cmp     dx,ax
        jge     .not_top
        mov     ax,dx
.not_top:
        cmp     dx,bx
        jle     .not_low
        mov     bx,dx
.not_low:
        add     si,4
        loop    .size
        cmp     ax,bx
        je      .flat
        dec     bx                      ; the last line belongs to what comes below
        cmp     ax,[clip_y1]
        jge     .top
        mov     ax,[clip_y1]
.top:   cmp     bx,[clip_y2]
        jle     .bottom
        mov     bx,[clip_y2]
.bottom:
        mov     [sh_y],ax
        mov     [sh_end],bx
        mov     [sh_next],ax
        call    list_edges
.row:   mov     dx,[sh_y]
        cmp     dx,[sh_end]
        jg      .done
        cmp     dx,[sh_next]
        jne     .known
        call    begin_edges
.known: call    cross_edges
        mov     si,crossings
.pair:  cmp     word [sh_count],2
        jb      .next
        sub     word [sh_count],2
        lodsw
        xchg    ax,bx
        lodsw
        xchg    ax,bx
        push    si
        mov     dx,[sh_y]
        call    clipped_span
        pop     si
        jmp     .pair
.next:  inc     word [sh_y]
        jmp     .row
.flat:  mov     dx,ax                   ; all in one line
        mov     cx,[shape_n]
        mov     si,shape
        mov     ax,[si]
        mov     bx,ax
.wide:  cmp     [si],ax
        jge     .not_left
        mov     ax,[si]
.not_left:
        cmp     [si],bx
        jle     .not_right
        mov     bx,[si]
.not_right:
        add     si,4
        loop    .wide
        jmp     clipped_span
.done:  ret

; Edges of the shape, 4 words each: upper y, lower y, upper x, lower x. The text buffer is free now.
EDGES       equ buf_1
; Those that cross the present line. From line to line, x changes by E_STEP, and the rest of the
; division adds up in E_REST.
ACTIVE      equ buf_1+(MAX_PTS+4)*8
E_X         equ 0
E_REST      equ 2
E_STEP      equ 4
E_MORE      equ 6
E_HEIGHT    equ 8
E_SIDE      equ 10                      ; 1 or -1
E_LAST      equ 12                      ; the line where it ends
E_SIZE      equ 14

list_edges:
        push    ds
        pop     es
        mov     cx,[shape_n]
        mov     bx,cx
        dec     bx
        shl     bx,2
        add     bx,shape                ; the point before si
        mov     si,shape
        mov     di,EDGES
        cld
.next:  mov     ax,[bx+2]
        mov     dx,[si+2]
        cmp     ax,dx
        je      .none                   ; level: it does not cross any line
        jg      .up
        stosw
        xchg    ax,dx
        stosw
        mov     ax,[bx]
        stosw
        mov     ax,[si]
        stosw
        jmp     short .none
.up:    xchg    ax,dx
        stosw
        xchg    ax,dx
        stosw
        mov     ax,[si]
        stosw
        mov     ax,[bx]
        stosw
.none:  mov     bx,si
        add     si,4
        loop    .next
        mov     [sh_edges],di
        mov     word [sh_active],ACTIVE
        mov     byte [sh_first],1       ; the first line may be in the middle of an edge
        ret

; Add the edges that begin at line dx to the active ones, and find the next line where some begin.
begin_edges:
        mov     si,EDGES
        mov     di,[sh_active]
        mov     bp,7FFFh
.next:  cmp     si,[sh_edges]
        jae     .done
        lodsw
        cmp     ax,dx
        jl      .before
        je      .begin
        cmp     ax,bp
        jge     .skip
        mov     bp,ax
.skip:  add     si,6
        jmp     .next
.before:
        cmp     byte [sh_first],0
        je      .skip
        cmp     [si],dx
        jle     .skip
.begin: push    dx
        push    bp
        mov     bp,dx
        sub     bp,ax                   ; bp = lines since its upper end
        mov     bx,[si]
        mov     [di+E_LAST],bx
        sub     bx,ax                   ; bx = height
        mov     [di+E_HEIGHT],bx
        mov     cx,1
        mov     ax,[si+4]
        sub     ax,[si+2]
        jns     .right
        neg     ax
        neg     cx
.right: mov     [di+E_SIDE],cx
        push    ax
        xor     dx,dx
        div     bx
        mov     [di+E_MORE],dx
        imul    cx
        mov     [di+E_STEP],ax
        pop     ax
        mul     bp
        mov     bp,bx
        shr     bp,1                    ; to the nearest
        add     ax,bp
        adc     dx,0
        div     bx
        mov     [di+E_REST],dx
        imul    cx
        add     ax,[si+2]
        mov     [di+E_X],ax
        pop     bp
        pop     dx
        add     si,6
        add     di,E_SIZE
        jmp     .next
.done:  mov     [sh_active],di
        mov     [sh_next],bp
        mov     byte [sh_first],0
        ret

; crossings: where line dx meets the active edges, from left to right. Then on to the next line.
cross_edges:
        mov     si,ACTIVE
        inc     dx
        xor     di,di                   ; 2 * number of crossings
.next:  cmp     si,[sh_active]
        jae     .done
        mov     ax,[si+E_X]
        mov     bx,di
        inc     di
        inc     di
.sort:  or      bx,bx
        jz      .here
        mov     cx,[crossings-2+bx]
        cmp     cx,ax
        jle     .here
        mov     [crossings+bx],cx
        dec     bx
        dec     bx
        jmp     .sort
.here:  mov     [crossings+bx],ax
        cmp     dx,[si+E_LAST]
        je      .ends
        add     ax,[si+E_STEP]
        mov     bx,[si+E_REST]
        add     bx,[si+E_MORE]
        cmp     bx,[si+E_HEIGHT]
        jb      .rest
        sub     bx,[si+E_HEIGHT]
        add     ax,[si+E_SIDE]
.rest:  mov     [si+E_REST],bx
        mov     [si+E_X],ax
        add     si,E_SIZE
        jmp     .next
.ends:  mov     bx,[sh_active]          ; the last one takes its place
        sub     bx,E_SIZE
        mov     [sh_active],bx
        cmp     bx,si
        je      .done
        push    di
        push    ds
        pop     es
        mov     di,si
        xchg    si,bx
        mov     cx,E_SIZE/2
        rep     movsw
        mov     si,bx
        pop     di
        jmp     .next
.done:  shr     di,1
        mov     [sh_count],di
        ret

; ---------------------------------------------------------------- bars, circles and the like

gdp:    mov     bx,[contrl+10]
        dec     bx
        cmp     bx,9
        ja      .no
        add     bx,bx
        jmp     [.kinds+bx]
.kinds: dw      bar, arc, pie, circle, ellipse, ellipse_arc, ellipse_pie, round_box, round_bar, justified
.no:    ret

bar:    call    fill_rect
        cmp     word [f_border],0
        je      gdp.no
        mov     ax,[ptsin]
        mov     bx,[ptsin+2]
        mov     cx,[ptsin+4]
        mov     dx,[ptsin+6]
        mov     [shape],ax
        mov     [shape+2],bx
        mov     [shape+4],cx
        mov     [shape+6],bx
        mov     [shape+8],cx
        mov     [shape+10],dx
        mov     [shape+12],ax
        mov     [shape+14],dx
        mov     word [shape_n],4
        jmp     border

circle: mov     bx,8                    ; the radius is in the 3rd point
        call    round_size
        jmp     short whole
ellipse:
        call    oval_size
whole:  call    full_circle
        jmp     draw_shape

arc:    mov     bx,12                   ; and here in the 4th
        call    round_size
        jmp     short open_arc
ellipse_arc:
        call    oval_size
open_arc:
        mov     word [shape_n],0
        call    part_circle
        call    start_line
        jmp     shape_lines

; Lines through the points of the shape
shape_lines:
        mov     cx,[shape_n]
        mov     si,shape
        cmp     word [l_width],1
        ja      .thick
        jmp     join
.thick: push    ds                      ; thick lines are shapes themselves, so the points must move
        pop     es
        mov     di,ptsin
        push    cx
        add     cx,cx
        rep     movsw
        pop     cx
        mov     si,ptsin
        jmp     thick_lines

pie:    mov     bx,12
        call    round_size
        jmp     short slice
ellipse_pie:
        call    oval_size
slice:  mov     word [shape_n],0
        call    part_circle
        mov     ax,[g_x]
        mov     bx,[g_y]
        call    add_point
        jmp     draw_shape

round_size:
        mov     ax,[ptsin+bx]
        mov     [g_rx],ax
        call    to_height
        mov     [g_ry],ax
        jmp     short center
oval_size:
        mov     ax,[ptsin+4]
        mov     [g_rx],ax
        mov     ax,[ptsin+6]
        mov     [g_ry],ax
center: mov     ax,[ptsin]
        mov     [g_x],ax
        mov     ax,[ptsin+2]
        mov     [g_y],ax
        ret

add_point:
        mov     di,[shape_n]
        shl     di,2
        mov     [shape+di],ax
        mov     [shape+2+di],bx
        inc     word [shape_n]
        ret

full_circle:
        mov     word [shape_n],0
        xor     ax,ax
        mov     bx,3600
        call    add_arc
        dec     word [shape_n]          ; the last point is the first
        ret

part_circle:
        mov     ax,[intin]
        mov     bx,[intin+2]
; Add an arc from angle ax to bx, in 1/10 degrees, to the shape.
add_arc:
        cmp     bx,ax
        jg      .more
        add     bx,3600
.more:  sub     bx,ax
        mov     [arc_from],ax
        mov     [arc_span],bx
        mov     ax,[g_rx]               ; more pieces for a larger circle
        add     ax,[g_ry]
        shr     ax,2
        add     ax,12
        cmp     ax,90
        jbe     .pieces
        mov     ax,90
.pieces:
        mul     bx
        mov     bx,3600
        div     bx
        add     ax,2
        mov     [arc_n],ax
        mov     word [arc_i],0
.point: mov     ax,[arc_i]
        mul     word [arc_span]
        div     word [arc_n]
        add     ax,[arc_from]
        call    arc_point
        call    add_point
        inc     word [arc_i]
        mov     ax,[arc_i]
        cmp     ax,[arc_n]
        jbe     .point
        ret

; ax = angle -> ax, bx = the point there
arc_point:
        push    ax
        call    sine
        imul    word [g_ry]
        call    scale_down
        mov     bx,[g_y]
        sub     bx,ax
        pop     ax
        push    bx
        add     ax,900
        call    sine
        imul    word [g_rx]
        call    scale_down
        add     ax,[g_x]
        pop     bx
        ret

scale_down:                             ; dx:ax / 32768, rounded
        add     ax,4000h
        adc     dx,0
        shl     ax,1
        rcl     dx,1
        mov     ax,dx
        ret

; ax = angle in 1/10 degrees, 0 or more -> ax = sine, 32767 for 1
sine:   xor     dx,dx
        mov     bx,3600
        div     bx
        xor     cx,cx
        cmp     dx,1800
        jb      .upper
        sub     dx,1800
        dec     cx                      ; negative
.upper: cmp     dx,900
        jbe     .first
        neg     dx
        add     dx,1800
.first: mov     ax,dx
        xor     dx,dx
        mov     bx,10
        div     bx
        mov     bx,ax                   ; whole degrees
        add     bx,bx
        push    dx
        mov     ax,[sines+2+bx]
        sub     ax,[sines+bx]
        pop     dx
        push    bx
        mul     dx
        mov     bx,10
        div     bx
        pop     bx
        add     ax,[sines+bx]
        xor     ax,cx
        sub     ax,cx
        ret

round_box:
        call    round_shape
        call    start_line
        call    close_shape
        jmp     shape_lines

round_bar:
        call    round_shape
        jmp     draw_shape

; A rectangle with a quarter of a circle in each corner
round_shape:
        mov     word [shape_n],0
        mov     ax,[ptsin]
        mov     cx,[ptsin+4]
        cmp     ax,cx
        jle     .x
        xchg    ax,cx
.x:     mov     bx,[ptsin+2]
        mov     dx,[ptsin+6]
        cmp     bx,dx
        jle     .y
        xchg    bx,dx
.y:     mov     [ptsin],ax
        mov     [ptsin+2],bx
        mov     [ptsin+4],cx
        mov     [ptsin+6],dx
        sub     cx,ax
        sub     dx,bx
        push    dx
        shr     cx,1
        cmp     cx,16
        jbe     .small
        mov     cx,16
.small: mov     [g_rx],cx
        mov     ax,cx
        call    to_height
        pop     dx
        shr     dx,1
        cmp     ax,dx
        jbe     .flat
        mov     ax,dx
.flat:  mov     [g_ry],ax
        mov     ax,[ptsin+4]            ; top right, then on to the left
        sub     ax,[g_rx]
        mov     bx,[ptsin+2]
        add     bx,[g_ry]
        xor     cx,cx
        call    .corner
        mov     ax,[ptsin]
        add     ax,[g_rx]
        mov     bx,[ptsin+2]
        add     bx,[g_ry]
        mov     cx,900
        call    .corner
        mov     ax,[ptsin]
        add     ax,[g_rx]
        mov     bx,[ptsin+6]
        sub     bx,[g_ry]
        mov     cx,1800
        call    .corner
        mov     ax,[ptsin+4]
        sub     ax,[g_rx]
        mov     bx,[ptsin+6]
        sub     bx,[g_ry]
        mov     cx,2700
.corner:
        mov     [g_x],ax
        mov     [g_y],bx
        mov     ax,cx
        mov     bx,cx
        add     bx,900
        jmp     add_arc

; ---------------------------------------------------------------- markers

MARKER_H    equ 8*LINES/200

polymarker:
        mov     ax,[m_color]
        call    one_color
        mov     word [style],0FFFFh
        mov     ax,[m_height]
        shr     ax,1
        mov     [g_ry],ax
        mov     bx,PIXEL_H
        mul     bx
        mov     bx,PIXEL_W
        div     bx
        mov     [g_rx],ax
        mov     cx,[contrl+2]
        mov     si,ptsin
        jcxz    .done
.next:  push    cx
        push    si
        mov     ax,[si]
        mov     [g_x],ax
        mov     ax,[si+2]
        mov     [g_y],ax
        mov     bx,[m_type]
        add     bx,bx
        mov     si,[markers-2+bx]
        lodsb
        mov     cl,al
        xor     ch,ch
.line:  push    cx
        call    .place                  ; its lines go from -1 to 1 in both directions
        push    ax
        push    bx
        call    .place
        mov     cx,ax
        mov     dx,bx
        pop     bx
        pop     ax
        push    si
        call    line
        pop     si
        pop     cx
        loop    .line
        pop     si
        pop     cx
        add     si,4
        loop    .next
.done:  ret
.place: lodsb
        cbw
        imul    word [g_ry]
        add     ax,[g_y]
        mov     bx,ax
        lodsb
        cbw
        imul    word [g_rx]
        add     ax,[g_x]
        ret

; Each marker: how many lines, then for each y, x, y, x
markers:    dw .point, .plus, .star, .square, .cross, .diamond
.point:     db 1, 0,0, 0,0
.plus:      db 2, -1,0, 1,0, 0,-1, 0,1
.star:      db 4, -1,0, 1,0, 0,-1, 0,1, -1,-1, 1,1, -1,1, 1,-1
.square:    db 4, -1,-1, -1,1, -1,1, 1,1, 1,1, 1,-1, 1,-1, -1,-1
.cross:     db 2, -1,-1, 1,1, -1,1, 1,-1
.diamond:   db 4, -1,0, 0,1, 0,1, 1,0, 1,0, 0,-1, 0,-1, -1,0

; ---------------------------------------------------------------- settings

line_type:
        mov     ax,[intin]
        call    .set
        jmp     one
.set:   dec     ax
        cmp     ax,7
        jb      .ok
        xor     ax,ax
.ok:    inc     ax
        mov     [l_type],ax
        ret

line_width:
        mov     ax,[ptsin]
        cmp     ax,1
        jge     .low
        mov     ax,1
.low:   cmp     ax,40
        jle     .high
        mov     ax,40
.high:  dec     ax                      ; only odd ones
        or      ax,1
        cmp     word [ptsin],2
        jg      .set
        mov     ax,1
.set:   mov     [l_width],ax
        xor     bx,bx
; ax, bx is the only answer, a size.
one_size:
        or      byte [back],2
        mov     [ptsout],ax
        mov     [ptsout+2],bx
        mov     word [contrl+4],1
        ret

line_color:
        mov     di,l_color
; Set the color at di.
a_color:
        mov     ax,[intin]
        call    good_color
        mov     [di],ax
        jmp     one
marker_color:
        mov     di,m_color
        jmp     a_color
text_color:
        mov     di,t_color
        jmp     a_color
fill_color:
        mov     di,f_color
        jmp     a_color

line_ends:
        mov     ax,[intin]
        mov     bx,[intin+2]
        cmp     ax,2
        jbe     .begin
        xor     ax,ax
.begin: cmp     bx,2
        jbe     .end
        xor     bx,bx
.end:   mov     [l_begin],ax
        mov     [l_end],bx
        mov     [intout+2],bx
        call    one
        mov     word [contrl+8],2
        ret

line_user:
        mov     ax,[intin]
        mov     [l_user],ax
        ret

marker_type:
        mov     ax,[intin]
        call    .set
        jmp     one
.set:   dec     ax
        cmp     ax,6
        jb      .ok
        mov     ax,2
.ok:    inc     ax
        mov     [m_type],ax
        ret

marker_height:
        mov     ax,[ptsin+2]
        cmp     ax,MARKER_H
        jge     .low
        mov     ax,MARKER_H
.low:   cmp     ax,MARKER_H*8
        jle     .high
        mov     ax,MARKER_H*8
.high:  mov     [m_height],ax
        mov     bx,ax
        xor     ax,ax
        jmp     one_size

fill_interior:
        mov     ax,[intin]
        call    .set
        jmp     one
.set:   cmp     ax,4
        jbe     .ok
        xor     ax,ax
.ok:    mov     [f_int],ax
        mov     ax,[f_style]            ; hatches are fewer than patterns
        call    fill_style.set
        mov     ax,[f_int]
        ret

fill_style:
        mov     ax,[intin]
        call    .set
        jmp     one
.set:   dec     ax
        mov     bx,24
        cmp     word [f_int],3
        jne     .number
        mov     bx,12
.number:
        cmp     ax,bx
        jb      .ok
        xor     ax,ax
.ok:    inc     ax
        mov     [f_style],ax
        ret

fill_border:
        mov     ax,[intin]
        or      ax,ax
        jz      .set
        mov     ax,1
.set:   mov     [f_border],ax
        jmp     one

fill_user:
        push    ds
        pop     es
        mov     si,intin
        mov     di,f_pattern
        mov     cx,16
%if DEPTH > 1                           ; a pattern in colors has 16 words for each plane
        xor     ax,ax
        cmp     word [contrl+6],16*DEPTH
        jb      .plain
        inc     ax
        mov     cx,16*DEPTH
.plain: mov     [f_planes],ax
%endif
        rep     movsw
        ret

write_mode:
        mov     ax,[intin]
        dec     ax
        cmp     ax,4
        jb      .ok
        xor     ax,ax
.ok:    inc     ax
        mov     [w_mode],ax
        jmp     one

; intout = the cx words at the addresses in the list at si
list:   mov     [contrl+8],cx
        push    ds
        pop     es
        mov     di,intout
.next:  lodsw
        mov     bx,ax
        mov     ax,[bx]
        stosw
        loop    .next
        ret

get_line:
        mov     si,.list
        mov     cx,5
        call    list
        mov     ax,[l_width]
        xor     bx,bx
        jmp     one_size
.list:  dw      l_type, l_color, w_mode, l_begin, l_end

get_marker:
        mov     si,.list
        mov     cx,3
        call    list
        mov     bx,[m_height]
        xor     ax,ax
        jmp     one_size
.list:  dw      m_type, m_color, w_mode

get_fill:
        mov     si,.list
        mov     cx,5
        jmp     list
.list:  dw      f_int, f_color, f_style, w_mode, f_border

get_text:
        mov     si,.list
        mov     cx,6
        call    list
        call    good_font
        jmp     text_sizes
.list:  dw      t_id, t_color, t_angle10, t_halign, t_valign, w_mode

; Parts of red, green and blue from 0 to 1000
set_color:
        mov     bx,[intin]
        cmp     bx,COLORS
        jb      .known
        jmp     .no
.known:
        push    ds
        pop     es
        mov     di,bx
        shl     di,3                    ; 8 bytes for each
        add     di,rgb
        mov     si,intin+2
        mov     cx,3
        xor     bp,bp                   ; the brightest
.part:  lodsw
        or      ax,ax
        jns     .low
        xor     ax,ax
.low:   cmp     ax,1000
        jbe     .high
        mov     ax,1000
.high:  stosw
        cmp     ax,bp
        jbe     .next
        mov     bp,ax
.next:  loop    .part
        ; one word holds both colors: IRGB in the upper 4 bits, 3 bits each of blue, green, red below
        xor     dx,dx                   ; TV
        mov     cx,3
.tv:    dec     di
        dec     di
        mov     ax,[di]
        push    dx
        mov     bx,7
        mul     bx
        add     ax,500
        mov     bx,1000
        xor     dx,dx
        div     bx
        pop     dx
        shl     dx,3
        or      dx,ax
        loop    .tv
        cmp     bp,250                  ; RGB monitor: black, or which parts are at least half as strong
        jb      .set
        cmp     bp,750
        jb      .dull
        or      dh,80h
.dull:  mov     ah,40h
        mov     cl,3
.rgb:   mov     bx,[di]
        inc     di
        inc     di
        add     bx,bx
        cmp     bx,bp
        jb      .off
        or      dh,ah
.off:   shr     ah,1
        dec     cl
        jnz     .rgb
.set:   mov     bx,[intin]
        mov     ax,bx
        call    pixel
        and     ax,COLORS-1             ; the pixel's own bits
        mov     bx,ax
        add     bx,bx
        mov     [palette+bx],dx
        cmp     byte [graphics],0
        je      .no
        push    ds
        pop     es
        mov     bx,palette
        mov     cx,COLORS
        xor     dx,dx
        mov     ax,0A00h
        call    bios
.no:    ret

get_color:
        mov     bx,[intin]
        mov     [intout],bx
        mov     word [contrl+8],4
        cmp     bx,COLORS
        jb      .ok
        mov     word [intout],-1
        mov     bx,1
.ok:    shl     bx,3
        lea     si,[rgb+bx]
        push    ds
        pop     es
        mov     di,intout+2
        mov     cx,3
        rep     movsw
        ret

get_pixel:
        xor     ax,ax
        mov     [intout],ax
        mov     [intout+2],ax
        mov     word [contrl+8],2
        mov     bx,[ptsin]
        mov     dx,[ptsin+2]
        cmp     bx,WIDTH-1
        ja      .no
        cmp     dx,LINES-1
        ja      .no
        to_line dx
        mov     cx,bx
%if DEEP == 4
        shr     bx,1
        and     cl,1
        inc     cl
        shl     cl,2
%elif DEEP == 2
        shr     bx,2
        and     cl,3
        inc     cl
        add     cl,cl
%else
        shr     bx,3
        and     cl,7
        inc     cl
%endif
        mov     al,[es:di+bx]
        rol     al,cl
        and     ax,COLORS-1
        mov     [intout],ax
        mov     bx,ax
        mov     al,[indexes+bx]
        mov     [intout+2],ax
.no:    ret

; ---------------------------------------------------------------- copying pictures

; Description of a picture, for source and target
P_SEG       equ 0
P_OFF       equ 2
P_ROW       equ 4                       ; bytes in a line
P_SCREEN    equ 6                       ; 1 = the screen
P_PLANES    equ 8

; bx = description to fill in from the MFDB whose address is at si
get_picture:
        les     si,[si]
        mov     ax,[es:si]
        mov     dx,[es:si+2]
        mov     cx,ax
        or      cx,dx
        jz      .screen
        mov     cx,ax
        shr     cx,4
        add     dx,cx
        and     ax,15
        mov     [bx+P_SEG],dx
        mov     [bx+P_OFF],ax
        mov     ax,[es:si+12]
        mov     [bx+P_PLANES],ax
        mov     cx,[es:si+8]
        mov     [bx+P_SCREEN],word 0
        add     cx,cx
        mul     cx
        mov     [bx+P_ROW],ax
        ret
.screen:
        mov     ax,[screen]
        mov     [bx+P_SEG],ax
        mov     word [bx+P_OFF],0
        mov     word [bx+P_ROW],ROW
        mov     word [bx+P_SCREEN],1
        mov     word [bx+P_PLANES],DEPTH
        ret

get_pictures:
        mov     si,contrl+14
        mov     bx,source
        call    get_picture
        mov     si,contrl+18
        mov     bx,target
        call    get_picture
        push    ds
        pop     es
        mov     si,ptsin                ; from, to
        mov     di,b_sx
        mov     ax,[si]
        cmp     ax,[si+4]
        jle     .sx
        xchg    ax,[si+4]
.sx:    mov     [b_sx],ax
        sub     ax,[si+4]
        neg     ax
        inc     ax
        mov     [b_w],ax
        mov     ax,[si+2]
        cmp     ax,[si+6]
        jle     .sy
        xchg    ax,[si+6]
.sy:    mov     [b_sy],ax
        sub     ax,[si+6]
        neg     ax
        inc     ax
        mov     [b_h],ax
        mov     ax,[si+8]
        cmp     ax,[si+12]
        jle     .dx
        mov     ax,[si+12]
.dx:    mov     [b_dx],ax
        mov     ax,[si+10]
        cmp     ax,[si+14]
        jle     .dy
        mov     ax,[si+14]
.dy:    mov     [b_dy],ax
        ret

; Leave only what lies inside the screen and the clipping rectangle. Carry: nothing.
clip_copy:
        cmp     word [source+P_SCREEN],0
        je      .target
        mov     si,b_sx
        mov     di,b_dx
        xor     ax,ax
        mov     dx,WIDTH-1
        call    .axis
        jc      .no
        mov     si,b_sy
        mov     di,b_dy
        xor     ax,ax
        mov     dx,LINES-1
        call    .axis
        jc      .no
.target:
        cmp     word [target+P_SCREEN],0
        je      .yes
        mov     si,b_dx
        mov     di,b_sx
        mov     ax,[clip_x1]
        mov     dx,[clip_x2]
        call    .axis
        jc      .no
        mov     si,b_dy
        mov     di,b_sy
        mov     ax,[clip_y1]
        mov     dx,[clip_y2]
        jmp     short .axis
.yes:   clc
.no:    ret
; [si] = start, limited to ax-dx; [di] = the other start; the length is at b_w or b_h
.axis:  mov     bx,b_w
        test    si,2                    ; b_sx, b_sy, b_dx, b_dy, b_w, b_h follow each other
        jz      .across
        mov     bx,b_h
.across:
        sub     ax,[si]
        jle     .end
        add     [si],ax
        add     [di],ax
        sub     [bx],ax
.end:   sub     dx,[si]
        inc     dx
        cmp     [bx],dx
        jle     .fits
        mov     [bx],dx
.fits:  cmp     word [bx],1
        jl      .nothing
        clc
        ret
.nothing:
        stc
        ret

; ax = x of the first bit, in bits, bx = number of bits -> first word cx, words ax, m_first, m_last
; for the target
bit_masks:
        mov     cl,al
        and     cl,15
        mov     dx,0FFFFh
        shr     dx,cl
        add     bx,ax
        dec     bx                      ; the last bit
        mov     cl,bl
        not     cl
        and     cl,15
        mov     si,0FFFFh
        shl     si,cl
        shr     ax,4
        shr     bx,4
        mov     cx,ax
        sub     ax,bx
        neg     ax
        inc     ax
        cmp     ax,1
        jne     .two
        and     dx,si
.two:   xchg    dl,dh
        mov     [m_first],dx
        mov     dx,si
        xchg    dl,dh
        mov     [m_last],dx
        ret

; Where line y of a picture begins: bx = description, ax = y -> ax = offset; LACED: dx = segment
line_at:
%ifdef LACED
        cmp     word [bx+P_SCREEN],0
        jne     screen_line
%endif
        mul     word [bx+P_ROW]
        add     ax,[bx+P_OFF]
%ifdef LACED
        mov     dx,[bx+P_SEG]
%endif
        ret
%ifdef LACED
screen_line:
        mov     dx,[screen]
        shr     ax,1
        jnc     .even
        mov     dx,[screen+2]
.even:  imul    ax,ax,ROW
        ret
%endif

; How to shift: al = first bit in the source, ah = in the target -> shift, preload
get_shift_count:
        and     ax,0F0Fh
        xor     dx,dx
        sub     ah,al
        jns     .right
        add     ah,16                   ; to the left: begin with one more word
        inc     dx
.right: mov     [shift],ah
        mov     [preload],dl
        ret

; Copy ch words from ds:si to es:di, shifted right by cl bits; dl = 1: begin with one more word.
; Changes ax, bx, cx, dx, si, di, bp.
fetch:  xor     bx,bx
        mov     bp,0FFFFh
        cmp     cl,8
        jb      .bits
        sub     cl,8                    ; whole bytes come by themselves: the words begin a byte earlier,
        jz      .bytes                  ; but that byte is not needed, and may be outside the segment
        shr     bp,cl
        xor     al,al
        mov     ah,[si]
        inc     si
        or      dl,dl
        jz      .word
        jmp     short .carry
.bytes: or      dl,dl
        jz      .late
        inc     si
        jmp     short .plain
.late:  xor     al,al
        stosb
        movsb
        dec     ch
        jmp     short .plain
.bits:  or      cl,cl
        jz      .plain
        shr     bp,cl
        or      dl,dl
        jz      .next
        lodsw
.carry: xchg    al,ah
        ror     ax,cl
        mov     bx,bp
        not     bx
        and     bx,ax
.next:  lodsw
.word:  xchg    al,ah
        ror     ax,cl
        mov     dx,ax
        and     dx,bp
        xor     ax,dx                   ; ax = what goes into the next word
        xchg    ax,bx
        or      ax,dx
        xchg    al,ah
        stosw
        dec     ch
        jnz     .next
        ret
.plain: mov     cl,ch
        xor     ch,ch
        rep     movsw
        ret

copy_raster:
        call    get_pictures
        mov     ax,[source+P_PLANES]
        cmp     ax,[target+P_PLANES]
        jne     .no
        call    clip_copy
        jnc     .some
.no:    ret
.some:  mov     bx,[intin]
        and     bx,15
        mov     [rule],bl
        cmp     bl,3
        jne     .by_hand
        mov     al,[source+P_SCREEN]    ; within the screen, the graphics chip is faster
        and     al,[target+P_SCREEN]
        jz      .by_hand
        mov     ax,[b_w]
        shr     ax,4
        mul     word [b_h]
        or      dx,dx
        jnz     .chip
        cmp     ax,CHIP_MIN             ; but it needs long to begin
        jb      .by_hand
.chip:
%ifdef LACED
        mov     ax,[b_sy]               ; even lines become odd ones, in two copies: not if they overlap
        sub     ax,[b_dy]
        test    al,1
        jz      .by_chip
        or      ax,ax
        jns     .above
        neg     ax
.above: cmp     ax,[b_h]
        jb      .by_hand
.by_chip:
%endif
        jmp     chip_copy
.by_hand:
        add     bx,bx
        mov     ax,[rules+bx]
        mov     [rule_at],ax
        mov     cl,[source+P_PLANES]    ; bits for each pixel: 1, 2 or 4
        shr     cl,1
        mov     ax,[b_sx]
        shl     ax,cl
        mov     dx,[b_dx]
        shl     dx,cl
        mov     bx,[b_w]
        shl     bx,cl
        push    ax
        push    dx
        mov     ah,dl
        call    get_shift_count
        pop     ax
        call    bit_masks
        mov     [n_words],ax
        mov     [t_word],cx
        pop     ax
        shr     ax,4
        mov     [s_word],ax

        mov     ax,[b_sy]
        mov     bx,[b_dy]
        call    .places
        mov     ax,[source+P_ROW]
        mov     [s_step],ax
        mov     ax,[target+P_ROW]
        mov     [t_step],ax

        mov     al,1                    ; is it possible without the buffer?
        cmp     byte [rule],3
        jne     .buffer
        cmp     byte [shift],0
        je      .same
.buffer:
        xor     al,al
.same:  mov     [direct],al
        cmp     word [n_words],LINE_BUF ; much wider than the screen
        jbe     .room
        ret
.room:
        mov     ax,[source+P_SEG]       ; within one picture: mind the order
        cmp     ax,[target+P_SEG]
        jne     .row
        mov     ax,[source+P_OFF]
        cmp     ax,[target+P_OFF]
        jne     .row
        mov     ax,[b_dy]
        cmp     ax,[b_sy]
        jl      .row
        jne     .upwards
        mov     byte [direct],0
        jmp     short .row
.upwards:
        mov     bx,[b_h]                ; down the screen: begin with the last line
        dec     bx
        mov     ax,[b_sy]
        add     ax,bx
        add     bx,[b_dy]
        call    .places
        neg     word [s_step]
        neg     word [t_step]

.row:   mov     si,[s_at]
        cmp     byte [direct],0
        jne     .put
        push    ds
        pop     es
        mov     di,line_buf
        mov     ch,[n_words]
        mov     cl,[shift]
        mov     dl,[preload]
        mov     ds,[s_seg]
        call    fetch
        push    cs
        pop     ds
        mov     si,line_buf
        jmp     short .put2
.put:   mov     ds,[s_seg]
.put2:  mov     es,[cs:t_seg]
        mov     di,[cs:t_at]
        mov     bp,[cs:rule_at]
        mov     cx,[cs:n_words]
        lodsw
        mov     dx,[es:di]
        call    bp
        xor     ax,dx
        and     ax,[cs:m_first]
        xor     ax,dx
        stosw
        dec     cx
        jz      .done
        dec     cx
        jz      .last
        cmp     byte [cs:rule],3
        jne     .word
        rep     movsw
        jmp     short .last
.word:  lodsw
        mov     dx,[es:di]
        call    bp
        stosw
        loop    .word
.last:  lodsw
        mov     dx,[es:di]
        call    bp
        xor     ax,dx
        and     ax,[cs:m_last]
        xor     ax,dx
        stosw
.done:  push    cs
        pop     ds
%ifdef LACED
        mov     bx,source
        xor     si,si
        call    .next
        mov     bx,target
        mov     si,2
        call    .next
%else
        mov     ax,[s_at]
        add     ax,[s_step]
        mov     bx,ax
        sar     bx,4
        add     [s_seg],bx
        and     ax,15
        mov     [s_at],ax
        mov     ax,[t_at]
        add     ax,[t_step]
        mov     bx,ax
        sar     bx,4
        add     [t_seg],bx
        and     ax,15
        mov     [t_at],ax
%endif
        dec     word [b_h]
        jz      .end
        jmp     .row
.end:   ret
; Where line ax of the source and line bx of the target begin. A picture may be larger than 64 KB,
; so the segments move along with the lines.
.places:
        push    bx
        mov     bx,source
        mov     si,[s_word]
        call    .far
        mov     [s_seg],si
        mov     [s_at],ax
        pop     ax
        mov     bx,target
        mov     si,[t_word]
        call    .far
        mov     [t_seg],si
        mov     [t_at],ax
        ret
%ifdef LACED
; The next line, up or down: bx = description, si = 0 for the source, 2 for the target
.next:  mov     ax,[s_step+si]
        cmp     word [bx+P_SCREEN],0
        je      .add
        mov     cx,[s_seg+si]
        xor     ch,10h
        mov     [s_seg+si],cx
        shl     ch,3                    ; upper bit: 1 = an even line comes next
        xor     ch,ah                   ; and turned round on the way up
        jns     .stay
.add:   add     ax,[s_at+si]
        mov     cx,ax
        sar     cx,4
        add     [s_seg+si],cx
        and     ax,15
        mov     [s_at+si],ax
.stay:  ret
%endif
.far:
%ifdef LACED
        cmp     word [bx+P_SCREEN],0
        je      .flat
        call    screen_line
        add     ax,si
        add     ax,si
        mov     si,ax
        shr     si,4
        add     si,dx
        and     ax,15
        ret
.flat:
%endif
        mul     word [bx+P_ROW]
        add     si,si
        add     ax,si
        adc     dx,0
        add     ax,[bx+P_OFF]
        adc     dx,0
        mov     si,ax
        shr     si,4
        shl     dx,12
        or      si,dx
        add     si,[bx+P_SEG]
        and     ax,15
        ret

CHIP_MIN    equ 64/DEEP                 ; times 16 pixels: from here on the chip is worth it

; Copy a part of the screen with the BIOS: BLT COPY.
chip_copy:
        xor     bx,bx                   ; opaque, copy
        mov     ah,2
        call    bios
        mov     ax,[b_sx]
        mov     [blt+6],ax
        mov     ax,[b_dx]
        mov     [blt+10],ax
        mov     ax,[b_w]
        mov     [blt+14],ax
%ifdef LACED
        xor     bx,bx                   ; every second line from the first one on, then the others
        call    .lines
        mov     bx,1
        cmp     bx,[b_h]
        je      .whole
        call    .lines
.whole: mov     bx,[screen]             ; the BIOS draws there again
.to_half:                               ; bx = segment
        mov     es,bx
        xor     bx,bx
        mov     cx,ROW
        mov     dx,LINES/2
        mov     ah,4
        jmp     bios
.lines: mov     ax,[b_h]
        inc     ax
        sub     ax,bx
        shr     ax,1
        mov     [blt+16],ax
        mov     ax,[b_sy]
        add     ax,bx
        call    .half
        mov     [blt+2],dx
        mov     [blt+8],ax
        mov     ax,[b_dy]
        add     ax,bx
        call    .half
        mov     [blt+12],ax
        mov     bx,dx
        call    .to_half
%else
        mov     ax,[screen]
        mov     [blt+2],ax
        mov     ax,[b_sy]
        mov     [blt+8],ax
        mov     ax,[b_dy]
        mov     [blt+12],ax
        mov     ax,[b_h]
        mov     [blt+16],ax
%endif
        xor     dx,dx
        mov     ax,[b_dy]               ; the two places may overlap: mind the order
        cmp     ax,[b_sy]
        jl      .go
        jg      .up
        mov     ax,[b_dx]
        cmp     ax,[b_sx]
        jle     .go
        mov     dl,0Ch                  ; from right to left
        jmp     short .go
.up:    mov     dl,3                    ; from the last line to the first
.go:    push    ds
        pop     es
        mov     bx,blt
        mov     cx,1
        xor     si,si
        xor     di,di
        mov     ax,0800h
        call    bios
        mov     ah,18h                  ; wait for the chip
        jmp     bios
%ifdef LACED
.half:  mov     dx,[screen]             ; ax = line -> ax = line in its half, dx = segment
        shr     ax,1
        jnc     .even
        mov     dx,[screen+2]
.even:  ret
%endif

; The 16 rules: ax = source, dx = target -> ax = result; dx stays
rules:  dw      .0, .1, .2, .3, .4, .5, .6, .7, .8, .9, .10, .11, .12, .13, .14, .15
.0:     xor     ax,ax
.3:     ret
.1:     and     ax,dx
        ret
.2:     not     ax
        or      ax,dx
        not     ax
        ret
.4:     not     ax
        and     ax,dx
        ret
.5:     mov     ax,dx
        ret
.6:     xor     ax,dx
        ret
.7:     or      ax,dx
        ret
.8:     or      ax,dx
        not     ax
        ret
.9:     xor     ax,dx
        not     ax
        ret
.10:    mov     ax,dx
        not     ax
        ret
.11:    not     ax
        and     ax,dx
        not     ax
        ret
.12:    not     ax
        ret
.13:    not     ax
        or      ax,dx
        ret
.14:    and     ax,dx
        not     ax
        ret
.15:    mov     ax,0FFFFh
        ret

; One plane in, colors out
copy_mono:
        call    get_pictures
        mov     ax,[intin+4]
        call    good_color
        call    pixel
        push    ax
        mov     ax,[intin+2]
        call    good_color
        call    pixel
        pop     dx
        mov     bx,[intin]
        cmp     bx,2
        jne     .set                    ; only replace and the 0s use the second color
        xor     dx,dx
.set:   call    set_mode
%macro next_bits 0                      ; ax = the next word of pixels from si, all bits of a pixel alike
%if DEEP == 2
        lodsb
        mov     bl,al
        xor     bh,bh
        add     bx,bx
        mov     ax,[expand+bx]
%else
        lodsw
%endif
%endmacro

; Copy a picture with one bit for each pixel, from source at b_sx, b_sy to target at b_dx, b_dy,
; b_w x b_h pixels, with a1 to c2.
paint:  call    clip_copy
        jnc     .some
        ret
.some:  mov     ax,[b_dx]
        mov     bx,[b_w]
%if DEEP > 1
        shl     ax,DEEP/2
        shl     bx,DEEP/2
%endif
        call    bit_masks
        mov     [t_word],cx
        mov     [t_words],ax
        mov     al,[b_sx]
        mov     ah,[b_dx]
        call    get_shift_count
        mov     ax,[b_dx]               ; words for the buffer, from the same 16 pixels as the target
        and     ax,15
        add     ax,[b_w]
        add     ax,15
        shr     ax,4
        mov     [n_words],ax
        cmp     ax,MONO_WORDS           ; much wider than the screen
        jbe     .room
        ret
.room:
%if DEEP == 4
        mov     ax,[b_dx]               ; the word among the four of 16 pixels
        shr     ax,1
        and     ax,6
%else
        xor     ax,ax
%endif
%if DEEP == 2
        mov     dx,[b_dx]
        shr     dx,3
        and     dx,1
        add     ax,dx
%endif
        mov     [from_buf],ax
        mov     bx,source
        mov     ax,[b_sy]
        call    line_at
        mov     dx,[b_sx]
        shr     dx,4
        add     dx,dx
        add     ax,dx
        mov     [s_at],ax
        mov     bx,target
        mov     ax,[b_dy]
        call    line_at
        add     ax,[t_word]
        add     ax,[t_word]
        mov     [t_at],ax
%ifdef LACED
        mov     [t_seg],dx
%endif
        call    .choose
        mov     al,[shift]              ; nothing to shift, and it is ours: no need to fetch it
        or      al,[preload]
        mov     ah,al
        mov     dx,cs
        cmp     dx,[source+P_SEG]
        je      .ours
        inc     ax
.ours:  or      al,ah
        mov     [direct],al             ; here 0 means directly
.row:   push    ds
        pop     es
        mov     si,[s_at]
        cmp     byte [direct],0
        je      .fetched
        mov     di,line_buf
        mov     ch,[n_words]
        mov     cl,[shift]
        mov     dl,[preload]
        mov     ds,[source+P_SEG]
        call    fetch
        push    cs
        pop     ds
        mov     si,line_buf
.fetched:
%if DEEP == 4
        mov     di,wide_buf             ; 8 pixels -> two words
        mov     cx,[n_words]
        add     cx,cx
.wide:  lodsb
        mov     bl,al
        xor     bh,bh
        shl     bx,2
        mov     ax,[wide_bits+bx]
        stosw
        mov     ax,[wide_bits+2+bx]
        stosw
        loop    .wide
        mov     si,wide_buf
%endif
%ifdef LACED
        mov     es,[t_seg]
%else
        mov     es,[target+P_SEG]
%endif
        add     si,[from_buf]
        mov     di,[t_at]
        mov     cx,[t_words]
        mov     bp,[m_first]
        call    .edge
        dec     cx
        jnz     .second
        jmp     .done
.second:
        dec     cx
        jnz     .middle
        jmp     .last
.middle:
        jmp     [how]
; Loops for the words between the edges: this one can do everything
.all:
        next_bits
        mov     bx,ax
        and     ax,[a1]
        xor     ax,[c1]
        and     bx,[a2]
        xor     bx,[c2]
        and     bx,[es:di]
        xor     ax,bx
        stosw
        loop    .all
        jmp     short .last
.replace:                               ; what was there does not matter
        mov     bp,[a1]
        mov     dx,[c1]
.r_word:
        next_bits
        and     ax,bp
        xor     ax,dx
        stosw
        loop    .r_word
        jmp     short .last
.through:                               ; only the 1s
        mov     bp,[a1]
.t_word:
        next_bits
        or      ax,ax
        jz      .t_none
        mov     bx,ax
        and     ax,bp
        not     bx
        and     bx,[es:di]
        or      ax,bx
        stosw
        loop    .t_word
        jmp     short .last
.t_none:
        inc     di
        inc     di
        loop    .t_word
        jmp     short .last
.invert:                                ; turn round where there are 1s
        next_bits
        xor     [es:di],ax
        inc     di
        inc     di
        loop    .invert
.last:  mov     bp,[m_last]
        call    .edge
.done:  mov     ax,[source+P_ROW]
        add     [s_at],ax
        mov     ax,[target+P_ROW]
%ifdef LACED
        cmp     word [target+P_SCREEN],0
        je      .down
        xor     byte [t_seg+1],10h
        test    byte [t_seg+1],10h
        jz      .odd
.down:
%endif
        add     [t_at],ax
.odd:   dec     word [b_h]
        jz      .end
        jmp     .row
.end:   ret
.edge:                                  ; bp = which bits
%if DEEP == 2
        lodsb
        mov     bl,al
        xor     bh,bh
        add     bx,bx
        mov     bx,[expand+bx]
%else
        lodsw
        mov     bx,ax
%endif
        mov     ax,bx
        and     bx,[a1]
        xor     bx,[c1]
        and     bx,bp
        and     ax,[a2]
        xor     ax,[c2]
        not     bp
        or      ax,bp
        and     ax,[es:di]
        xor     ax,bx
        stosw
        ret

; Which loop is right for a1, c1, a2 and c2?
.choose:
        mov     word [how],.replace
        mov     ax,[a2]
        mov     bx,[c2]
        mov     cx,ax
        or      cx,bx
        jz      .chosen
        mov     word [how],.all
        cmp     word [c1],0
        jne     .chosen
        cmp     bx,0FFFFh
        jne     .chosen
        cmp     ax,bx
        je      .only_1
        or      ax,ax
        jnz     .chosen
        cmp     [a1],bx
        jne     .chosen
        mov     word [how],.invert
        ret
.only_1:
        mov     word [how],.through
.chosen:
        ret

; Between GEM's standard form (planes one after the other, words with the left pixel in bit 15) and
; the screen's own form
%if DEEP == 4
PLANE_BITS  equ 2                       ; 1 shl this = number of planes
%else
PLANE_BITS  equ 1
%endif
transform:
        les     si,[contrl+14]
        mov     ax,[es:si+8]
        mul     word [es:si+6]
        or      dx,dx
        jnz     .no
        mov     [plane],ax              ; words in a plane
        mov     ax,[es:si+12]
        mov     [planes],ax
        mov     bp,[es:si+10]           ; is it the standard form?
        cmp     bp,1
        je      .known
        xor     bp,bp                   ; GEM Paint leaves garbage here for the screen's form
.known:
        mov     cx,[es:si]
        mov     dx,[es:si+2]
        les     si,[contrl+18]
        mov     word [es:si+10],1
        or      bp,bp
        jz      .form
        mov     word [es:si+10],0
.form:  les     di,[es:si]
        mov     si,cx
        shr     cx,4                    ; both addresses with offsets below 16
        add     dx,cx
        and     si,15
        mov     ax,di
        shr     ax,4
        mov     cx,es
        add     ax,cx
        mov     es,ax
        and     di,15
        mov     cx,[plane]
        jcxz    .no
        mov     ax,[planes]
        cmp     ax,1
        je      .one
%if DEEP == 4
        cmp     ax,4
%else
        cmp     ax,2
%endif
        je      .more
.no:    ret
.one:   mov     bx,cx
        mov     ds,dx
.part:  mov     cx,1000h                ; 8 KB at a time, as it may be more than 64
        cmp     bx,cx
        jae     .full
        mov     cx,bx
.full:  sub     bx,cx
        push    si
        push    di
.swap:  lodsw
        xchg    al,ah
        stosw
        loop    .swap
        pop     di
        pop     si
        call    next_part
        jnz     .part
        push    cs
        pop     ds
        ret
.more:  mov     ax,es
        cmp     ax,dx
        jne     .apart
        cmp     si,di
        jne     .apart
%if DEEP == 4
        cmp     cx,TEXT_BUF/4           ; in place: work from a copy in both text buffers
%else
        cmp     cx,TEXT_BUF/2
%endif
%if DEPTH > 1
        jbe     .small2
.large: jmp     transform_large
.small2:
%else
        ja      .no
%endif
        push    di
        push    es
        push    cs
        pop     es
        mov     di,buf_1
%if DEEP == 4
        shl     cx,2
%else
        add     cx,cx
%endif
        mov     ds,dx
        rep     movsw
        push    cs
        pop     ds
        pop     es
        pop     di
        mov     si,buf_1
        mov     dx,cs
        mov     cx,[plane]
.apart:
%if DEPTH > 1
        cmp     cx,8000h/DEPTH-16
        jbe     .one_segment
        cmp     cx,0FFF0h/DEPTH
        ja      .no2
        push    es                      ; more than 64 KB: copy it, and change the copy
        mov     bx,cx
        shl     bx,PLANE_BITS
        mov     ds,dx
.copy:  mov     cx,1000h
        cmp     bx,cx
        jae     .whole
        mov     cx,bx
.whole: sub     bx,cx
        push    si
        push    di
        rep     movsw
        pop     di
        pop     si
        call    next_part
        jnz     .copy
        push    cs
        pop     ds
        pop     es
        mov     cx,[plane]
        jmp     .large
.no2:   ret
.one_segment:
%endif
        mov     [plane_seg],dx
        mov     dx,[plane]
        add     dx,dx                   ; from one plane to the other
        or      bp,bp
        jz      .planes
%if DEEP == 4
; Four planes. "group" counts the 16 pixels that belong together.
.pack:  mov     [group],cx
        push    si
        push    ds
        mov     bp,dx
        mov     ds,[plane_seg]
        mov     bx,si
        add     bx,dx
        add     bx,dx
        mov     ax,[si]                 ; lowest bits of 16 pixels, the left one in bit 15
        mov     cx,[bx]
        xchg    si,bp
        mov     dx,[bx+si]              ; highest
        mov     bx,[ds:bp+si]
        pop     ds
        mov     si,4                    ; words to make
.word:  mov     [four],byte 4
.pixel: shl     dx,1
        rcl     bp,1
        shl     cx,1
        rcl     bp,1
        shl     bx,1
        rcl     bp,1
        shl     ax,1
        rcl     bp,1
        dec     byte [four]
        jnz     .pixel
        xchg    ax,bp
        xchg    al,ah
        stosw
        mov     ax,bp
        dec     si
        jnz     .word
        pop     si
        inc     si
        inc     si
        mov     dx,[plane]
        add     dx,dx
        mov     cx,[group]
        loop    .pack
        ret
.planes:
        mov     [group],cx
        mov     word [four],4           ; words to read
.read:  push    ds
        mov     ds,[plane_seg]
        lodsw
        pop     ds
        xchg    al,ah
        mov     ch,4
.split: shl     ax,1                    ; highest bit of the pixel first
        rcl     word [bits_of+6],1
        shl     ax,1
        rcl     word [bits_of+4],1
        shl     ax,1
        rcl     word [bits_of+2],1
        shl     ax,1
        rcl     word [bits_of],1
        dec     ch
        jnz     .split
        dec     word [four]
        jnz     .read
        mov     bx,di
        mov     ax,[bits_of]
        mov     [es:bx],ax
        add     bx,dx
        mov     ax,[bits_of+2]
        mov     [es:bx],ax
        add     bx,dx
        mov     ax,[bits_of+4]
        mov     [es:bx],ax
        add     bx,dx
        mov     ax,[bits_of+6]
        mov     [es:bx],ax
        inc     di
        inc     di
        mov     cx,[group]
        loop    .planes
        ret
%else
.pack:  push    ds                      ; two words of 16 pixels -> two words of 8
        push    cx
        mov     bx,dx
        mov     ds,[plane_seg]
        mov     bx,[si+bx]              ; upper bits of the pixels
        lodsw
        pop     cx
        pop     ds
        push    ax
        push    bx
        mov     al,ah
        mov     ah,bh
        call    .mix
        pop     bx
        pop     ax
        mov     ah,bl
        call    .mix
        loop    .pack
        ret
.mix:   mov     bl,al                   ; al = lower bits of 8 pixels, ah = upper
        xor     bh,bh
        add     bx,bx
        mov     bp,[expand+bx]
        and     bp,5555h
        mov     bl,ah
        xor     bh,bh
        add     bx,bx
        mov     ax,[expand+bx]
        and     ax,0AAAAh
        or      ax,bp
        stosw
        ret
.planes:
        push    cx
        push    dx
        push    ds
        mov     ds,[plane_seg]
        lodsw
        mov     dx,ax
        lodsw
        pop     ds
        xchg    ax,dx
        xchg    al,ah                   ; ax, dx = 16 pixels, the left one in the upper bits
        xchg    dl,dh
        mov     cx,8
.first: shl     ax,1
        rcl     bx,1
        shl     ax,1
        rcl     bp,1
        loop    .first
        mov     cx,8
.second:
        shl     dx,1
        rcl     bx,1
        shl     dx,1
        rcl     bp,1
        loop    .second
        pop     dx
        mov     [es:di],bp
        xchg    bx,dx
        mov     [es:di+bx],dx
        xchg    bx,dx
        inc     di
        inc     di
        pop     cx
        loop    .planes
        ret
%endif

; Go 8 KB on in both pictures. Zero: bx = 0, nothing is left.
next_part:
        mov     ax,ds
        add     ax,200h
        mov     ds,ax
        mov     ax,es
        add     ax,200h
        mov     es,ax
        or      bx,bx
        ret

%if DEPTH > 1
; A picture that is too big for the buffers, changed in place, up to 128 KB: es:di, cx = words in a
; plane, bp = 0: into planes. Each group of 16 pixels is converted where it is, which gives a word for
; each plane. Then all words move to their places along closed chains. The text buffers have a bit
; for each word: 1 = done.
transform_large:
        cmp     cx,0FFF0h/DEPTH
        jbe     .fits
        ret
.fits:  mov     [big_seg],es
        mov     [big_base],di
        mov     [big_groups],cx
        mov     [big_plane],cx
        xor     ax,ax
        xor     bx,bx
.row:   mov     [big_rows+bx],ax
        add     ax,cx
        inc     bx
        inc     bx
        cmp     bl,2*DEPTH
        jb      .row
        mov     [big_all],ax            ; words in all
        mov     word [plane],1          ; the planes of a group are one word apart
        mov     word [big_place],.to_planes
        mov     word [big_change],transform.planes
        or      bp,bp
        jz      .groups
        mov     word [big_place],.to_groups
        mov     word [big_change],transform.pack
        call    .move
.groups:
        push    bp
        mov     es,[big_seg]
        mov     si,[big_base]
.group: mov     ax,[es:si]              ; white stays as it is
        or      ax,[es:si+2]
%if DEEP == 4
        or      ax,[es:si+4]
        or      ax,[es:si+6]
%endif
        jz      .white
        mov     [plane_seg],es
        push    si
        mov     di,si
        mov     cx,1
        mov     dx,2
        call    [big_change]
        pop     si
.white: add     si,2*DEPTH
        cmp     si,16
        jb      .near
        sub     si,16
        mov     ax,es
        inc     ax
        mov     es,ax
.near:  dec     word [big_groups]
        jnz     .group
        pop     bp
        or      bp,bp
        jnz     .end

.move:  push    ds
        pop     es
        mov     di,buf_1
        mov     cx,[big_all]
        add     cx,15
        shr     cx,4
        xor     ax,ax
        rep     stosw
        mov     [big_first],ax
.start: mov     bx,[big_first]
        call    .bit
        test    [di],al
        jnz     .done
        call    .at
        mov     dx,[es:si]
.push:  call    [big_place]
        call    .bit
        or      [di],al
        call    .at
        xchg    dx,[es:si]
        cmp     bx,[big_first]
        jne     .push
.done:  inc     word [big_first]
        mov     ax,[big_first]
        cmp     ax,[big_all]
        jb      .start
.end:   ret
; Word bx of the groups -> its place in the planes, and back
.to_planes:
        mov     si,bx
        and     si,DEPTH-1
        add     si,si
        shr     bx,PLANE_BITS
        add     bx,[big_rows+si]
        ret
.to_groups:
        xor     si,si
.less:  cmp     bx,[big_plane]
        jb      .found
        sub     bx,[big_plane]
        inc     si
        jmp     .less
.found: shl     bx,PLANE_BITS
        add     bx,si
        ret
.bit:   mov     di,bx                   ; di, al = byte and bit of word bx
        shr     di,3
        add     di,buf_1
        mov     cl,bl
        and     cl,7
        mov     al,1
        shl     al,cl
        ret
.at:    mov     si,bx                   ; es:si = its address
        and     si,7
        add     si,si
        add     si,[big_base]
        mov     ax,bx
        shr     ax,3
        add     ax,[big_seg]
        mov     es,ax
        ret
%endif

; ---------------------------------------------------------------- fonts

; GEM's font header, a copy of which is in fh
F_ID        equ 0
F_POINT     equ 2
F_NAME      equ 4
F_FIRST     equ 24h
F_LAST      equ 26h
F_TOP       equ 28h                     ; distances from the baseline
F_ASCENT    equ 2Ah
F_HALF      equ 2Ch
F_DESCENT   equ 2Eh
F_BOTTOM    equ 30h
F_CHAR_W    equ 32h                     ; the widest character
F_CELL_W    equ 34h
F_LEFT      equ 36h                     ; how far slanted text leans
F_RIGHT     equ 38h
F_BOLD      equ 3Ah                     ; how much wider bold text is
F_LINE      equ 3Ch                     ; thickness of the underline
F_LIGHT     equ 3Eh
F_SLANT     equ 40h
F_OFFSETS   equ 48h                     ; far pointers
F_BITS      equ 4Ch
F_ROW       equ 50h
F_HEIGHT    equ 52h
F_NEXT      equ 54h
F_SIZE      equ 58h

%macro font_header 11                   ; point, top, half, descent, bottom, w, first, last, offsets, bits, next
        dw      1, %1
        db      "Mindset"
        times 25 db 0
        dw      %7, %8, %2, %2, %3, %4, %5, %6, %6, 0, (%2+%5)/2, 1, 1, 5555h, 5555h, 8
        dw      0, 0, %9, 0, %10, 0
        dw      ((%8-%7+1)*%6+15)/16*2, %2+%5
        dw      %11, 0
%endmacro

%if LINES == 200
QUICK_LINES equ 8
%define QUICK_BITS bits_8
small_font:     font_header 8, 4, 3, 1, 2, 6, 32, 127, offsets_6, bits_6, normal_font
normal_font:    font_header 10, 6, 4, 1, 2, 8, 0, 255, offsets_8, bits_8, 0
%else
QUICK_LINES equ 16
%define QUICK_BITS bits_16
small_font:     font_header 8, 9, 6, 2, 3, 6, 32, 127, offsets_6, bits_12, normal_font
normal_font:    font_header 10, 13, 9, 2, 3, 8, 0, 255, offsets_8, bits_16, 0
%endif

; Build the driver's own fonts: 8x8 from the BIOS, with GEM's symbols, and 6x6 from below. With 400
; lines both are twice as high.
make_fonts:
        mov     al,1
        xchg    al,[fonts_made]
        or      al,al
        jz      .first
        ret
.first: mov     ax,cs
        mov     [small_font+F_NEXT+2],ax
        mov     [small_font+F_OFFSETS+2],ax
        mov     [small_font+F_BITS+2],ax
        mov     [normal_font+F_OFFSETS+2],ax
        mov     [normal_font+F_BITS+2],ax
        mov     es,ax
        mov     di,offsets_8
        xor     ax,ax
        mov     cx,257
.eight: stosw
        add     ax,8
        loop    .eight
        mov     ah,25h
        call    bios                    ; es:si = characters 0-127, es:di = 128-255
        push    di
        mov     di,bits_8
        call    .half
        pop     si
        mov     di,bits_8+128
        call    .half
        mov     si,symbols
        mov     di,bits_8
        mov     cx,11
        push    ds
        pop     es
        call    .chars
        mov     di,offsets_6
        xor     ax,ax
        mov     cx,97
.six:   stosw
        add     ax,6
        loop    .six
        mov     si,font_6               ; one byte for each line of a character: pack them
        xor     bp,bp                   ; bit
.char:  mov     bx,bits_6
        mov     cx,6
.line:  mov     di,bp
        shr     di,3
        push    cx
        mov     cx,bp
        and     cl,7
        lodsb
        shl     al,3                    ; 5 dots and a gap
        xor     ah,ah
        xchg    al,ah
        shr     ax,cl
        xchg    al,ah
        or      [bx+di],ax
        pop     cx
        add     bx,72
        loop    .line
        add     bp,6
        cmp     bp,96*6
        jb      .char
%if LINES == 400
        mov     si,bits_8
        mov     di,bits_16
        mov     dx,8
        mov     bx,256
        call    .twice
        mov     si,bits_6
        mov     di,bits_12
        mov     dx,6
        mov     bx,72
.twice: mov     cx,bx                   ; dx lines of bx bytes, each twice
        rep     movsb
        sub     si,bx
        mov     cx,bx
        rep     movsb
        dec     dx
        jnz     .twice
%endif
        ret
.half:  push    es
        push    ds
        push    es
        pop     ds
        push    cs
        pop     es
        mov     cx,128
        call    .chars
        pop     ds
        pop     es
        ret
; cx characters from ds:si, 8 bytes each, to the font at es:di
.chars: push    di
        push    cx
        mov     cx,8
.row:   movsb
        add     di,255
        loop    .row
        pop     cx
        pop     di
        inc     di
        loop    .chars
        ret

; Look for the font with t_id that is as large as t_want allows, plain or at double size.
pick_font:
        mov     word [best],-1
        mov     word [least],7FFFh
        push    ds
        pop     es
        mov     bx,small_font
.font:  mov     ax,[t_id]
        cmp     [es:bx+F_ID],ax
        jne     .next
        mov     ax,[es:bx+F_POINT]
        cmp     word [t_kind],1
        je      .size
        mov     ax,[es:bx+F_TOP]        ; a height counts the line of the baseline, too
        inc     ax
.size:  xor     cx,cx                   ; cx = 0 plain, 1 double
        call    .try
        inc     cx
        add     ax,ax
        call    .try
.next:  call    next_font
        jc      .font
        cmp     word [least],7FFFh
        jne     .found
        mov     word [t_id],1           ; no such font any more
        jmp     pick_font
.found: mov     ax,[font_count]
        mov     [t_count],ax
        jmp     good_font.load
.try:   cmp     ax,[t_want]
        jle     .fits
        cmp     word [best],-1          ; too large: only if all are
        jne     .no
        cmp     ax,[least]
        jge     .no
        jmp     short .take
.fits:  cmp     ax,[best]
        jl      .no
        jg      .better
        cmp     cx,[t_double]           ; the same size: rather not doubled
        jae     .no
.better:
        mov     [best],ax
.take:  mov     [least],ax
        mov     [t_font],bx
        mov     [t_font+2],es
        mov     [t_double],cx
.no:    ret

; es:bx = font -> the next one. Carry clear: there is none. Changes ax, dx.
next_font:
        mov     dx,es
        les     bx,[es:bx+F_NEXT]
        mov     ax,es
        or      ax,ax
        jnz     .yes
        mov     ax,cs                   ; after the driver's own fonts come those that GEM has loaded
        cmp     dx,ax
        jne     .none
        les     bx,[more_fonts]
        mov     ax,es
        or      ax,ax
        jnz     .yes
.none:  clc
        ret
.yes:   stc
        ret

; Get the workstation's font into fh.
good_font:
        mov     ax,[font_count]         ; fonts have come or gone since it was chosen
        cmp     ax,[t_count]
        je      .load
        jmp     pick_font
.load:  mov     si,[t_font]
        mov     ax,[t_font+2]
        push    ds
        pop     es
        mov     di,fh
        mov     cx,F_SIZE/2
        mov     ds,ax
        rep     movsw
        push    cs
        pop     ds
        ret

load_fonts:
        mov     ax,[contrl+14]
        mov     word [more_fonts],0
        mov     [more_fonts+2],ax
        inc     word [font_count]
        xor     cx,cx                   ; count the different faces
        mov     dx,1
        les     bx,[more_fonts]
.next:  mov     ax,es
        or      ax,ax
        jz      .done
        mov     ax,[es:bx+F_ID]
        cmp     ax,dx
        je      .same
        mov     dx,ax
        inc     cx
.same:  les     bx,[es:bx+F_NEXT]
        jmp     .next
.done:  mov     ax,cx
        jmp     one

unload_fonts:
        mov     word [more_fonts+2],0
        inc     word [font_count]
        ret

text_font:
        mov     ax,[intin]
        mov     [t_id],ax
        call    pick_font
        mov     ax,[t_id]
        jmp     one

set_height:
        mov     ax,[ptsin+2]
        mov     word [t_kind],0
        mov     [t_want],ax
        call    pick_font
        jmp     short text_sizes

set_point:
        mov     ax,[intin]
        mov     word [t_kind],1
        mov     [t_want],ax
        call    pick_font
        mov     ax,[fh+F_POINT]
        mov     cl,[t_double]
        shl     ax,cl
        call    one
text_sizes:
        or      byte [back],2
        mov     cl,[t_double]
        mov     ax,[fh+F_CHAR_W]
        shl     ax,cl
        mov     [ptsout],ax
        mov     ax,[fh+F_TOP]
        inc     ax                      ; GEM adds this to the top of a line of text
        shl     ax,cl
        mov     [ptsout+2],ax
        mov     ax,[fh+F_CELL_W]
        shl     ax,cl
        mov     [ptsout+4],ax
        mov     ax,[fh+F_HEIGHT]
        shl     ax,cl
        mov     [ptsout+6],ax
        mov     word [contrl+4],2
        ret

set_rotation:
        mov     ax,[intin]              ; to the nearest 90 degrees
        add     ax,450
        xor     dx,dx
        mov     bx,900
        div     bx
        and     ax,3
        mov     [t_angle],ax
        mul     bx
        mov     [t_angle10],ax
        jmp     one

text_effects:
        mov     ax,[intin]
        and     ax,1Fh
        mov     [t_effects],ax
        jmp     one

text_align:
        mov     ax,[intin]
        cmp     ax,2
        jbe     .h
        xor     ax,ax
.h:     mov     bx,[intin+2]
        cmp     bx,5
        jbe     .v
        xor     bx,bx
.v:     mov     [t_halign],ax
        mov     [t_valign],bx
        mov     [intout+2],bx
        call    one
        mov     word [contrl+8],2
        ret

; ax = character -> dx = where its bits begin, ax = its width
char_bits:
        cmp     ax,[fh+F_LAST]
        jbe     .low
        mov     ax,'?'
.low:   sub     ax,[fh+F_FIRST]
        jae     .ok
        xor     ax,ax
.ok:    mov     bx,ax
        add     bx,bx
        les     di,[fh+F_OFFSETS]
        mov     dx,[es:di+bx]
        mov     ax,[es:di+bx+2]
        sub     ax,dx
        ret

; ax = character -> ax = width with bold and outline, before doubling. Keeps cx, si.
advance:
        call    char_bits
add_effects:
        test    byte [t_effects],1
        jz      .thin
        add     ax,[fh+F_BOLD]
.thin:  test    byte [t_effects],16
        jz      .plain
        inc     ax
        inc     ax
.plain: ret

; Width of the cx characters at si -> ax
text_width:
        xor     bp,bp
        jcxz    .done
.next:  lodsw
        call    advance
        add     bp,ax
        loop    .next
.done:  mov     ax,bp
        mov     cl,[t_double]
        shl     ax,cl
        ret

text_extent:
        call    good_font
        mov     si,intin
        mov     cx,[contrl+6]
        call    text_width
        test    byte [t_effects],4
        jz      .upright
        mov     bx,[fh+F_LEFT]
        add     bx,[fh+F_RIGHT]
        mov     cl,[t_double]
        shl     bx,cl
        add     ax,bx
.upright:
        mov     bx,[fh+F_HEIGHT]
        mov     cl,[t_double]
        shl     bx,cl
        or      byte [back],2
        mov     word [contrl+4],4
        push    ds
        pop     es
        mov     di,ptsout
        xor     dx,dx
        mov     cx,[t_angle]            ; lower left corner first, then around, as the text is turned
        jcxz    .a0
        dec     cx
        jz      .a1
        dec     cx
        jz      .a2
        mov     si,.t3
        jmp     short .put
.a0:    mov     si,.t0
        jmp     short .put
.a1:    mov     si,.t1
        jmp     short .put
.a2:    mov     si,.t2
.put:   mov     cx,8
.next:  push    ax
        lodsb
        cmp     al,1
        pop     ax
        push    ax
        jb      .zero
        je      .store
        mov     ax,bx
        jmp     short .store
.zero:  mov     ax,dx
.store: stosw
        pop     ax
        loop    .next
        ret
.t0:    db      0,0, 1,0, 1,2, 0,2      ; 1 = width, 2 = height
.t1:    db      2,0, 2,1, 0,1, 0,0
.t2:    db      1,2, 0,2, 0,0, 1,0
.t3:    db      0,1, 0,0, 2,0, 2,1

char_width:
        call    good_font
        mov     ax,[intin]
        mov     word [contrl+8],1
        mov     word [contrl+4],3
        or      byte [back],2
        mov     [intout],ax
        cmp     ax,[fh+F_FIRST]
        jb      .none
        cmp     ax,[fh+F_LAST]
        ja      .none
        call    char_bits
        jmp     short .put
.none:  mov     word [intout],-1
        xor     ax,ax
.put:   mov     cl,[t_double]
        shl     ax,cl
        mov     [ptsout],ax
        xor     ax,ax
        mov     [ptsout+2],ax
        mov     [ptsout+4],ax
        mov     [ptsout+6],ax
        mov     [ptsout+8],ax
        mov     [ptsout+10],ax
        ret

; The name of face number intin[0], from 1
font_name:
        mov     cx,[intin]
        push    ds
        pop     es
        mov     bx,small_font
        mov     dx,[es:bx+F_ID]
.next:  dec     cx
        jle     .found
.same:  push    dx
        call    next_font
        pop     dx
        jnc     .last
        cmp     [es:bx+F_ID],dx
        je      .same
        mov     dx,[es:bx+F_ID]
        jmp     .next
.last:  push    ds
        pop     es
        mov     bx,small_font
.found: mov     ax,[es:bx+F_ID]
        call    one
        mov     word [contrl+8],33
        mov     di,2
        mov     cx,32
        xor     ah,ah
.letter:
        mov     al,[es:bx+F_NAME]
        inc     bx
        mov     [intout+di],ax
        inc     di
        inc     di
        loop    .letter
        ret

font_info:
        call    good_font
        mov     ax,[fh+F_FIRST]
        call    one
        mov     ax,[fh+F_LAST]
        mov     [intout+2],ax
        mov     word [contrl+8],2
        mov     word [contrl+4],5
        or      byte [back],2
        push    ds
        pop     es
        mov     di,ptsout
        mov     si,.list
        mov     cl,[t_double]
        mov     dx,10
.next:  lodsw
        mov     bx,ax
        mov     ax,[bx]
        shl     ax,cl
        stosw
        dec     dx
        jnz     .next
        ret
.list:  dw      fh+F_CELL_W, fh+F_BOTTOM, .zero, fh+F_DESCENT, .zero, fh+F_HALF, .zero, fh+F_ASCENT, .zero, fh+F_TOP
.zero:  dw      0

; ---------------------------------------------------------------- text

; Text of a given length: intin = stretch words, stretch letters, then the text
justified:
        call    good_font
        mov     cx,[contrl+6]
        sub     cx,2
        jg      .some
        ret
.some:
        mov     si,intin+4
        push    cx
        push    si
        call    text_width
        mov     dx,[ptsin+4]
        sub     dx,ax                   ; what is missing
        pop     si
        pop     cx
        push    cx
        push    si
        xor     bx,bx                   ; how many gaps
        cmp     word [intin],0
        je      .letters
.count: lodsw
        cmp     ax,' '
        jne     .not_gap
        inc     bx
.not_gap:
        loop    .count
        mov     word [gap_char],' '
        or      bx,bx
        jnz     .share
        cmp     word [intin+2],0
        je      .share
        pop     si
        pop     cx
        push    cx
        push    si
.letters:
        mov     word [gap_char],-1      ; any
        mov     bx,cx
        dec     bx
.share: xor     ax,ax
        or      bx,bx
        jz      .none
        mov     ax,dx
        mov     cl,[t_double]
        sar     ax,cl
        cwd
        idiv    bx
        or      dx,dx                   ; the rest: a pixel more for the first gaps
        jns     .none
        dec     ax
        add     dx,bx
.none:  mov     [gap],ax
        mov     [gap_rest],dx
        or      bx,bx
        jnz     .go
        mov     [gap_rest],bx
.go:    pop     si
        pop     cx
        jmp     short draw_text

text:   call    good_font
        mov     cx,[contrl+6]
        jcxz    .none
        xor     ax,ax
        mov     [gap],ax
        mov     [gap_rest],ax
        mov     si,intin
        jmp     short draw_text
.none:  ret

; The next gap -> ax pixels, for the character in ax. Keeps all others.
next_gap:
        push    bx
        mov     bx,[gap_char]
        cmp     bx,-1
        je      .yes
        cmp     ax,bx
        mov     ax,0
        jne     .done
.yes:   mov     ax,[gap]
        cmp     word [gap_rest],0
        jle     .done
        dec     word [gap_rest]
        inc     ax
.done:  pop     bx
        ret

; Draw the cx characters at si at the point in ptsin. The text is put together in a buffer with one
; bit for each pixel, changed there for bold and so on, turned, and painted at once.
draw_text:
        mov     [tx_count],cx
        mov     [tx_at],si
        mov     byte [quick],0
        call    is_quick
        jnz     .measure
        inc     byte [quick]
        shl     cx,3
        mov     bp,cx
        jmp     short .measured
.measure:
        mov     ax,[gap_rest]
        push    ax
        xor     bp,bp                   ; its width with the gaps
.width: lodsw
        push    ax
        call    advance
        add     bp,ax
        pop     ax
        call    next_gap
        add     bp,ax
        loop    .width
        pop     ax
        mov     [gap_rest],ax
.measured:
        mov     ax,bp
        mov     cl,[t_double]
        shl     ax,cl
        mov     bx,[t_halign]
        dec     bx
        js      .left
        jnz     .right
        shr     ax,1
        jmp     short .right
.left:  xor     ax,ax
.right: mov     [tx_back],ax            ; how far left of the point it begins
        mov     bx,[t_valign]
        add     bx,bx
        mov     bx,[.above+bx]
        mov     ax,[fh+F_TOP]
        sub     ax,[bx]
        cmp     bx,fh+F_DESCENT
        jb      .up
        cmp     bx,fh+F_BOTTOM
        ja      .up
        mov     ax,[fh+F_TOP]
        add     ax,[bx]
.up:    shl     ax,cl
        mov     [tx_up],ax              ; and how far above
        mov     word [tx_phase],0
        cmp     word [t_angle],0
        jne     .compose
        ; not turned: leave out what is off to the left, and use the same pixels in a word as the screen
        mov     dx,[ptsin]
        sub     dx,[tx_back]
        mov     [tx_x],dx
        cmp     byte [quick],0
        je      .careful
        jmp     quick_text
.careful:
        test    byte [t_effects],14h
        jnz     .phase
.skip:  mov     si,[tx_at]
        lodsw
        push    ax
        call    advance
        pop     bx
        push    ax
        mov     ax,bx
        mov     bx,[gap_rest]
        push    bx
        call    next_gap
        pop     bx
        pop     dx
        add     ax,dx
        mov     di,ax
        mov     cl,[t_double]
        shl     ax,cl
        add     ax,[tx_x]
        cmp     ax,[clip_x1]
        jg      .keep
        mov     [tx_x],ax
        sub     bp,di
        mov     [tx_at],si
        dec     word [tx_count]
        jnz     .skip
        ret
.keep:  mov     [gap_rest],bx
.phase: cmp     word [t_double],0
        jne     .compose
        mov     ax,[tx_x]
        and     ax,15
        mov     [tx_phase],ax
.compose:
        mov     word [now_buf],buf_1
        mov     word [other_buf],buf_2
        mov     ax,[fh+F_HEIGHT]
        cmp     ax,88
        jbe     .height
        mov     ax,88
.height:
        mov     [glyph_h],ax
        mov     word [first_row],0
        test    byte [t_effects],16
        jz      .rows
        inc     word [first_row]
        inc     ax
        inc     ax
.rows:  mov     [tx_h],ax
        mov     ax,bp                   ; width: no more than fits
        test    byte [t_effects],4
        jz      .upright
        mov     bx,[fh+F_HEIGHT]
        shr     bx,1
        add     ax,bx
.upright:
        mov     di,ax
        mov     cl,[t_double]
        mov     bx,[tx_h]
        shl     bx,cl
        push    bx
        mov     ax,TEXT_BUF             ; / height = bytes for each line
        xor     dx,dx
        div     bx
        shl     ax,3
        sub     ax,48                   ; the place in the first word, and what effects add
        mov     si,ax
        pop     bx
        cmp     word [t_angle],0
        je      .level
        add     bx,31                   ; turned, every column becomes a line
        shr     bx,4
        add     bx,bx
        mov     ax,TEXT_BUF
        xor     dx,dx
        div     bx
        cmp     si,ax
        jbe     .level
        mov     si,ax
.level:  mov     bx,TEXT_W
        cmp     bx,si
        jbe     .room
        mov     bx,si
.room:  shr     bx,cl
        mov     ax,di
        cmp     ax,bx
        jbe     .fits
        mov     ax,bx
.fits:  mov     [tx_w],ax
        add     ax,[tx_phase]
        add     ax,31
        shr     ax,4
        add     ax,ax
        mov     [buf_row],ax
        mov     cx,[tx_h]
        mul     cx
        mov     cx,ax
        shr     cx,1
        inc     cx
        push    ds
        pop     es
        mov     di,[now_buf]
        xor     ax,ax
        rep     stosw

        mov     ax,[tx_phase]
        test    byte [t_effects],16
        jz      .pen
        inc     ax
.pen:   mov     [pen],ax
        mov     si,[tx_at]
.char:  lodsw
        push    si
        push    ax
        call    char_bits
        push    ax
        mov     bx,[pen]
        sub     bx,[tx_phase]
        add     bx,ax
        cmp     bx,[tx_w]               ; the rest is off to the right
        ja      .full
        call    glyph
        pop     ax
        call    add_effects
        add     [pen],ax
        pop     ax
        call    next_gap
        add     [pen],ax
        pop     si
        dec     word [tx_count]
        jnz     .char
        jmp     short .effects
.full:  mov     ax,[tx_w]               ; as much of this one as there is room for
        add     ax,[tx_phase]
        sub     ax,[pen]
        jle     .no_part
        call    glyph
.no_part:
        add     sp,6
.effects:
        call    apply_effects
        cmp     word [t_double],0
        je      .turn
        call    double_text
.turn:  mov     ax,[ptsin]
        mov     bx,[ptsin+2]
        mov     cx,[t_angle]
        jcxz    .flat
        call    turn_text
        jmp     short .place
.flat:  mov     ax,[tx_x]
        sub     bx,[tx_up]
.place: mov     [b_dx],ax
        mov     [b_dy],bx
        mov     ax,[tx_phase]
        mov     [b_sx],ax
        mov     word [b_sy],0
        mov     ax,[tx_w]
        mov     [b_w],ax
        mov     ax,[tx_h]
        mov     [b_h],ax
        mov     ax,cs
        mov     [source+P_SEG],ax
        mov     ax,[now_buf]
        mov     [source+P_OFF],ax
        mov     ax,[buf_row]
        mov     [source+P_ROW],ax
        mov     word [source+P_SCREEN],0
        mov     ax,[screen]
        mov     [target+P_SEG],ax
        mov     word [target+P_OFF],0
        mov     word [target+P_ROW],ROW
        mov     word [target+P_SCREEN],1
        mov     ax,[t_color]
        call    one_color
        jmp     paint
.above: dw      .zero, fh+F_HALF, fh+F_ASCENT, fh+F_BOTTOM, fh+F_DESCENT, fh+F_TOP
.zero:  dw      0

; Zero flag: the text can be done the quick way. That needs the driver's own normal font, not turned,
; without gaps, double size, bold, slant or outline. Changes ax.
is_quick:
        cmp     word [fh+F_OFFSETS],offsets_8
        jne     .no
        mov     ax,cs
        cmp     [fh+F_OFFSETS+2],ax
        jne     .no
        mov     ax,[gap]
        or      ax,[gap_rest]
        or      ax,[t_angle]
        or      ax,[t_double]
        jnz     .no
        test    byte [t_effects],15h
.no:    ret

QUICK_ROW   equ 88                      ; bytes for each line in the buffer
; dx = x of the first character. All are 8 pixels wide, so each line of one is a byte.
quick_text:
        mov     cx,[tx_count]
        mov     si,[tx_at]
        mov     ax,[clip_x1]
        sub     ax,dx
        jle     .left
        shr     ax,3                    ; leave out what is off to the left
        sub     cx,ax
        jle     .out
        shl     ax,3
        add     dx,ax
        shr     ax,2
        add     si,ax
        mov     [tx_x],dx
.left:  mov     ax,[clip_x2]            ; and to the right
        sub     ax,dx
        jge     .right
.out:   ret
.right: shr     ax,3
        inc     ax
        cmp     cx,ax
        jbe     .all
        mov     cx,ax
.all:   mov     ax,cx
        shl     ax,3
        mov     [tx_w],ax
        and     dx,8                    ; in the same half of a word as on the screen
        mov     [tx_phase],dx
        add     ax,dx
        mov     [pen],ax                ; for the underline
        shr     dx,3
        mov     di,buf_1
        mov     [now_buf],di
        mov     word [other_buf],buf_2
        add     di,dx
        mov     word [buf_row],QUICK_ROW
        mov     word [first_row],0
        mov     word [tx_h],QUICK_LINES
.char:  lodsw
        or      ah,ah
        jz      .known
        mov     ax,'?'
.known: mov     bx,ax
%assign line 0
%rep QUICK_LINES
        mov     al,[QUICK_BITS+256*line+bx]
        mov     [QUICK_ROW*line+di],al
%assign line line+1
%endrep
        inc     di
        dec     cx
        jz      .put
        jmp     .char
.put:   jmp     draw_text.effects
%undef line

; Put the character whose bits begin at dx, ax wide, into the buffer at "pen".
glyph:  or      ax,ax
        jg      .some
        ret
.some:
        mov     bx,dx
        mov     dx,[pen]
.piece: push    ax                      ; up to 16 pixels across at a time
        push    bx
        push    dx
        mov     cx,ax
        cmp     cx,16
        jbe     .narrow
        mov     cx,16
.narrow:
        mov     bp,0FFFFh
        shr     bp,cl
        cmp     cl,16
        jne     .mask
        xor     bp,bp
.mask:  not     bp                      ; bp = the bits that belong to it
        push    dx
        mov     ax,[first_row]
        mul     word [buf_row]
        mov     di,ax
        pop     dx
        add     di,[now_buf]
        mov     ax,dx
        shr     ax,3
        add     di,ax
        and     dl,7
        mov     dh,dl                   ; dh = shift in the buffer
        mov     dl,bl
        and     dl,7                    ; dl = shift in the font
        shr     bx,3
        push    ds
        pop     es
        mov     cx,[glyph_h]
        push    ds
        lds     si,[fh+F_BITS]
        add     si,bx
        mov     bx,cx
        or      dx,dx
        jnz     .slow
        cmp     bp,0FF00h
        jne     .slow
.byte:  mov     al,[si]                 ; 8 pixels, nothing to shift
        mov     [es:di],al
        add     si,[cs:fh+F_ROW]
        add     di,[cs:buf_row]
        loop    .byte
        jmp     short .end
.slow:  push    cx
        mov     ax,[si]
        xchg    al,ah
        mov     bl,[si+2]
        xor     bh,bh
        mov     cl,dl
        shl     ax,cl
        shl     bx,cl
        or      al,bh
        and     ax,bp
        mov     bx,ax
        mov     cl,dh
        shr     ax,cl
        xchg    al,ah
        or      [es:di],ax
        mov     cl,8
        sub     cl,dh
        shl     bx,cl
        or      [es:di+2],bl
        add     si,[cs:fh+F_ROW]
        add     di,[cs:buf_row]
        pop     cx
        loop    .slow
.end:   pop     ds
        pop     dx
        pop     bx
        pop     ax
        add     dx,16
        add     bx,16
        sub     ax,16
        jle     .none
        jmp     .piece
.none:  ret

; Shift the buffer line at si right by cx pixels.
shift_line:
        jcxz    .done
        push    di
        mov     bx,cx
        shr     bx,3                    ; whole bytes
        and     cl,7
        mov     di,[buf_row]
        dec     di                      ; from right to left
.next:  xor     ax,ax
        mov     bp,di
        sub     bp,bx
        js      .put
        push    bx
        mov     bx,bp
        mov     al,[si+bx]
        or      bx,bx
        jz      .first
        mov     ah,[si+bx-1]
.first: pop     bx
        shr     ax,cl
.put:   push    bx
        mov     bx,di
        mov     [si+bx],al
        pop     bx
        dec     di
        jns     .next
        pop     di
.done:  ret

apply_effects:
        test    byte [t_effects],1
        jz      .no_bold
        mov     cx,[fh+F_BOLD]          ; bold: each line on top of itself, one pixel to the right
        jcxz    .no_bold
.bold:  push    cx
        mov     si,[now_buf]
        mov     cx,[tx_h]
.b_line:
        mov     di,[buf_row]
        dec     di
.b_byte:
        mov     bx,di
        mov     al,[si+bx]
        xor     ah,ah
        or      bx,bx
        jz      .b_first
        mov     ah,[si+bx-1]
.b_first:
        shr     ax,1
        or      [si+bx],al
        dec     di
        jns     .b_byte
        add     si,[buf_row]
        loop    .b_line
        pop     cx
        loop    .bold
.no_bold:
        test    byte [t_effects],4
        jz      .no_slant
        mov     dx,[fh+F_SLANT]         ; slanted: further to the right from line to line, upwards
        mov     ax,[tx_h]
        dec     ax
        mul     word [buf_row]
        mov     si,ax
        add     si,[now_buf]
        mov     dx,[fh+F_SLANT]
        mov     cx,[tx_h]
        xor     di,di
.s_line:
        ror     dx,1
        adc     di,0
        push    cx
        push    dx
        mov     cx,di
        call    shift_line
        pop     dx
        pop     cx
        sub     si,[buf_row]
        loop    .s_line
.no_slant:
        test    byte [t_effects],8
        jz      .no_line
        mov     ax,[fh+F_TOP]           ; underline
        inc     ax
        add     ax,[first_row]
        mov     cx,[fh+F_LINE]
.u_line:
        cmp     ax,[tx_h]
        jae     .no_line
        push    ax
        push    cx
        mul     word [buf_row]
        mov     di,ax
        add     di,[now_buf]
        mov     dx,[tx_phase]
        mov     cx,[pen]
        sub     cx,dx
        jle     .u_done
.u_dot: mov     bx,dx
        shr     bx,3
        push    cx
        mov     cl,dl
        and     cl,7
        mov     al,80h
        shr     al,cl
        or      [di+bx],al
        pop     cx
        inc     dx
        loop    .u_dot
.u_done:
        pop     cx
        pop     ax
        inc     ax
        loop    .u_line
.no_line:
        test    byte [t_effects],16
        jz      .no_outline
        call    outline
.no_outline:
        test    byte [t_effects],2
        jz      .no_light
        mov     dx,[fh+F_LIGHT]         ; light: every other pixel
        cmp     byte [quick],0
        je      .l_ready
        mov     cx,[tx_x]               ; the same pixels of the screen, wherever the text begins
        and     cl,7
        rol     dx,cl
.l_ready:
        xchg    dl,dh
        mov     si,[now_buf]
        mov     cx,[tx_h]
.l_line:
        push    cx
        mov     cx,[buf_row]
        shr     cx,1
        push    si
.l_word:
        and     [si],dx
        inc     si
        inc     si
        loop    .l_word
        pop     si
        add     si,[buf_row]
        ror     dx,1
        pop     cx
        loop    .l_line
.no_light:
        ret

; Outline: all pixels next to one of the letter's, but not the letter itself
outline:
        push    ds
        pop     es
        mov     si,[now_buf]
        mov     di,[other_buf]
        mov     ax,[tx_h]
        mul     word [buf_row]
        mov     cx,ax
        push    cx
        xor     bx,bx
.near:  mov     al,[si+bx]              ; left, itself, right
        mov     dl,al
        mov     ah,[si+bx+1]
        mov     dh,ah
        xchg    al,ah
        shl     ax,1
        or      dl,ah
        mov     al,[si+bx]
        xor     ah,ah
        or      bx,bx
        jz      .no_left
        mov     ah,[si+bx-1]
.no_left:
        shr     ax,1
        or      dl,al
        mov     [di+bx],dl
        inc     bx
        loop    .near
        pop     cx
        xor     bx,bx
        mov     dx,[buf_row]
.up:    mov     al,[di+bx]              ; and the same from the lines above and below
        push    di
        cmp     bx,dx
        jb      .no_up
        sub     di,dx
        or      al,[di+bx]
        add     di,dx
.no_up: add     di,dx
        cmp     cx,dx
        jbe     .no_down
        or      al,[di+bx]
.no_down:
        pop     di
        mov     ah,[si+bx]
        not     ah
        and     al,ah
        mov     [si+bx],al
        inc     bx
        loop    .up
        ret

; Twice as wide and high, from one buffer to the other
double_text:
        push    ds
        pop     es
        mov     si,[now_buf]
        mov     di,[other_buf]
        mov     [now_buf],di
        mov     [other_buf],si
        mov     cx,[tx_h]
.line:  push    cx
        mov     dx,di
        mov     cx,[buf_row]
.byte:  lodsb
        mov     bl,al
        xor     bh,bh
        add     bx,bx
        mov     ax,[expand+bx]
        stosw
        loop    .byte
        push    si
        mov     si,dx
        mov     cx,[buf_row]
        rep     movsw
        pop     si
        pop     cx
        loop    .line
        shl     word [buf_row],1
        shl     word [tx_w],1
        shl     word [tx_h],1
        ret

; Turn the text by t_angle, from one buffer to the other. ax, bx = the point it belongs to -> its
; upper left corner.
turn_text:
        cmp     cx,2
        je      .half
        jb      .up
        add     ax,[tx_up]              ; 270 degrees: downwards
        sub     ax,[tx_h]
        inc     ax
        sub     bx,[tx_back]
        jmp     short .go
.up:    sub     ax,[tx_up]              ; 90 degrees: upwards
        add     bx,[tx_back]
        sub     bx,[tx_w]
        inc     bx
        jmp     short .go
.half:  add     ax,[tx_back]            ; upside down
        sub     ax,[tx_w]
        inc     ax
        add     bx,[tx_up]
        sub     bx,[tx_h]
        inc     bx
.go:    push    ax
        push    bx
        push    ds
        pop     es
        mov     bx,[tx_w]               ; the new width and line length
        mov     dx,[tx_h]
        test    cl,1
        jz      .same
        xchg    bx,dx
.same:  mov     [turn_w],bx
        mov     [turn_h],dx
        add     bx,15
        shr     bx,4
        add     bx,bx
        mov     [turn_row],bx
        mov     ax,bx
        mul     dx
        mov     cx,ax
        mov     di,[other_buf]
        xor     al,al
        rep     stosb
        mov     si,[now_buf]
        xor     dx,dx                   ; dx = line, cx = column in the old one
.line:  xor     cx,cx
.dot:   mov     bx,cx
        shr     bx,3
        push    cx
        and     cl,7
        mov     al,[si+bx]
        shl     al,cl
        pop     cx
        or      al,al
        jns     .next
        push    cx
        push    dx
        mov     ax,cx                   ; 270: x = height-1-line, y = column
        mov     bx,[tx_h]
        dec     bx
        sub     bx,dx
        cmp     word [t_angle],2
        ja      .put
        je      .around
        mov     bx,dx                   ; 90: x = line, y = width-1-column
        mov     ax,[tx_w]
        dec     ax
        sub     ax,cx
        jmp     short .put
.around:
        mov     ax,bx                   ; 180: x = width-1-column, y = height-1-line
        mov     bx,[tx_w]
        dec     bx
        sub     bx,cx
.put:   mul     word [turn_row]
        mov     di,ax
        add     di,[other_buf]
        mov     cl,bl
        and     cl,7
        shr     bx,3
        mov     al,80h
        shr     al,cl
        or      [di+bx],al
        pop     dx
        pop     cx
.next:  inc     cx
        cmp     cx,[tx_w]
        jb      .dot
        add     si,[buf_row]
        inc     dx
        cmp     dx,[tx_h]
        jb      .line
        mov     ax,[turn_w]
        mov     [tx_w],ax
        mov     ax,[turn_h]
        mov     [tx_h],ax
        mov     ax,[turn_row]
        mov     [buf_row],ax
        mov     ax,[other_buf]
        xchg    ax,[now_buf]
        mov     [other_buf],ax
        pop     bx
        pop     ax
        ret

; ---------------------------------------------------------------- the mouse and its pointer

; The BIOS calls this at the start of each vertical blank, 60 times a second, in graphics modes.
frame:  pusha
        push    ds
        push    es
%ifdef LACED
        test    ax,100h                 ; which lines come next? Then show their half from there on
        mov     ax,4210h
        jz      .half
        inc     ax
.half:  int     0EEh
%endif
        mov     ax,cs
        mov     ds,ax
        mov     al,1
        xchg    al,[in_frame]
        or      al,al
        jnz     .busy
        pushf
        pop     dx
        cli
        mov     [frame_ss],ss
        mov     [frame_sp],sp
        mov     ss,[own_cs]
        mov     sp,frame_top
        push    dx
        popf
        cld
        call    look
        call    update_pointer
        cli
        mov     ss,[frame_ss]
        mov     sp,[frame_sp]
        mov     byte [in_frame],0
.busy:  pop     es
        pop     ds
        popa
        retf

far_return:
        retf
interrupt_return:
        iret

; Is MOUSE.COM of this project in memory? Then ask it, because both cannot read the mouse.
find_mouse:
        mov     ax,cs
        mov     [own_cs],ax
        xor     ax,ax
        mov     [buttons],al
        mov     [known],al
        mov     [socket],al
        mov     [resident],al
        call    forget
        mov     es,ax
        les     di,[es:33h*4]
        cmp     di,8
        jb      .no
        sub     di,8
        mov     si,resident_name
        mov     cx,4
        repe    cmpsw
        jne     .no
        inc     byte [resident]
        xor     ax,ax
        int     33h
        ret
.no:    mov     ah,1Fh                  ; forget what the mouse did before
        int     0EEh
        ret

forget: push    ax
        xor     ax,ax
        mov     [waiting],ax
        mov     [waiting+2],ax
        mov     [waiting+4],ax
        mov     [waiting+6],ax
        pop     ax
        ret

; Read the mouse. Tell GEM about movement and buttons.
look:   cmp     byte [resident],0
        je      .bios
        mov     ax,3
        int     33h
        push    bx
        mov     ax,0Bh
        int     33h
        pop     ax
        and     al,3
        sar     cx,1                    ; it counts two for each step
        sar     dx,1
        mov     bx,cx
        mov     cx,dx
        jmp     .moved
.bios:  mov     ah,1Fh
        int     0EEh                    ; socket A: al, bx, cx; B: ah, dx, si
        cld
        cmp     byte [socket],0
        je      .first
        xchg    al,ah
        xchg    bx,dx
        xchg    cx,si
; The BIOS does not say what is plugged in. A joystick or an empty socket gives the same number for
; X and Y each time anything is moved, and never 0. A mouse gives 0 when it lies still.
.first: cmp     bx,cx
        jne     .found
        cmp     dx,si
        jne     .other
        test    bx,bx
        jnz     .not0
        test    dx,dx
        jnz     .found                  ; 0 here, the same twice there
        jmp     short .check            ; nothing has moved
.not0:  test    dx,dx
        jnz     .check                  ; perhaps a mouse going diagonally: no news
.other: xor     byte [socket],1
        xchg    al,ah
        mov     bx,dx
        mov     cx,si
        add     bx,[waiting+4]
        add     cx,[waiting+6]
        jmp     short .known
.found: add     bx,[waiting]
        add     cx,[waiting+2]
.known: mov     byte [known],1
        call    forget
        jmp     short .sure
.check: cmp     byte [known],0
        jne     .sure
        add     [waiting],bx            ; for when it is clear where the mouse is
        add     [waiting+2],cx
        add     [waiting+4],dx
        add     [waiting+6],si
        ret
.sure:  not     al                      ; a switch that is on reads as 0
        shr     al,4
        and     al,3                    ; 1 left, 2 right
.moved: push    ax
        mov     ax,bx
        or      ax,cx
        jz      .still
%if WIDTH == 640
        add     bx,bx                   ; one step is 1/320 of the width and 1/200 of the height
%endif
%if LINES == 400
        add     cx,cx
%endif
        add     bx,[mouse_x]
        jns     .left
        xor     bx,bx
.left:  cmp     bx,WIDTH-1
        jle     .right
        mov     bx,WIDTH-1
.right: add     cx,[mouse_y]
        jns     .top
        xor     cx,cx
.top:   cmp     cx,LINES-1
        jle     .low
        mov     cx,LINES-1
.low:   cmp     bx,[mouse_x]
        jne     .tell
        cmp     cx,[mouse_y]
        je      .still
.tell:  call    far [move_to]           ; it may change bx and cx
        mov     [mouse_x],bx
        mov     [mouse_y],cx
        call    far [draw_to]
.still: pop     ax
        xor     ah,ah
        cmp     al,[buttons]
        je      .done
        mov     [buttons],al
        mov     bx,ax
        call    far [button_to]
.done:  cld
        ret

; Put the pointer at bx, cx. GEM may call this too. Keeps all registers.
place_pointer:
        pushf
        pusha
        push    ds
        push    es
        mov     ax,cs
        mov     ds,ax
        cld
        mov     [point_x],bx
        mov     [point_y],cx
        call    update_pointer
        pop     es
        pop     ds
        popa
        popf
        retf

; Make the screen show what "hidden", point_x and point_y say. Whoever comes second leaves it to the
; next frame.
update_pointer:
        mov     al,1
        xchg    al,[drawing]
        or      al,al
        jnz     .no
        cmp     byte [graphics],0
        je      .done
        cmp     word [hidden],0
        jle     .show
        cmp     byte [drawn],0
        je      .done
        call    erase
        jmp     short .done
.show:  mov     bx,[point_x]
        sub     bx,[hot_x]
        mov     cx,[point_y]
        sub     cx,[hot_y]
        cmp     byte [drawn],0
        je      .draw
        cmp     bx,[drawn_x]
        jne     .move
        cmp     cx,[drawn_y]
        je      .done
.move:  push    bx
        push    cx
        call    erase
        pop     cx
        pop     bx
.draw:  mov     [drawn_x],bx
        mov     [drawn_y],cx
        call    draw_pointer
.done:  mov     byte [drawing],0
.no:    ret

P_WORDS     equ 1+DEPTH                 ; words across that 16 pixels can touch

draw_pointer:
        mov     byte [drawn],1
        mov     ax,bx                   ; bx, cx = upper left corner, perhaps outside
%if DEEP == 4
        and     al,3
        sar     bx,2
%elif DEEP == 2
        and     al,7
        sar     bx,3
%else
        and     al,15
        sar     bx,4
%endif
        mov     [pt_shift],al
        mov     [pt_word],bx
        to_line cx
        add     di,bx
        add     di,bx
        mov     [pt_di],di
        mov     [pt_y],cx
        mov     si,mask
        mov     bp,under
        mov     cx,16
.line:  push    cx
        mov     ax,[pt_y]
        cmp     ax,LINES-1
        ja      .skip                   ; above or below
        mov     ax,[si]
        mov     di,pt_mask
        call    .shift
        mov     ax,[si+32]
        mov     di,pt_data
        call    .shift
        mov     di,[pt_di]
        mov     cx,[pt_word]
        xor     bx,bx
.word:  cmp     cx,ROW/2-1
        ja      .next                   ; left or right of the screen
        mov     ax,[es:di]
        mov     [ds:bp],ax
        mov     dx,[pt_mask+bx]
        xor     ax,[mask_color]
        not     dx
        and     ax,dx
        xor     ax,[mask_color]
        mov     dx,[pt_data+bx]
        xor     ax,[data_color]
        not     dx
        and     ax,dx
        xor     ax,[data_color]
        mov     [es:di],ax
.next:  inc     di
        inc     di
        inc     bp
        inc     bp
        inc     cx
        inc     bx
        inc     bx
        cmp     bx,P_WORDS*2
        jb      .word
        jmp     short .down
.skip:  add     bp,P_WORDS*2
.down:
%ifdef LACED
        mov     di,[pt_di]
        next_line a
        mov     [pt_di],di
%else
        add     word [pt_di],ROW
%endif
        inc     word [pt_y]
        inc     si
        inc     si
        pop     cx
        dec     cx
        jz      .drawn
        jmp     .line
.drawn: ret
; 16 pixels in ax -> words at di, in the screen's form
.shift: mov     dx,ax
        xor     ax,ax
        mov     cl,[pt_shift]
        xor     ch,ch
        jcxz    .ready
.bit:   shr     dx,1
        rcr     ax,1
        loop    .bit
.ready:
%if DEEP == 4
        mov     cx,4
.four:  call    .nibble
        loop    .four
        mov     dx,ax
.nibble:
        rol     dx,4
        mov     bx,dx
        and     bx,15
        add     bx,bx
        mov     bx,[nibbles+bx]
        mov     [di],bx
        inc     di
        inc     di
%elif DEEP == 2
        mov     bl,dh
        xor     bh,bh
        add     bx,bx
        mov     cx,[expand+bx]
        mov     [di],cx
        mov     bl,dl
        xor     bh,bh
        add     bx,bx
        mov     cx,[expand+bx]
        mov     [di+2],cx
        mov     bl,ah
        xor     bh,bh
        add     bx,bx
        mov     cx,[expand+bx]
        mov     [di+4],cx
%else
        xchg    dl,dh
        xchg    al,ah
        mov     [di],dx
        mov     [di+2],ax
%endif
        ret

; Put back what was under the pointer.
erase:  mov     byte [drawn],0
        mov     bx,[drawn_x]
        mov     ax,[drawn_y]
%if DEEP == 4
        sar     bx,2
%elif DEEP == 2
        sar     bx,3
%else
        sar     bx,4
%endif
        to_line ax
        add     di,bx
        add     di,bx
        mov     si,under
        mov     cx,16
.line:  push    cx
        push    di
        cmp     ax,LINES-1
        ja      .skip
        mov     dx,bx
        mov     cx,P_WORDS
.word:  cmp     dx,ROW/2-1
        ja      .next
        movsw
        dec     si
        dec     si
        dec     di
        dec     di
.next:  inc     si
        inc     si
        inc     di
        inc     di
        inc     dx
        loop    .word
        jmp     short .down
.skip:  add     si,P_WORDS*2
.down:  pop     di
        next_line d
        inc     ax
        pop     cx
        loop    .line
        ret

show_pointer:
        cmp     word [intin],0          ; 0: show it, no matter how often it was hidden
        jne     .count
        mov     word [hidden],1
.count: cmp     word [hidden],0
        jle     .done
        dec     word [hidden]
.done:  jmp     update_pointer

hide_pointer:
        inc     word [hidden]
        jmp     update_pointer

pointer_form:
        inc     word [hidden]
        call    update_pointer
        push    ds
        pop     es
        mov     ax,[intin]
        and     ax,15
        mov     [hot_x],ax
        mov     ax,[intin+2]
        and     ax,15
        mov     [hot_y],ax
        mov     ax,[intin+6]
        call    good_color
        call    pixel
        mov     [mask_color],ax
        mov     ax,[intin+8]
        call    good_color
        call    pixel
        mov     [data_color],ax
        mov     si,intin+10
        mov     di,mask
        mov     cx,32
        rep     movsw
        dec     word [hidden]
        jmp     update_pointer

get_mouse:
        mov     al,[buttons]
        xor     ah,ah
        call    one
; The pointer's place, as the first point of the answer
where:  pushf
        cli
        mov     ax,[mouse_x]
        mov     bx,[mouse_y]
        popf
        mov     [ptsout],ax
        mov     [ptsout+2],bx
        mov     word [contrl+4],1
        ret

button_vector:
        mov     di,button_to
        jmp     short exchange
move_vector:
        mov     di,move_to
        jmp     short exchange
pointer_vector:
        mov     di,draw_to
; Swap the far pointer at di for the caller's.
exchange:
        or      byte [back],1
        mov     ax,[contrl+14]
        mov     dx,[contrl+16]
        pushf
        cli
        xchg    ax,[di]
        xchg    dx,[di+2]
        popf
        mov     [contrl+18],ax
        mov     [contrl+20],dx
        ret

timer_vector:
        cmp     byte [timer_on],0
        jne     .on
        mov     byte [timer_on],1
        xor     ax,ax
        mov     es,ax
        cli
        mov     ax,tick
        xchg    ax,[es:1Ch*4]
        mov     [old_tick],ax
        mov     ax,cs
        xchg    ax,[es:1Ch*4+2]
        mov     [old_tick+2],ax
        sti
.on:    mov     di,tick_to
        call    exchange
        mov     ax,55                   ; 1/1000 s between two calls
        jmp     one

timer_off:
        cmp     byte [timer_on],0
        je      .no
        mov     byte [timer_on],0
        xor     ax,ax
        mov     es,ax
        cli
        mov     ax,[old_tick]
        mov     [es:1Ch*4],ax
        mov     ax,[old_tick+2]
        mov     [es:1Ch*4+2],ax
        sti
.no:    ret

tick:   pusha
        push    ds
        push    es
        pushf                           ; it ends like an interrupt, with iret
        call    far [cs:tick_to]
        pop     es
        pop     ds
        popa
        jmp     far [cs:old_tick]

; ---------------------------------------------------------------- keyboard and other input

; Request (1) or sample (2) for each kind of device
input_mode:
        mov     bx,[intin]
        mov     ax,[intin+2]
        dec     bx
        cmp     bx,3
        ja      .no
        mov     [in_modes+bx],al
        jmp     one
.no:    ret

get_input_mode:
        mov     bx,[intin]
        dec     bx
        and     bx,3
        mov     al,[in_modes+bx]
        xor     ah,ah
        jmp     one

get_shift:
        mov     ah,2
        int     16h
        and     ax,15
        jmp     one

; Zero flag clear: a key is waiting, ax = its code, which stays there.
key_waits:
        mov     ah,1
        int     16h
        ret

read_key:
        xor     ah,ah
        int     16h
        ret

locator:
.wait:  call    key_waits
        jnz     .key
        mov     al,[buttons]
        test    al,1
        mov     ax,20h
        jnz     .end
        test    byte [buttons],2
        mov     ax,21h
        jnz     .end
        cmp     byte [in_modes],1
        je      .wait
        jmp     where                   ; sample: only the place
.key:   call    read_key
        xor     ah,ah
.end:   call    one
        jmp     where

valuator:
        mov     ax,[intin]
        jmp     one

choice: cmp     byte [in_modes+2],1
        je      .read
        call    key_waits
        jz      .no
.read:  call    read_key                ; F1 to F10 = 1 to 10, others: the character
        or      al,al
        jnz     .char
        sub     ah,3Ah
        mov     al,ah
.char:  xor     ah,ah
        jmp     one
.no:    ret

; intin[0] = most characters; below 0: with the key's number in the upper byte
string: mov     cx,[intin]
        xor     di,di
        or      cx,cx
        jns     .count
        neg     cx
        inc     di
.count: cmp     cx,127
        jbe     .few
        mov     cx,127
.few:   xor     si,si
.next:  jcxz    .done
        cmp     byte [in_modes+3],1
        je      .read
        call    key_waits
        jz      .done
.read:  call    read_key
        or      di,di
        jnz     .store
        xor     ah,ah
.store: mov     [intout+si],ax
        inc     si
        inc     si
        dec     cx
        cmp     al,13
        jne     .next
.done:  shr     si,1
        mov     [contrl+8],si
        ret

; ---------------------------------------------------------------- escapes: the text screen

escape: mov     bx,[contrl+10]
        dec     bx
        cmp     bx,18
        ja      .no
        add     bx,bx
        jmp     [.list+bx]
.no:    ret
.list:  dw      .cells, graphics_on_again, text_on, .up, .down, .right, .left, .home, .rest, .line
        dw      .place, .print, .reverse, .normal, .where, .mouse, .no, .show, .hide
.cells: mov     word [intout],25
        mov     word [intout+2],80
        mov     word [contrl+8],2
        ret
.up:    call    .cursor
        sub     dh,1
        jnc     .move
        ret
.down:  call    .cursor
        cmp     dh,24
        jae     .no
        inc     dh
        jmp     short .move
.right: call    .cursor
        cmp     dl,79
        jae     .no
        inc     dx
        jmp     short .move
.left:  call    .cursor
        sub     dl,1
        jnc     .move
        ret
.home:  xor     dx,dx
.move:  mov     ah,2
        xor     bh,bh
        int     10h
        ret
.rest:  call    .line
        call    .cursor
        cmp     dh,24
        jae     .no
        inc     dh
        mov     ch,dh
        xor     cl,cl
        mov     dx,184Fh
        jmp     short .clear
.line:  call    .cursor
        mov     cx,dx
        mov     dl,79
.clear: mov     ax,0600h
        mov     bh,7
        int     10h
        ret
.place: mov     dh,[intin]
        mov     dl,[intin+2]
        dec     dh
        dec     dl
        cmp     dh,24
        ja      .off
        cmp     dl,79
        ja      .off
        jmp     .move
.off:   ret
.print: mov     cx,[contrl+6]
        jcxz    .reverse
        mov     si,intin
.char:  lodsw
        push    si
        push    cx
        mov     ah,0Eh
        mov     bx,7
        int     10h
        pop     cx
        pop     si
        loop    .char
.reverse:
.normal:
        ret
.where: call    .cursor
        mov     al,dh
        xor     ah,ah
        inc     ax
        mov     [intout],ax
        mov     al,dl
        inc     ax
        mov     [intout+2],ax
        mov     word [contrl+8],2
        ret
.mouse: mov     ax,1
        jmp     one
.show:  mov     ax,[ptsin]
        mov     [mouse_x],ax
        mov     [point_x],ax
        mov     ax,[ptsin+2]
        mov     [mouse_y],ax
        mov     [point_y],ax
        mov     word [hidden],0
        jmp     update_pointer
.hide:  mov     word [hidden],1
        jmp     update_pointer
.cursor:
        mov     ah,3
        xor     bh,bh
        int     10h
        ret

graphics_on_again:
        cmp     byte [graphics],0
        jne     .on
        jmp     graphics_on
.on:    jmp     clear_screen

text_on:
        jmp     graphics_off

; ---------------------------------------------------------------- tables

pixels:                                 ; for GEM's colors: white, black, red, green and so on
%if DEEP == 4
        dw      0000h, 0FFFFh, 1111h, 2222h, 4444h, 6666h, 3333h, 5555h
        dw      7777h, 8888h, 9999h, 0AAAAh, 0CCCCh, 0EEEEh, 0BBBBh, 0DDDDh
indexes:                                ; and back
        db      0, 2, 3, 6, 4, 7, 5, 8, 9, 10, 11, 14, 12, 15, 13, 1
nibbles:                                ; 4 bits -> 4 pixels, in the order of the screen's bytes
        dw      0000h, 0F00h, 0F000h, 0FF00h, 000Fh, 0F0Fh, 0F00Fh, 0FF0Fh
        dw      00F0h, 0FF0h, 0F0F0h, 0FFF0h, 00FFh, 0FFFh, 0F0FFh, 0FFFFh
%elif DEEP == 2
        dw      0, 0FFFFh, 5555h, 0AAAAh
indexes:
        db      0, 2, 3, 1
%else
        dw      0, 0FFFFh
indexes:
        db      0, 1
%endif

%ifdef LACED
only_second:
        db      "This screen driver needs a Mindset II.", 13, 10, "$"
%endif

styles: dw      0FFFFh, 0FFF0h, 0E0E0h, 0FF18h, 0FF00h, 0F198h

resident_name:
        db      "MINDSETM"
full:   dw      0FFFFh
empty:  dw      0

%macro rows 8
%rep 8
        db      %1, %1
%rotate 1
%endrep
%endmacro
patterns:
        rows    88h, 00h, 00h, 00h, 88h, 00h, 00h, 00h     ; 1-8: from light to full
        rows    88h, 00h, 22h, 00h, 88h, 00h, 22h, 00h
        rows    0AAh, 00h, 0AAh, 00h, 0AAh, 00h, 0AAh, 00h
        rows    0AAh, 55h, 0AAh, 55h, 0AAh, 55h, 0AAh, 55h
        rows    0EEh, 55h, 0BBh, 55h, 0EEh, 55h, 0BBh, 55h
        rows    0FFh, 55h, 0FFh, 55h, 0FFh, 55h, 0FFh, 55h
        rows    0FFh, 0DDh, 0FFh, 77h, 0FFh, 0DDh, 0FFh, 77h
        rows    0FFh, 0FFh, 0FFh, 0FFh, 0FFh, 0FFh, 0FFh, 0FFh
        rows    0FFh, 80h, 80h, 80h, 0FFh, 08h, 08h, 08h   ; 9: bricks
        rows    81h, 42h, 24h, 18h, 08h, 04h, 02h, 01h
        rows    0E1h, 0C3h, 87h, 0Fh, 1Eh, 3Ch, 78h, 0F0h
        rows    0FFh, 01h, 7Dh, 45h, 5Dh, 41h, 7Fh, 00h
        rows    82h, 44h, 28h, 10h, 82h, 44h, 28h, 10h
        rows    00h, 3Ch, 42h, 42h, 42h, 42h, 3Ch, 00h
        rows    0F0h, 0F0h, 0F0h, 0F0h, 0Fh, 0Fh, 0Fh, 0Fh ; 15: checks
        rows    00h, 00h, 18h, 3Ch, 3Ch, 18h, 00h, 00h
        rows    00h, 08h, 08h, 3Eh, 08h, 08h, 00h, 00h
        rows    10h, 08h, 04h, 08h, 10h, 20h, 40h, 20h
        rows    88h, 14h, 22h, 41h, 88h, 00h, 0AAh, 00h
        rows    0C3h, 81h, 00h, 18h, 18h, 00h, 81h, 0C3h
        rows    10h, 28h, 44h, 82h, 44h, 28h, 10h, 00h
        rows    0FFh, 88h, 88h, 88h, 0FFh, 88h, 88h, 88h
        rows    81h, 42h, 24h, 18h, 18h, 24h, 42h, 81h
        rows    0AAh, 00h, 80h, 00h, 88h, 00h, 80h, 00h
hatches:
        rows    11h, 22h, 44h, 88h, 11h, 22h, 44h, 88h
        rows    03h, 06h, 0Ch, 18h, 30h, 60h, 0C0h, 81h
        rows    01h, 02h, 04h, 08h, 10h, 20h, 40h, 80h
        rows    88h, 88h, 88h, 88h, 88h, 88h, 88h, 88h
        rows    0FFh, 00h, 00h, 00h, 0FFh, 00h, 00h, 00h
        rows    0FFh, 88h, 88h, 88h, 0FFh, 88h, 88h, 88h
        rows    88h, 44h, 22h, 11h, 88h, 44h, 22h, 11h
        rows    0C0h, 60h, 30h, 18h, 0Ch, 06h, 03h, 81h
        rows    80h, 40h, 20h, 10h, 08h, 04h, 02h, 01h
        rows    80h, 80h, 80h, 80h, 80h, 80h, 80h, 80h
        rows    0FFh, 00h, 00h, 00h, 00h, 00h, 00h, 00h
        rows    0FFh, 80h, 80h, 80h, 80h, 80h, 80h, 80h

; 32767 * the sine of 0 to 91 degrees
sines:  dw      0, 572, 1144, 1715, 2286, 2856, 3425, 3993, 4560, 5126, 5690, 6252
        dw      6813, 7371, 7927, 8481, 9032, 9580, 10126, 10668, 11207, 11743, 12275, 12803
        dw      13328, 13848, 14364, 14876, 15383, 15886, 16383, 16876, 17364, 17846, 18323, 18794
        dw      19260, 19720, 20173, 20621, 21062, 21497, 21925, 22347, 22762, 23170, 23571, 23964
        dw      24351, 24730, 25101, 25465, 25821, 26169, 26509, 26841, 27165, 27481, 27788, 28087
        dw      28377, 28659, 28932, 29196, 29451, 29697, 29934, 30162, 30381, 30591, 30791, 30982
        dw      31163, 31335, 31498, 31650, 31794, 31927, 32051, 32165, 32269, 32364, 32448, 32523
        dw      32587, 32642, 32687, 32722, 32747, 32762, 32767, 32762

; Answers of functions 1, 100 and 102: 45 numbers and 6 points
work_out:
        dw      WIDTH-1, LINES-1, 0, PIXEL_W, PIXEL_H, 0, 7, 20, 6, 8, 1, 24, 12, COLORS, 10
        dw      1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 3, 0, 3, 3, 3, 0, 3, 0, 3, 2
%if DEEP == 4
        dw      1, 1, 1, 0, 512, 2, 1, 1, 1, 2
        dw      6, 5, 8, 7, 1, 0, 39, 0, 7, MARKER_H, 56, MARKER_H*8
%elif DEEP == 2
        dw      1, 1, 1, 0, 512, 2, 1, 1, 1, 2
%if LINES == 200
        dw      6, 5, 8, 7, 1, 0, 39, 0, 15, MARKER_H, 120, MARKER_H*8
%else
        dw      6, 10, 8, 14, 1, 0, 39, 0, 15, MARKER_H, 120, MARKER_H*8
%endif
%else
        dw      0, 1, 1, 0, 2, 2, 1, 1, 1, 2
        dw      6, 10, 8, 14, 1, 0, 39, 0, 15, MARKER_H, 120, MARKER_H*8
%endif
extended_out:
        dw      4, 1, 1Fh, 1, DEPTH, DEPTH/2-DEPTH/4, 50, 0, 1, 4, 2, 1, 0, 0, MAX_PTS, MAX_INTIN, 2, 1, 1
        times 57-19 dw 0

%if DEEP == 4
palette:                                ; by pixel, IRGB, then the TV's colors
        dw      0F1FFh, 0C007h, 0A038h, 0E03Fh, 91C0h, 0D1C7h, 0B1F8h, 716Dh
        dw      8092h, 4004h, 2020h, 6024h, 1100h, 5104h, 3120h, 0000h
rgb:                                    ; by GEM's color
        dw      1000, 1000, 1000, 0,  0, 0, 0, 0,        1000, 0, 0, 0,     0, 1000, 0, 0
        dw      0, 0, 1000, 0,        0, 1000, 1000, 0,  1000, 1000, 0, 0,  1000, 0, 1000, 0
        dw      714, 714, 714, 0,     286, 286, 286, 0,  571, 0, 0, 0,      0, 571, 0, 0
        dw      0, 0, 571, 0,         0, 571, 571, 0,    571, 571, 0, 0,    571, 0, 571, 0
%elif DEEP == 2
palette:                                ; by pixel: white, red, green, black. IRGB, then the TV's colors
        dw      0F1FFh, 0C007h, 0A038h, 0000h
rgb:    dw      1000, 1000, 1000, 0,  0, 0, 0, 0,  1000, 0, 0, 0,  0, 1000, 0, 0
%else
palette:
        dw      0F1FFh, 0000h
rgb:    dw      1000, 1000, 1000, 0,  0, 0, 0, 0
%endif

hot_x:      dw 0                        ; the pointer until GEM sets its own
hot_y:      dw 0
mask_color: dw 0
data_color: dw 0FFFFh
mask:       dw 0C000h, 0E000h, 0F000h, 0F800h, 0FC00h, 0FE00h, 0FF00h, 0FF80h
            dw 0FFC0h, 0FE00h, 0FF00h, 0EF00h, 0CF80h, 0780h, 0780h, 0000h
            dw 0000h, 4000h, 6000h, 7000h, 7800h, 7C00h, 7E00h, 7F00h
            dw 7C00h, 6C00h, 4600h, 0600h, 0300h, 0300h, 0000h, 0000h

; ---------------------------------------------------------------- variables

cur_ws:     dw 0
hidden:     dw 1                        ; the pointer shows at 0
font_count: dw 0                        ; changes whenever fonts are loaded or thrown away

%macro words 1-*
%rep %0
%1:     dw 0
%rotate 1
%endrep
%endmacro
%macro bytes 1-*
%rep %0
%1:     db 0
%rotate 1
%endrep
%endmacro

        times (32 - ($-entry) % 32) % 32 db 0
row_fk:     dw 0, 0, 0, 0               ; flip and keep for even words, then odd words
%if DEEP == 4
            dw 0, 0, 0, 0               ; and for the third and fourth word
%endif
        words   b_sx, b_sy, b_dx, b_dy, b_w, b_h
        times -((b_sx-entry) & 3) db 0  ; an error here: clip_copy needs b_sx at a multiple of 4
%if DEEP == 4
        words   group, four, wide
wide_bits:  times 512 dw 0
bits_of:    dw 0, 0, 0, 0
wide_buf:   times LINE_BUF dw 0
%endif
source:     times 5 dw 0
target:     times 5 dw 0
pblock:     times 10 dw 0
bios_ef:    dw 0, 0
; For BLT COPY: address, segment, bytes in a line, from x, y, to x, y, width, height, mask
blt:        dw 0, 0, ROW, 0, 0, 0, 0, 0, 0, 0FFFFh
move_to:    dw 0, 0
button_to:  dw 0, 0
draw_to:    dw 0, 0
tick_to:    dw 0, 0
old_tick:   dw 0, 0
more_fonts: dw 0, 0
waiting:    dw 0, 0, 0, 0
screen:     dw 0                        ; its segment
%ifdef LACED
            dw 0                        ; and that of the odd lines
%endif
        words   old_ss, old_sp, back, own_cs, frame_ss, frame_sp
        words   a1, c1, a2, c2, pat, pat_mask, one_row, style
        words   r_lines, r_y, r_words, r_start, r_skip, r_first, r_last, r_phase, r_end, r_differ
        words   ln_x, ln_y, ln_sy, ln_less, ln_more, dot_on, dot_off
%ifdef LACED
        words   ln_half, ln_even, ln_odd
%else
        words   ln_row
%endif
        words   th_left, th_at, th_dx, th_dy, th_x, th_y
        words   shape_n, sh_y, sh_end, sh_count, sh_next, sh_edges, sh_active, sh_first, g_x, g_y, g_rx, g_ry, arc_from, arc_span, arc_n, arc_i
        words   m_first, m_last, rule_at, n_words, t_words, t_word, s_word, s_at, t_at, s_step, t_step, s_seg, t_seg
        words   from_buf, how, plane, planes, plane_seg, best, least
%if DEPTH > 1
        words   big_base, big_groups, big_all, big_first, big_plane, big_seg, big_place, big_change
big_rows:   times DEPTH dw 0
%endif
        words   gap, gap_rest, gap_char, tx_count, tx_at, tx_back, tx_up, tx_phase, tx_x, tx_w, tx_h
        words   now_buf, other_buf, buf_row, glyph_h, first_row, pen, turn_w, turn_h, turn_row
        words   mouse_x, mouse_y, point_x, point_y, drawn_x, drawn_y, pt_word, pt_di, pt_y
pt_mask:    times P_WORDS+1 dw 0
pt_data:    times P_WORDS+1 dw 0
under:      times 16*P_WORDS dw 0
        bytes   text_mode, graphics, timer_on, ln_clip, rule, direct, shift, preload
        bytes   buttons, known, socket, resident, in_frame, drawing, drawn, pt_shift, fonts_made, quick

; Settings of the workstation in use
        align   2
ws:
        words   w_mode, clip_x1, clip_y1, clip_x2, clip_y2
        words   l_type, l_color, l_width, l_begin, l_end, l_user, m_type, m_color, m_height
        words   f_int, f_style, f_color, f_border
f_pattern:  times 16*DEPTH dw 0
%if DEPTH > 1
        words   f_planes                ; not 0: the pattern has its own colors
%endif
        words   t_id, t_color, t_effects, t_angle, t_angle10, t_halign, t_valign, t_kind, t_want
t_font:     dw 0, 0
        words   t_double, t_count
in_modes:   db 0, 0, 0, 0
ws_end:
        align   16
ws0:        times ws_end-ws db 0        ; and where those of the first one are kept

        align   16
fh:         times F_SIZE db 0
contrl:     times 12 dw 0
intin:      times MAX_INTIN dw 0
ptsin:      times MAX_PTS*2 dw 0
intout:     times 128 dw 0
ptsout:     times 16 dw 0
shape:      times (MAX_PTS+4)*2 dw 0
crossings:  times MAX_PTS+4 dw 0
line_buf:   times LINE_BUF dw 0
expand:     times 256 dw 0
offsets_8:  times 257 dw 0
%if LINES == 200
bits_8:     times 2048 db 0
bits_6:     times 72*6+2 db 0
%endif
offsets_6:  times 97 dw 0
%if LINES == 400
bits_16:    times 4096 db 0
bits_12:    times 72*12+2 db 0
%endif
        times (32 - ($-entry) % 32) % 32 db 0   ; the second one is also the table of rectangle
; Two buffers for text. Until the first use they hold what the fonts are made from.
buf_1:
%if LINES == 400
bits_8:     times 2048 db 0             ; the fonts before they are made twice as high
bits_6:     times 72*6+2 db 0
%endif
; GEM's symbols, characters 0 to 10: arrows up, down, right, left, close, size, full, check mark,
; clock, bell
symbols:
        db      0, 0, 0, 0, 0, 0, 0, 0
        db      18h, 3Ch, 7Eh, 0FFh, 3Ch, 3Ch, 3Ch, 00h
        db      3Ch, 3Ch, 3Ch, 0FFh, 7Eh, 3Ch, 18h, 00h
        db      08h, 0Ch, 0FEh, 0FFh, 0FEh, 0Ch, 08h, 00h
        db      10h, 30h, 7Fh, 0FFh, 7Fh, 30h, 10h, 00h
        db      0FFh, 0FFh, 0FFh, 0FFh, 0FFh, 0FFh, 0FFh, 0FFh
        db      0F8h, 0F8h, 0F8h, 0F9h, 05h, 03h, 0Fh, 00h
        db      10h, 38h, 7Ch, 0FEh, 7Ch, 38h, 10h, 00h
        db      01h, 03h, 06h, 0CCh, 0D8h, 70h, 20h, 00h
        db      3Ch, 42h, 91h, 91h, 9Dh, 42h, 3Ch, 00h
        db      18h, 3Ch, 3Ch, 3Ch, 7Eh, 0FFh, 18h, 00h

; The small font: 5 dots across, 6 lines, characters 32 to 127
font_6:
        db      000h, 000h, 000h, 000h, 000h, 000h,  004h, 004h, 004h, 000h, 004h, 000h     ;   !
        db      00Ah, 00Ah, 000h, 000h, 000h, 000h,  00Ah, 01Fh, 00Ah, 01Fh, 00Ah, 000h     ; " #
        db      00Fh, 014h, 00Eh, 005h, 01Eh, 000h,  019h, 002h, 004h, 008h, 013h, 000h     ; $ %
        db      00Ch, 012h, 00Dh, 012h, 00Dh, 000h,  004h, 004h, 000h, 000h, 000h, 000h     ; & '
        db      002h, 004h, 004h, 004h, 002h, 000h,  008h, 004h, 004h, 004h, 008h, 000h     ; ( )
        db      000h, 00Ah, 004h, 00Ah, 000h, 000h,  000h, 004h, 00Eh, 004h, 000h, 000h     ; * +
        db      000h, 000h, 000h, 000h, 004h, 008h,  000h, 000h, 00Eh, 000h, 000h, 000h     ; , -
        db      000h, 000h, 000h, 000h, 004h, 000h,  001h, 002h, 004h, 008h, 010h, 000h     ; . /
        db      00Eh, 013h, 015h, 019h, 00Eh, 000h,  004h, 00Ch, 004h, 004h, 00Eh, 000h     ; 0 1
        db      01Eh, 001h, 00Eh, 010h, 01Fh, 000h,  01Eh, 001h, 006h, 001h, 01Eh, 000h     ; 2 3
        db      012h, 012h, 01Fh, 002h, 002h, 000h,  01Fh, 010h, 01Eh, 001h, 01Eh, 000h     ; 4 5
        db      00Eh, 010h, 01Eh, 011h, 00Eh, 000h,  01Fh, 001h, 002h, 004h, 004h, 000h     ; 6 7
        db      00Eh, 011h, 00Eh, 011h, 00Eh, 000h,  00Eh, 011h, 00Fh, 001h, 00Eh, 000h     ; 8 9
        db      000h, 004h, 000h, 004h, 000h, 000h,  000h, 004h, 000h, 004h, 008h, 000h     ; : ;
        db      002h, 004h, 008h, 004h, 002h, 000h,  000h, 00Eh, 000h, 00Eh, 000h, 000h     ; < =
        db      008h, 004h, 002h, 004h, 008h, 000h,  00Eh, 001h, 006h, 000h, 004h, 000h     ; > ?
        db      00Eh, 011h, 017h, 010h, 00Eh, 000h,  00Eh, 011h, 01Fh, 011h, 011h, 000h     ; @ A
        db      01Eh, 011h, 01Eh, 011h, 01Eh, 000h,  00Fh, 010h, 010h, 010h, 00Fh, 000h     ; B C
        db      01Eh, 011h, 011h, 011h, 01Eh, 000h,  01Fh, 010h, 01Eh, 010h, 01Fh, 000h     ; D E
        db      01Fh, 010h, 01Eh, 010h, 010h, 000h,  00Fh, 010h, 013h, 011h, 00Fh, 000h     ; F G
        db      011h, 011h, 01Fh, 011h, 011h, 000h,  00Eh, 004h, 004h, 004h, 00Eh, 000h     ; H I
        db      001h, 001h, 001h, 011h, 00Eh, 000h,  012h, 014h, 018h, 014h, 012h, 000h     ; J K
        db      010h, 010h, 010h, 010h, 01Fh, 000h,  011h, 01Bh, 015h, 011h, 011h, 000h     ; L M
        db      011h, 019h, 015h, 013h, 011h, 000h,  00Eh, 011h, 011h, 011h, 00Eh, 000h     ; N O
        db      01Eh, 011h, 01Eh, 010h, 010h, 000h,  00Eh, 011h, 015h, 012h, 00Dh, 000h     ; P Q
        db      01Eh, 011h, 01Eh, 012h, 011h, 000h,  00Fh, 010h, 00Eh, 001h, 01Eh, 000h     ; R S
        db      01Fh, 004h, 004h, 004h, 004h, 000h,  011h, 011h, 011h, 011h, 00Eh, 000h     ; T U
        db      011h, 011h, 011h, 00Ah, 004h, 000h,  011h, 011h, 015h, 01Bh, 011h, 000h     ; V W
        db      011h, 00Ah, 004h, 00Ah, 011h, 000h,  011h, 00Ah, 004h, 004h, 004h, 000h     ; X Y
        db      01Fh, 002h, 004h, 008h, 01Fh, 000h,  00Eh, 008h, 008h, 008h, 00Eh, 000h     ; Z [
        db      010h, 008h, 004h, 002h, 001h, 000h,  00Eh, 002h, 002h, 002h, 00Eh, 000h     ; \ ]
        db      004h, 00Ah, 000h, 000h, 000h, 000h,  000h, 000h, 000h, 000h, 000h, 01Fh     ; ^ _
        db      008h, 004h, 000h, 000h, 000h, 000h,  000h, 00Fh, 011h, 013h, 00Dh, 000h     ; ` a
        db      010h, 01Eh, 011h, 011h, 01Eh, 000h,  000h, 00Fh, 010h, 010h, 00Fh, 000h     ; b c
        db      001h, 00Fh, 011h, 011h, 00Fh, 000h,  000h, 00Eh, 01Fh, 010h, 00Eh, 000h     ; d e
        db      006h, 008h, 01Ch, 008h, 008h, 000h,  000h, 00Fh, 011h, 00Fh, 001h, 00Eh     ; f g
        db      010h, 01Eh, 011h, 011h, 011h, 000h,  004h, 000h, 004h, 004h, 004h, 000h     ; h i
        db      002h, 000h, 002h, 002h, 002h, 00Ch,  010h, 012h, 014h, 01Ch, 012h, 000h     ; j k
        db      00Ch, 004h, 004h, 004h, 006h, 000h,  000h, 01Eh, 015h, 015h, 015h, 000h     ; l m
        db      000h, 01Eh, 011h, 011h, 011h, 000h,  000h, 00Eh, 011h, 011h, 00Eh, 000h     ; n o
        db      000h, 01Eh, 011h, 01Eh, 010h, 010h,  000h, 00Fh, 011h, 00Fh, 001h, 001h     ; p q
        db      000h, 016h, 018h, 010h, 010h, 000h,  000h, 00Eh, 018h, 006h, 01Ch, 000h     ; r s
        db      008h, 01Ch, 008h, 008h, 006h, 000h,  000h, 011h, 011h, 011h, 00Fh, 000h     ; t u
        db      000h, 011h, 011h, 00Ah, 004h, 000h,  000h, 015h, 015h, 015h, 00Ah, 000h     ; v w
        db      000h, 012h, 00Ch, 00Ch, 012h, 000h,  000h, 011h, 011h, 00Fh, 001h, 00Eh     ; x y
        db      000h, 01Eh, 004h, 008h, 01Eh, 000h,  006h, 004h, 008h, 004h, 006h, 000h     ; z {
        db      004h, 004h, 004h, 004h, 004h, 000h,  00Ch, 004h, 002h, 004h, 00Ch, 000h     ; | }
        db      000h, 00Dh, 016h, 000h, 000h, 000h,  004h, 00Ah, 011h, 01Fh, 000h, 000h     ; ~
            times TEXT_BUF-($-buf_1) db 0
buf_2:      times TEXT_BUF db 0
            times STACK_SIZE db 0
stack_top:
            times FRAME_STACK db 0
frame_top:
file_end:
