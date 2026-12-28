; BOXES.APP, a small program for GEM: a menu, a window, and a box wherever you click.
; Build:  yasm -f bin boxes.asm -o BOXES.APP      (nasm works too)
; docs/gem-programming.md explains it.

        cpu     186

MOST    equ     40                      ; boxes
KIND    equ     2Fh                     ; window with name, close box, full box, mover and sizer

; ---------------------------------------------------------------- the header of an .EXE file

        section .header start=0
        dw      'MZ'
        dw      (file_end-start+32) % 512, (file_end-start+32+511)/512
        dw      0                       ; nothing to relocate
        dw      2                       ; paragraphs of header
        dw      MORE, MORE              ; paragraphs of memory after the program, and no more than that
        dw      0, STACK_END            ; ss:sp
        dw      0
        dw      0, 0                    ; cs:ip
        dw      20h, 0, 0, 0

; Call the AES, the part of GEM with menus and windows: function, words in, words out, addresses in.
%macro  aes 4
        mov     ax,%1
        mov     cx,%2+(%3)*256
        mov     dl,%4
        call    call_aes
%endmacro
; Call the VDI, the part that draws: function, points in, words in, sub-function.
%macro  vdi 4
        mov     ax,%1
        mov     cx,%2+(%3)*256
        mov     dl,%4
        call    call_vdi
%endmacro

; ---------------------------------------------------------------- start and end

        section .text follows=.header align=1 vstart=0
start:  mov     ax,cs
        mov     ds,ax
        mov     es,ax
        cld
        mov     di,VARS                 ; clear our variables
        mov     cx,(VARS_END-VARS)/2
        xor     ax,ax
        rep     stosw
        mov     si,aes_block            ; the addresses in the parameter blocks need our segment
        mov     cx,11
.segment:
        mov     [si+2],ds
        add     si,4
        loop    .segment

        aes     10,0,1,0                ; appl_init
        cmp     word [intout],-1
        jne     .there
        jmp     quit
.there:
        aes     77,0,5,0                ; graf_handle: the VDI handle of the screen
        mov     ax,[intout]
        mov     [screen],ax
        mov     dx,[intout+4]           ; and how high a letter is
        mov     [letter],dx
        mov     [contrl+12],ax
        mov     di,intin                ; v_opnvwk: our own drawing settings
        mov     cx,10
        mov     ax,1
        rep     stosw
        mov     word [di],2             ; coordinates in dots
        vdi     100,0,11,0
        mov     ax,[contrl+12]
        mov     [workstation],ax
        call    arrow

        mov     si,menu                 ; menu_bar
        mov     cx,MENU_SIZE
        xor     bx,bx
.object:
        cmp     word [si+6],28          ; texts need our segment, too
        jb      .no_text
        mov     [si+14],ds
.no_text:
        push    cx
        push    si
        push    bx
        mov     [intin],bx              ; rsrc_obfix: from characters to dots
        mov     word [addrin],menu
        mov     [addrin+2],ds
        aes     114,1,1,1
        pop     bx
        pop     si
        pop     cx
        inc     bx
        add     si,24
        loop    .object
        mov     word [intin],1
        aes     30,1,1,1

        call    open_window
        cmp     word [window],0
        jl      .no_window

.event: mov     di,intin                ; evnt_multi: wait for a message or a click
        mov     si,wait_for
        mov     cx,16
        rep     movsw
        mov     word [addrin],message
        mov     [addrin+2],ds
        aes     25,16,7,1
        mov     ax,[intout]
        push    ax
        test    al,2
        jz      .no_click
        call    clicked
        mov     word [intin],1          ; evnt_button: wait until the button is up again
        mov     word [intin+2],1
        mov     word [intin+4],0
        aes     21,3,5,0
.no_click:
        pop     ax
        test    al,10h
        jz      .event
        call    got_message
        jnc     .event                  ; carry = the end

        mov     ax,[window]
        mov     [intin],ax
        aes     102,1,1,0               ; wind_close
        mov     ax,[window]
        mov     [intin],ax
        aes     103,1,1,0               ; wind_delete
.no_window:
        mov     word [intin],0          ; take the menu away
        mov     word [addrin],menu
        mov     [addrin+2],ds
        aes     30,1,1,1
        vdi     101,0,0,0               ; v_clsvwk
        aes     19,0,1,0                ; appl_exit
quit:   mov     ax,4C00h
        int     21h

; ---------------------------------------------------------------- calls to GEM

call_aes:
        mov     [control],ax
        mov     al,cl
        cbw
        mov     [control+2],ax
        mov     al,ch
        mov     [control+4],ax
        mov     al,dl
        mov     [control+6],ax
        mov     word [control+8],0
        push    ds
        pop     es
        mov     bx,aes_block
        mov     cx,0C8h
        xor     dx,dx
        jmp     short gem
call_vdi:
        mov     [contrl],ax
        mov     al,cl
        cbw
        mov     [contrl+2],ax
        mov     al,ch
        mov     [contrl+6],ax
        mov     al,dl
        mov     [contrl+10],ax
        mov     dx,vdi_block
        mov     cx,473h
gem:    push    ds
        push    bp
        int     0EFh
        pop     bp
        pop     ds
        push    ds
        pop     es
        cld
        ret

arrow:  mov     word [intin],0          ; graf_mouse: the arrow instead of the bee
mouse:  mov     word [addrin],message   ; not used, but it must be a good address
        mov     [addrin+2],ds
        aes     78,1,1,1
        ret
hide:   mov     word [intin],256
        jmp     mouse
show:   mov     word [intin],257
        jmp     mouse

; ---------------------------------------------------------------- the window

open_window:
        mov     word [intin],0          ; wind_get: the desktop without the menu
        mov     word [intin+2],4
        aes     104,2,5,0
        mov     si,intout+2
        mov     di,desk
        mov     cx,4
        rep     movsw
        mov     word [intin],KIND       ; wind_create: the most it can ever cover
        mov     si,desk
        mov     di,intin+2
        mov     cx,4
        rep     movsw
        aes     100,5,1,0
        mov     ax,[intout]
        mov     [window],ax
        or      ax,ax
        jl      .end                    ; GEM has no more windows
        mov     [intin],ax              ; wind_set: its name
        mov     word [intin+2],2
        mov     word [intin+4],title
        mov     [intin+6],ds
        aes     105,6,1,0
        mov     ax,[window]             ; wind_open: in the middle, three quarters of the desktop
        mov     [intin],ax
        mov     ax,[desk+4]
        shr     ax,3
        add     ax,[desk]
        mov     [intin+2],ax
        mov     ax,[desk+6]
        shr     ax,3
        add     ax,[desk+2]
        mov     [intin+4],ax
        mov     ax,[desk+4]
        shr     ax,2
        neg     ax
        add     ax,[desk+4]
        mov     [intin+6],ax
        mov     ax,[desk+6]
        shr     ax,2
        neg     ax
        add     ax,[desk+6]
        mov     [intin+8],ax
        aes     101,5,1,0
.end:   ret

; Ask GEM for a rectangle of the window: ax = which one. It goes to intout+2.
get_rectangle:
        mov     [intin+2],ax
        mov     ax,[window]
        mov     [intin],ax
        aes     104,2,5,0
        ret

; Something happened to the window or the menu. Carry = the end.
got_message:
        mov     ax,[message]
        mov     si,message+8            ; most messages bring a rectangle
        cmp     al,10
        jne     .window
        jmp     .menu
.window:
        cmp     al,20
        je      .draw
        cmp     al,21
        je      .top
        cmp     al,22
        je      .stop
        cmp     al,23
        je      .full
        cmp     al,27
        je      .size
        cmp     al,28
        je      .size
.end:   clc
        ret
.stop:  stc
        ret
.draw:  call    redraw
        clc
        ret
.top:   mov     ax,10                   ; wind_set: bring it to the front
        jmp     short .set
.full:  mov     ax,7                    ; the biggest size. Are we there already?
        call    get_rectangle
        mov     si,intout+2
        mov     di,area
        mov     cx,4
        rep     movsw
        mov     ax,5
        call    get_rectangle
        mov     si,area
        mov     di,intout+2
        mov     cx,4
        repe    cmpsw
        mov     si,area
        jne     .size
        mov     ax,6                    ; then back to the size before
        call    get_rectangle
        mov     si,intout+2
.size:  mov     di,intin+4
        mov     cx,4
        rep     movsw
        cmp     word [intin+8],120      ; not too small
        jae     .wide
        mov     word [intin+8],120
.wide:  cmp     word [intin+10],50
        jae     .high
        mov     word [intin+10],50
.high:  mov     ax,5                    ; wind_set: position and size
.set:   mov     [intin+2],ax
        mov     ax,[window]
        mov     [intin],ax
        aes     105,6,1,0
        clc
        ret

.menu:  mov     ax,[message+8]
        push    word [message+6]
        cmp     ax,QUIT_ITEM
        je      .quit
        cmp     ax,CLEAR_ITEM
        je      .clear
        cmp     ax,ABOUT_ITEM
        jne     .done
        mov     word [intin],1          ; form_alert
        mov     word [addrin],about
        mov     [addrin+2],ds
        aes     52,1,1,1
        jmp     short .done
.clear: mov     word [boxes],0
        call    redraw_all
.done:  pop     word [intin]            ; menu_tnormal: the title in the menu is black again
        mov     word [intin+2],1
        mov     word [addrin],menu
        mov     [addrin+2],ds
        aes     33,2,1,1
        clc
        ret
.quit:  pop     ax
        stc
        ret

; ---------------------------------------------------------------- a click

clicked:
        mov     ax,[intout+2]
        mov     bx,[intout+4]
        push    ax
        push    bx
        mov     [intin],ax              ; wind_find: whose window is there?
        mov     [intin+2],bx
        aes     106,2,1,0
        mov     ax,4
        push    word [intout]
        call    get_rectangle
        pop     cx
        pop     bx
        pop     ax
        cmp     cx,[window]
        jne     .end
        sub     ax,[intout+2]           ; keep places from the corner of the window
        jl      .end
        cmp     ax,[intout+6]
        jge     .end
        sub     bx,[intout+4]
        jl      .end
        cmp     bx,[intout+8]
        jge     .end
        mov     di,[boxes]
        cmp     di,MOST
        jae     .end
        shl     di,2
        mov     [places+di],ax
        mov     [places+di+2],bx
        inc     word [boxes]
        jmp     short redraw_all
.end:   ret

; ---------------------------------------------------------------- drawing

redraw_all:
        mov     ax,4                    ; all that we can see of the window
        call    get_rectangle
        mov     si,intout+2
; Draw the part at si (x, y, width, height) again. Other windows may lie on top: GEM keeps a list of
; rectangles that are free, and we draw everything once for each, cut to it.
redraw: mov     di,part
        mov     cx,4
        rep     movsw
        mov     word [intin],1          ; wind_update: nobody else draws now
        aes     107,1,1,0
        call    hide
        mov     ax,4
        call    get_rectangle
        mov     si,intout+2
        mov     di,area
        mov     cx,4
        rep     movsw
        mov     ax,11                   ; the first rectangle
.next:  call    get_rectangle
        cmp     word [intout+6],0
        jne     .some
        cmp     word [intout+8],0
        je      .end
.some:  mov     bx,0                    ; what it has in common with the part: for x, then for y
        call    overlap
        jle     .hidden
        mov     bx,2
        call    overlap
        jle     .hidden
        mov     word [intin],1          ; vs_clip
        vdi     129,2,1,0
        call    draw
.hidden:
        mov     ax,12                   ; the next one
        jmp     .next
.end:   mov     word [intin],0
        vdi     129,0,1,0
        call    show
        mov     word [intin],0
        aes     107,1,1,0
        ret

overlap:
        mov     ax,[intout+2+bx]
        mov     cx,ax
        add     cx,[intout+6+bx]
        cmp     ax,[part+bx]
        jge     .left
        mov     ax,[part+bx]
.left:  mov     dx,[part+bx]
        add     dx,[part+4+bx]
        cmp     cx,dx
        jle     .right
        mov     cx,dx
.right: mov     [ptsin+bx],ax
        dec     cx                      ; the VDI wants the last dot
        mov     [ptsin+4+bx],cx
        inc     cx
        cmp     cx,ax                   ; flags: is anything left?
        ret

draw:   mov     word [intin],1          ; white paper: vsf_interior solid, vsf_color 0
        vdi     23,0,1,0
        mov     word [intin],0
        vdi     25,0,1,0
        mov     ax,[area]
        mov     bx,[area+2]
        mov     cx,[area+4]
        mov     dx,[area+6]
        call    bar
        mov     word [intin],1
        vdi     32,0,1,0                ; vswr_mode: replace
        mov     word [intin],1
        vdi     22,0,1,0                ; vst_color: black
        mov     si,hello                ; v_gtext: one word for each character
        mov     di,intin
        xor     cx,cx
.char:  lodsb
        or      al,al
        jz      .text
        xor     ah,ah
        stosw
        inc     cx
        jmp     .char
.text:  mov     ax,[area]
        add     ax,8
        mov     [ptsin],ax
        mov     ax,[area+2]
        add     ax,[letter]
        add     ax,2
        mov     [ptsin+2],ax
        mov     ch,cl
        mov     cl,1
        mov     ax,8
        mov     dl,0
        call    call_vdi

        xor     si,si                   ; the boxes, each in the next color and pattern
.box:   cmp     si,[boxes]
        jae     .end
        push    si
        mov     word [intin],2          ; vsf_interior: patterns
        vdi     23,0,1,0
        mov     ax,si
        and     ax,7
        inc     ax
        mov     [intin],ax
        vdi     24,0,1,0                ; vsf_style
        mov     ax,si
        and     ax,3
        jnz     .color
        inc     ax
.color: mov     [intin],ax
        vdi     25,0,1,0
        shl     si,2
        mov     ax,[places+si]
        add     ax,[area]
        mov     bx,[places+si+2]
        add     bx,[area+2]
        mov     cx,48
        mov     dx,20
        call    bar
        pop     si
        inc     si
        jmp     .box
.end:   ret

; v_bar at ax, bx, cx wide and dx high
bar:    mov     [ptsin],ax
        mov     [ptsin+2],bx
        add     ax,cx
        dec     ax
        mov     [ptsin+4],ax
        add     bx,dx
        dec     bx
        mov     [ptsin+6],bx
        vdi     11,2,0,1
        ret

; ---------------------------------------------------------------- data

title   db      ' Boxes ',0
hello   db      'Click in here',0
about   db      '[1][BOXES|An example for GEM on the Mindset][ OK ]',0

; evnt_multi: messages and clicks; one click of the left button, which is then down
wait_for dw     12h, 1,1,1, 0,0,0,0,0, 0,0,0,0,0, 0,0

; An object: next, first child, last child, type, flags, state, text or colors, x, y, width, height.
; Places are in characters. The high byte adds dots.
BOX     equ     20
IBOX    equ     25                      ; only the frame, here without one
STRING  equ     28
TITLE   equ     32
%macro  item 8                          ; next, type, flags, text, x, y, width, height
        dw      %1,-1,-1,%2,%3,0,%4,0,%5,%6,%7,%8
%endmacro
%macro  group 10                        ; next, first, last, type, colors (2), x, y, width, height
        dw      %1,%2,%3,%4,0,0,%5,%6,%7,%8,%9,%10
%endmacro
menu:   group   -1,1,5, IBOX,0,0, 0,0,80,25             ; 0  everything
        group   5,2,2, BOX,1100h,0, 0,0,80,0201h        ; 1  the white bar
        group   1,3,4, IBOX,0,0, 2,0,12,0301h           ; 2  the titles
        item    4,TITLE,0,desk_title, 0,0,6,0301h       ; 3
        item    2,TITLE,0,file_title, 6,0,6,0301h       ; 4
        group   0,6,15, IBOX,0,0, 0,0301h,80,19         ; 5  the menus below
        group   15,7,14, BOX,1100h,0FFh, 2,0,20,8       ; 6  Desk
        item    8,STRING,0,about_text, 0,0,20,1         ; 7
        item    9,STRING,0,line_text, 0,1,20,1          ; 8
        item    10,STRING,0,acc_text, 0,2,20,1          ; 9  six places for desk accessories
        item    11,STRING,0,acc_text, 0,3,20,1
        item    12,STRING,0,acc_text, 0,4,20,1
        item    13,STRING,0,acc_text, 0,5,20,1
        item    14,STRING,0,acc_text, 0,6,20,1
        item    6,STRING,0,acc_text, 0,7,20,1           ; 14
        group   5,16,17, BOX,1100h,0FFh, 8,0,12,2       ; 15 File
        item    17,STRING,0,clear_text, 0,0,12,1        ; 16
        item    15,STRING,20h,quit_text, 0,1,12,1       ; 17 20h = the last object
MENU_SIZE equ   18
ABOUT_ITEM equ  7
CLEAR_ITEM equ  16
QUIT_ITEM equ   17
desk_title db   ' Desk ',0
file_title db   ' File ',0
about_text db   '  About Boxes...',0
line_text db    '--------------------',0
acc_text times 21 db 0
clear_text db   '  Clear',0
quit_text db    '  Quit',0

        align   2,db 0
aes_block dw    control,0, globals,0, intin,0, intout,0, addrin,0, addrout,0
vdi_block dw    contrl,0, intin,0, ptsin,0, intout,0, ptsout,0
        times   VARS-($-$$) db 0
file_end:

; ---------------------------------------------------------------- memory after the program

VARS    equ     2560                    ; an error in the "times" line: make this bigger
control equ     VARS                    ; for the AES
globals equ     control+10
addrin  equ     globals+30
addrout equ     addrin+8
contrl  equ     addrout+8               ; for the VDI
ptsin   equ     contrl+24
ptsout  equ     ptsin+32
intin   equ     ptsout+256              ; for both
intout  equ     intin+128
message equ     intout+256
screen  equ     message+16
letter  equ     screen+2
workstation equ letter+2
window  equ     workstation+2
desk    equ     window+2                ; x, y, width, height
area    equ     desk+8                  ; the inside of the window
part    equ     area+8                  ; what has to be drawn
boxes   equ     part+8
places  equ     boxes+2
VARS_END equ    places+MOST*4
STACK_END equ   VARS_END+2048
MORE    equ     (STACK_END-VARS+31)/16
