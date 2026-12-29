; Fast sprites for the Mindset's BASIC. See docs/basic-guide.md, "Many Sprites at Once"
; Build:  yasm -f bin basicsprite.asm -o basicsprite.bin      (nasm works too)
;
; The sprite editor puts this in front of the pictures (Save .SPR). BASIC loads both into an array and calls it:
;
;   DEF SEG:BLOAD "FISH.SPR",VARPTR(S(0))
;   S=VARPTR(S(0)):CALL S(T(0,1))
;
; T(0,n) is the picture of sprite n (0 = none), T(1,n) and T(2,n) are its place, T(3,n) and T(4,n) how far it
; goes with each call. T(5,n) comes back with the number of another sprite whose box touches it, or 0.
; One call moves all sprites and draws them, right after a picture has gone to the screen.
;
; Against flicker it draws from the top down, ahead of the lines that go to the screen. Before that it adds up how
; long it takes. Sprites that the lines would catch halfway are put together in memory, with their background,
; before the picture ends. Then only the finished piece has to be copied. That takes longer in all, so the others
; are drawn on the screen itself. Sprites that overlap make a group and are drawn together.
; The processor copies the backgrounds and the graphics chip draws the sprites: that is the fastest way.
;
; BASIC can move its arrays at any time, so nothing here may depend on the address.

        cpu     186
        org     0

ROW     equ     12              ; bytes that T has for each sprite
BLOCK   equ     20              ; bytes in a parameter block of BLT Copy

; What we know about each sprite. All across is in words of the screen, all down in lines
OLDW    equ     0               ; where its background came from: width (0 = nothing kept), height, place
OLDH    equ     2
OLDTOP  equ     4
OLDLEFT equ     6
NEWW    equ     8               ; the same for its new place
NEWH    equ     10
NEWTOP  equ     12
NEWLEFT equ     14
KEPT    equ     16              ; where its background is kept
TOP     equ     18              ; the smallest box around both places
BOTTOM  equ     20
LEFT    equ     22
RIGHT   equ     24
GROUP   equ     26
FROMX   equ     28              ; first dot and line of the picture, if it is cut at the left or at the top
FROMY   equ     30
PLACEX  equ     32              ; in dots
DOTS    equ     34              ; how much of the width can be seen
TROW    equ     36              ; its six numbers in T
SLOT    equ     38

; What we know about each group
MEMBERS equ     0               ; 0 = the end of the list
MADE    equ     2               ; 1 = put together in memory
G_TOP   equ     4
G_BOT   equ     6
G_LEFT  equ     8
G_RIGHT equ     10
G_LINE  equ     12              ; its first line in the memory for pieces
FIRST   equ     14              ; its first entry in the list of sprites
GSIZE   equ     16

        jmp     start
        align   4
mode:   dw      2               ; the sprite editor fills these in
count:  dw      16              ; sprites
pics:   dw      1               ; pictures
wide:   dw      16
high:   dw      16
row:    dw      8               ; bytes in a line of a picture
size:   dw      128             ; bytes in a picture
limits: dw      320, 200        ; dots of the screen
shift:  dw      2               ; a word has 1 << shift dots
keep:   dw      160             ; bytes to keep the background of one sprite
slots:  dw      0               ; places from the start: count * SLOT bytes,
order:  dw      0               ;   2 * count words,
groups: dw      0               ;   (count + 1) * GSIZE bytes,
blocks: dw      0               ;   count * BLOCK bytes,
under:  dw      0               ;   count * keep bytes,
images: dw      0               ;   and the pictures. This must be even
moved:  dw      0               ; bytes in all pictures
number: dw      16              ; colors
colors: times 16 dw 0
piece:  dw      0               ; memory to put a group together, must be even with the pictures
room:   dw      0               ; its size

fresh:  db      1               ; the first call also sets the colors
odd:    db      0               ; 1 = the pictures are moved by one, because the array begins at an odd address
shown:  db      0               ; set after each picture
old:    dd      0               ; BASIC's own routine for that
table:  dw      0               ; T(0,1)
screen: dw      0, 0, 0, 0      ; where the screen is, bytes in a line, lines
state:  times 36 dw 0           ; what BASIC has set in the graphics chip

dest:   dw      0, 0            ; where sprites go now: the screen or the memory for pieces,
pitch:  dw      0               ;   bytes in a line,
left:   dw      0               ;   and the place of its first word on the screen
top:    dw      0
from:   dw      0, 0            ; the memory for pieces, and bytes in a line of it
tall:   dw      0               ; lines in the memory for pieces
seen:   dw      0               ; sprites to draw
merged: db      0               ; there are groups of more than one
again:  db      0               ; look for groups once more

start:  push    bp
        mov     bp,sp
        mov     si,[bp+6]       ; the address of T(0,1)
        push    si
        push    di
        push    ds
        push    es
        cld
        call    .here
.here:  pop     bp
        sub     bp,.here        ; bp = where we are. From here on, our own data is [ds:bp+...]
        push    cs
        pop     ds
        push    si
        mov     ah,01h          ; Get Screen Mode
        call    graphics
        xor     ah,ah
        cmp     ax,[ds:bp+mode]
        je      .right
        pop     si              ; another SCREEN: drawing would only make a mess
        jmp     .done

.right: call    align_pictures
        mov     ah,05h          ; Get Destination Buffer
        call    graphics
        mov     [ds:bp+screen],bx
        mov     [ds:bp+screen+2],es
        mov     [ds:bp+screen+4],cx
        mov     [ds:bp+screen+6],dx
        pop     si
        push    si
        mov     [ds:bp+table],si
        call    places
        call    sort
        call    make_groups
        call    choose

        mov     ah,18h          ; GCP Wait: BASIC's last drawing must be done
        call    graphics
        lea     bx,[bp+state]
        mov     ax,1C01h        ; Save GCP
        call    graphics_own
        mov     ax,2200h        ; Set Param Block Mode: one block after the other
        call    graphics
        mov     bx,0FFFFh
        mov     ah,06h          ; Set Write Mask: all bits
        call    graphics
        mov     bx,0100h
        mov     ah,02h          ; Set Transfer Mode: color 0 is see-through
        call    graphics
        call    make_pieces
        call    to_screen
        call    wait_picture
        call    draw_groups
        cmp     byte [ds:bp+fresh],0
        je      .colored
        mov     byte [ds:bp+fresh],0
        lea     bx,[bp+colors]
        mov     cx,[ds:bp+number]
        xor     dx,dx
        mov     ax,0A00h        ; Set Palette, border in color 0
        call    graphics_own
.colored:
        pop     si
        call    touching                ; the graphics chip still draws
        mov     ah,18h          ; GCP Wait
        call    graphics
        lea     bx,[bp+state]
        mov     ah,1Dh          ; Restore GCP
        call    graphics_own

.done:  pop     es
        pop     ds
        pop     di
        pop     si
        pop     bp
        retf    2

graphics_own:                   ; es:bx is in our memory
        push    ds
        pop     es
graphics:
        push    bp
        push    ds
        int     0EFh
        pop     ds
        pop     bp
        ret

; The graphics chip needs even addresses, but an array can begin at an odd one.
align_pictures:
        mov     ax,bp
        and     al,1
        cmp     al,[ds:bp+odd]
        je      .done
        mov     [ds:bp+odd],al
        mov     cx,[ds:bp+moved]
        mov     si,bp
        add     si,[ds:bp+images]
        mov     di,si
        push    ds
        pop     es
        cmp     al,0
        je      .down
        add     di,cx           ; up by one, from the end
        mov     si,di
        dec     si
        std
        rep     movsb
        cld
        ret
.down:  inc     si
        rep     movsb
.done:  ret

; ---------------------------------------------------------------- before the picture ends: plan everything

; Each sprite gets its new place. si = T(0,1)
places: mov     bx,bp
        add     bx,[ds:bp+slots]        ; bx = what we know about the sprite
        mov     ax,bp
        add     ax,[ds:bp+under]
        mov     cx,[ds:bp+count]
.next:  mov     [bx+KEPT],ax
        push    ax
        push    cx
        call    place
        pop     cx
        pop     ax
        add     ax,[ds:bp+keep]
        add     si,ROW
        add     bx,SLOT
        loop    .next
        ret

place:  mov     [bx+TROW],si
        xor     ax,ax
        mov     [bx+NEWW],ax            ; hidden
        mov     [bx+FROMX],ax
        mov     [bx+FROMY],ax
        mov     [si+10],ax              ; touches nothing
        cmp     [si],ax
        jge     .old
        mov     [bx+OLDW],ax            ; a picture below 0: forget the old background
.old:   mov     ax,[si]
        dec     ax
        cmp     ax,[ds:bp+pics]
        jae     .out                    ; also for 0 and below
        mov     ax,[si+8]               ; it moves
        add     [si+4],ax
        mov     ax,[si+6]
        add     [si+2],ax

        mov     ax,[si+4]
        mov     dx,[ds:bp+high]
        mov     cx,[ds:bp+limits+2]
        lea     di,[bx+FROMY]
        call    cut
        jle     .out
        mov     [bx+NEWTOP],ax
        mov     [bx+NEWH],dx
        mov     ax,[si+2]
        mov     dx,[ds:bp+wide]
        mov     cx,[ds:bp+limits]
        lea     di,[bx+FROMX]
        call    cut
        jle     .out
        mov     [bx+PLACEX],ax
        mov     [bx+DOTS],dx

        mov     cx,[ds:bp+shift]        ; the words that it covers in each line
        add     dx,ax
        dec     dx
        shr     dx,cl
        shr     ax,cl
        sub     dx,ax
        inc     dx
        mov     [bx+NEWW],dx
        mov     [bx+NEWLEFT],ax
.out:   ret

; ax = place, dx = size, cx = the screen's edge. Gives what can be seen of both, how much is missing at the
; beginning in [di], and flags for "jle: nothing".
cut:    or      ax,ax
        jns     .in
        neg     ax
        mov     [di],ax
        cmp     ax,dx
        jae     .none
        sub     dx,ax
        xor     ax,ax
.in:    sub     cx,ax                   ; room up to the edge
        jle     .none
        cmp     dx,cx
        jle     .fits
        mov     dx,cx
.fits:  or      dx,dx
        ret
.none:  xor     dx,dx
        ret

; Make a list of all sprites that have something to do, from the top of the screen down. dx = how many
sort:   push    ds
        pop     es
        xor     dx,dx
        mov     bx,bp
        add     bx,[ds:bp+slots]
        mov     cx,[ds:bp+count]
.next:  mov     ax,7FFFh                ; top and bottom of the old and the new place together
        xor     di,di
        cmp     word [bx+OLDW],0
        je      .new
        mov     ax,[bx+OLDTOP]
        mov     di,ax
        add     di,[bx+OLDH]
.new:   cmp     word [bx+NEWW],0
        je      .both
        mov     si,[bx+NEWTOP]
        cmp     si,ax
        jge     .low
        mov     ax,si
.low:   add     si,[bx+NEWH]
        cmp     si,di
        jle     .both
        mov     di,si
.both:  or      di,di
        jz      .skip
        mov     [bx+TOP],ax
        mov     [bx+BOTTOM],di
        push    ax
        mov     si,7FFFh                ; and the same across
        xor     di,di
        cmp     word [bx+OLDW],0
        je      .across
        mov     si,[bx+OLDLEFT]
        mov     di,si
        add     di,[bx+OLDW]
.across: cmp    word [bx+NEWW],0
        je      .box
        mov     ax,[bx+NEWLEFT]
        cmp     si,ax
        jle     .right
        mov     si,ax
.right: add     ax,[bx+NEWW]
        cmp     ax,di
        jle     .box
        mov     di,ax
.box:   mov     [bx+LEFT],si
        mov     [bx+RIGHT],di
        pop     ax
        mov     di,dx                   ; move those further down by one, and put it before them
        shl     di,1
        add     di,bp
        add     di,[ds:bp+order]
        push    dx
.look:  or      dx,dx
        jz      .put
        mov     si,[di-2]
        cmp     [si+TOP],ax
        jle     .put
        mov     [di],si
        dec     di
        dec     di
        dec     dx
        jmp     short .look
.put:   mov     [di],bx
        pop     dx
        inc     dx
.skip:  add     bx,SLOT
        dec     cx
        jz      .end
        jmp     .next
.end:   ret

; Sprites whose boxes overlap make a group, also those that only overlap with another one of it.
; Writes a second list with the sprites, group after group, and what we know about each group. dx = sprites
make_groups:
        mov     si,bp
        add     si,[ds:bp+order]
        push    si
        xor     ax,ax
        mov     cx,dx
        jcxz    .numbered
.number: mov    bx,[si]                 ; at first, each is a group with its place in the list as a name
        mov     [bx+GROUP],ax
        inc     ax
        inc     si
        inc     si
        loop    .number
.numbered:
        pop     si                      ; si = the list
        mov     cx,si
        add     cx,dx
        add     cx,dx                   ; cx = its end
        mov     byte [ds:bp+merged],0
        push    si
.pass:  mov     byte [ds:bp+again],0
.one:   cmp     si,cx
        jae     .passed
        mov     bx,[si]
        mov     di,si
.other: inc     di
        inc     di
        cmp     di,cx
        jae     .next
        push    si
        mov     si,[di]
        mov     ax,[si+TOP]
        cmp     ax,[bx+BOTTOM]
        jge     .below
        mov     ax,[si+GROUP]
        cmp     ax,[bx+GROUP]
        je      .apart
        mov     ax,[bx+TOP]
        cmp     ax,[si+BOTTOM]
        jge     .apart
        mov     ax,[si+LEFT]
        cmp     ax,[bx+RIGHT]
        jge     .apart
        mov     ax,[bx+LEFT]
        cmp     ax,[si+RIGHT]
        jge     .apart
        call    join
.apart: pop     si
        jmp     short .other
.below: pop     si                      ; and so are all that follow, as long as each has its own box
        cmp     byte [ds:bp+merged],0
        jne     .other
.next:  inc     si
        inc     si
        jmp     short .one
.passed:
        pop     si
        push    si
        cmp     byte [ds:bp+again],0    ; the boxes have grown: others may overlap now
        jne     .pass

        pop     si
        mov     di,bp
        add     di,[ds:bp+groups]
        mov     dx,[ds:bp+count]
        shl     dx,1
        add     dx,bp
        add     dx,[ds:bp+order]        ; dx = the second list
        xor     ax,ax                   ; ax = name of the group
.group: mov     word [di+MEMBERS],0
        cmp     si,cx
        jb      .first
        ret
.empty: inc     si
        inc     si
        inc     ax
        jmp     short .group
.first: mov     bx,[si]
        cmp     [bx+GROUP],ax
        jne     .empty
        mov     [di+FIRST],dx
        push    si
.member: mov    bx,[si]
        cmp     [bx+GROUP],ax
        jne     .no
        mov     [bx+GROUP],di
        inc     word [di+MEMBERS]
        xchg    dx,si
        mov     [si],bx
        inc     si
        inc     si
        xchg    dx,si
.no:    inc     si
        inc     si
        cmp     si,cx
        jb      .member
        mov     si,[di+FIRST]           ; all in a group have the same box
        mov     bx,[si]
        pop     si
        push    ax
        mov     ax,[bx+TOP]
        mov     [di+G_TOP],ax
        mov     ax,[bx+BOTTOM]
        mov     [di+G_BOT],ax
        mov     ax,[bx+LEFT]
        mov     [di+G_LEFT],ax
        mov     ax,[bx+RIGHT]
        mov     [di+G_RIGHT],ax
        pop     ax
        add     di,GSIZE
        jmp     .empty

; The groups of sprites bx and si become one, with the name of the one further up and a box around both
join:   pusha
        mov     byte [ds:bp+merged],1
        mov     byte [ds:bp+again],1
        mov     ax,[si+TOP]
        cmp     ax,[bx+TOP]
        jge     .top
        mov     [bx+TOP],ax
.top:   mov     ax,[si+LEFT]
        cmp     ax,[bx+LEFT]
        jge     .left
        mov     [bx+LEFT],ax
.left:  mov     ax,[si+BOTTOM]
        cmp     ax,[bx+BOTTOM]
        jle     .bottom
        mov     [bx+BOTTOM],ax
.bottom: mov    ax,[si+RIGHT]
        cmp     ax,[bx+RIGHT]
        jle     .right
        mov     [bx+RIGHT],ax
.right: mov     ax,[bx+GROUP]
        mov     dx,[si+GROUP]
        cmp     ax,dx
        jl      .names
        xchg    ax,dx
.names: mov     si,bp                   ; dx is the name that goes
        add     si,[ds:bp+order]
.all:   mov     di,[si]
        cmp     [di+GROUP],dx
        je      .mine
        cmp     [di+GROUP],ax
        jne     .not
.mine:  mov     [di+GROUP],ax
        push    ax
        mov     ax,[bx+TOP]
        mov     [di+TOP],ax
        mov     ax,[bx+LEFT]
        mov     [di+LEFT],ax
        mov     ax,[bx+BOTTOM]
        mov     [di+BOTTOM],ax
        mov     ax,[bx+RIGHT]
        mov     [di+RIGHT],ax
        pop     ax
.not:   inc     si
        inc     si
        cmp     si,cx
        jb      .all
        popa
        ret

; Which groups must be made in memory? Goes through them in the order in which they get to the screen, and adds up
; the time in lines of the monitor. Drawing 16x16 dots in 16 colors on the screen takes about 16 of them, and
; copying the finished piece 5. We count more than that: one that is late flickers.
BLANK   equ     55              ; lines between the end of a picture and the first line of the next
choose: mov     word [ds:bp+pitch],0
        mov     word [ds:bp+tall],0
        xor     cx,cx                   ; cx = the time
        mov     si,bp
        add     si,[ds:bp+groups]
.group: cmp     word [si+MEMBERS],0
        jne     .some
        ret
.some:  mov     word [si+MADE],0
        mov     bx,[si+FIRST]           ; time for all of its sprites
        push    si
        mov     di,[si+MEMBERS]
        push    cx
.sprite: mov    si,[bx]
        mov     ax,[si+NEWW]
        cmp     ax,[si+OLDW]
        jae     .wide
        mov     ax,[si+OLDW]
.wide:  mul     word [ds:bp+high]
        shr     ax,2
        add     ax,4
        add     cx,ax
        inc     bx
        inc     bx
        dec     di
        jnz     .sprite
        pop     di                      ; di = the time before it, cx = after it
        pop     si
        mov     ax,[si+G_TOP]
        cmp     word [ds:bp+limits+2],200
        jbe     .line
        shr     ax,1                    ; 400 lines: each picture has every second one
.line:  add     ax,BLANK
        cmp     cx,ax
        jbe     .direct
        mov     bx,[si+G_RIGHT]         ; is there room? The widest one decides how far the lines are apart
        sub     bx,[si+G_LEFT]
        shl     bx,1
        cmp     bx,[ds:bp+pitch]
        jae     .widest
        mov     bx,[ds:bp+pitch]
.widest:
        mov     ax,[si+G_BOT]
        sub     ax,[si+G_TOP]
        add     ax,[ds:bp+tall]
        push    ax
        mul     bx
        or      dx,dx
        pop     dx
        jnz     .direct
        cmp     ax,[ds:bp+room]
        ja      .direct
        mov     [ds:bp+pitch],bx
        mov     cx,di
        xchg    dx,[ds:bp+tall]
        mov     [si+G_LINE],dx
        inc     word [si+MADE]
        mov     ax,[si+G_BOT]           ; the time to copy it
        sub     ax,[si+G_TOP]
        mov     bx,[si+G_RIGHT]
        sub     bx,[si+G_LEFT]
        mul     bx
        shr     ax,4
        add     ax,3
        add     cx,ax
        jmp     short .next
.direct: xor    ax,ax                   ; places count from the corner of the screen
        mov     [si+G_TOP],ax
        mov     [si+G_LEFT],ax
        mov     [si+G_LINE],ax
.next:  add     si,GSIZE
        jmp     .group

; A block for BLT Copy for each sprite of group si that can be seen. The last sprite is on top. di = next block
make_blocks:
        push    ds
        pop     es
        mov     cx,[si+MEMBERS]
        cmp     cx,1
        jne     .many
        mov     bx,[si+FIRST]
        mov     bx,[bx]
        jmp     short make_block
.many:  mov     bx,bp
        add     bx,[ds:bp+slots]
        mov     cx,[ds:bp+count]
.look:  cmp     [bx+GROUP],si
        jne     .skip
        call    make_block
.skip:  add     bx,SLOT
        loop    .look
        ret

make_block:
        cmp     word [bx+NEWW],0
        je      .none
        inc     word [ds:bp+seen]
        push    cx
        push    si
        mov     si,[bx+TROW]
        mov     ax,[si]                 ; the number of its picture
        pop     si
        dec     ax
        mul     word [ds:bp+size]
        add     ax,[ds:bp+images]
        add     ax,bp
        add     al,[ds:bp+odd]
        adc     ah,0
        stosw
        mov     ax,ds
        stosw
        mov     ax,[ds:bp+row]
        stosw
        mov     ax,[bx+FROMX]
        stosw
        mov     ax,[bx+FROMY]
        stosw
        mov     cx,[ds:bp+shift]
        mov     ax,[si+G_LEFT]
        shl     ax,cl
        neg     ax
        add     ax,[bx+PLACEX]
        stosw
        mov     ax,[bx+NEWTOP]
        sub     ax,[si+G_TOP]
        add     ax,[si+G_LINE]
        stosw
        mov     ax,[bx+DOTS]
        stosw
        mov     ax,[bx+NEWH]
        stosw
        mov     ax,0FFFFh
        stosw
        pop     cx
.none:  ret

; ---------------------------------------------------------------- waiting for the end of the picture

wait_picture:
        mov     ah,10h          ; Get Display Int Address
        call    graphics
        mov     [ds:bp+old],bx
        mov     [ds:bp+old+2],es
        mov     byte [ds:bp+shown],0
        lea     bx,[bp+after]
        mov     ah,0Fh          ; Set Display Int Address
        call    graphics_own
.wait:  cmp     byte [ds:bp+shown],0
        je      .wait
        les     bx,[ds:bp+old]
        mov     ah,0Fh
        jmp     graphics

; The BIOS calls this after each picture. BASIC moves its objects then, so its routine comes next.
after:  push    ax              ; room for its address
        push    ax
        push    bp
        mov     bp,sp
        push    ax
        push    bx
        call    .here
.here:  pop     bx
        mov     byte [cs:bx+shown-.here],1
        mov     ax,[cs:bx+old-.here]
        mov     [bp+2],ax
        mov     ax,[cs:bx+old+2-.here]
        mov     [bp+4],ax
        or      ax,[bp+2]
        pop     bx
        pop     ax
        pop     bp
        jz      .none
        retf                    ; "returns" to BASIC's routine
.none:  add     sp,4
        retf

; ---------------------------------------------------------------- right after it: draw

draw_groups:
        mov     di,bp
        add     di,[ds:bp+blocks]       ; the chip may still read the blocks before di
        mov     si,bp
        add     si,[ds:bp+groups]
.group: cmp     word [si+MEMBERS],0
        je      .done
        cmp     word [si+MADE],0
        je      .draw
        call    show
        jmp     short .next
.draw:  call    make_piece
        mov     word [ds:bp+seen],0
        push    di
        call    make_blocks
        pop     dx
        call    blit                    ; the next one is elsewhere, so we need not wait
.next:  add     si,GSIZE
        jmp     short .group
.done:  ret

; Before the picture ends: put the groups together that do not have the time later
make_pieces:
        mov     ax,[ds:bp+piece]
        add     ax,bp
        add     al,[ds:bp+odd]
        adc     ah,0
        mov     [ds:bp+dest],ax
        mov     [ds:bp+dest+2],ds
        mov     [ds:bp+from],ax
        mov     ax,[ds:bp+pitch]
        mov     [ds:bp+from+2],ax
        mov     word [ds:bp+seen],0
        mov     di,bp
        add     di,[ds:bp+blocks]
        mov     si,bp
        add     si,[ds:bp+groups]
.group: cmp     word [si+MEMBERS],0
        je      .all
        cmp     word [si+MADE],0
        je      .next
        call    make_piece
        call    make_blocks
.next:  add     si,GSIZE
        jmp     short .group
.all:   cmp     word [ds:bp+seen],0
        je      .done
        call    set_dest
        mov     dx,bp
        add     dx,[ds:bp+blocks]
        call    blit
        mov     ah,18h                  ; GCP Wait
        call    graphics
.done:  ret

; From now on, sprites go to the screen itself
to_screen:
        mov     ax,[ds:bp+screen]
        mov     [ds:bp+dest],ax
        mov     ax,[ds:bp+screen+2]
        mov     [ds:bp+dest+2],ax
        mov     ax,[ds:bp+screen+4]
        mov     [ds:bp+pitch],ax
        mov     ax,[ds:bp+screen+6]
        mov     [ds:bp+tall],ax
set_dest:
        les     bx,[ds:bp+dest]
        mov     cx,[ds:bp+pitch]
        mov     dx,[ds:bp+tall]
        mov     ah,04h                  ; Set Destination Buffer. BASIC's VIEW no longer cuts anything off
        jmp     graphics

; Draw the sprites whose blocks begin at dx
blit:   pusha
        mov     cx,[ds:bp+seen]
        jcxz    .none
        mov     bx,dx
        xor     dx,dx
        xor     si,si
        xor     di,di
        mov     ax,0800h                ; BLT Copy
        call    graphics_own
.none:  popa
        ret

; Put the backgrounds of group si together, old and new
make_piece:
        pusha
        mov     ax,[si+G_LEFT]
        mov     [ds:bp+left],ax
        mov     ax,[si+G_TOP]
        sub     ax,[si+G_LINE]
        mov     [ds:bp+top],ax
        cmp     word [si+MADE],0
        je      .old
        call    fetch
.old:   mov     cx,[si+MEMBERS]
        mov     si,[si+FIRST]
        push    cx
        push    si
.back:  lodsw                           ; the old background comes back
        call    put_back
        loop    .back
        pop     si
        pop     cx
.keep:  lodsw                           ; the new one is kept
        call    keep_new
        loop    .keep
        popa
        ret

; Copy the place of group si from the screen to its piece, and the finished piece back
fetch:  pusha
        call    both_places
        push    ds
        mov     es,[ds:bp+dest+2]
        mov     ds,[ds:bp+screen+2]
        xchg    si,di
        xchg    bx,cx
        call    copy
        pop     ds
        popa
        ret

show:   pusha
        call    both_places
        mov     es,[ds:bp+screen+2]
        call    copy
        popa
        ret

; For group si: si = address of its piece, di = its place on the screen, dx = words in a line, ax = lines,
; cx = bytes from the end of a line to the next one in the piece, bx = on the screen
both_places:
        mov     ax,[si+G_TOP]
        mul     word [ds:bp+screen+4]
        add     ax,[ds:bp+screen]
        add     ax,[si+G_LEFT]
        add     ax,[si+G_LEFT]
        mov     di,ax
        mov     ax,[si+G_LINE]
        mul     word [ds:bp+from+2]
        add     ax,[ds:bp+from]
        push    ax
        mov     ax,[si+G_BOT]
        sub     ax,[si+G_TOP]
        mov     dx,[si+G_RIGHT]
        sub     dx,[si+G_LEFT]
        mov     bx,[ds:bp+screen+4]
        sub     bx,dx
        sub     bx,dx
        mov     cx,[ds:bp+from+2]
        sub     cx,dx
        sub     cx,dx
        pop     si
        ret

; Copy ax lines of dx words from ds:si to es:di. After each line, si goes on by cx and di by bx
copy:   push    bp
        mov     bp,cx
.line:  mov     cx,dx
        rep     movsw
        add     si,bp
        add     di,bx
        dec     ax
        jnz     .line
        pop     bp
        ret

; The old background of sprite ax goes to where the group is put together
put_back:
        pusha
        mov     bx,ax
        cmp     word [bx+OLDW],0
        je      .none
        mov     si,[bx+KEPT]
        call    in_target
        mov     es,[ds:bp+dest+2]
        xor     cx,cx
        call    copy
.none:  popa
        ret

; The new background of sprite ax is kept. Its new place is the old one from now on
keep_new:
        pusha
        mov     bx,ax
        lea     si,[bx+NEWW]
        mov     di,bx
        push    ds
        pop     es
        mov     cx,4
        rep     movsw
        cmp     word [bx+OLDW],0
        je      .none
        push    word [bx+KEPT]
        call    in_target
        mov     si,di
        pop     di
        push    ds
        mov     ds,[ds:bp+dest+2]
        mov     cx,bx
        xor     bx,bx
        call    copy
        pop     ds
.none:  popa
        ret

; For the old place of sprite bx: di = its address, dx = words in a line, ax = lines, bx = bytes to the next line
in_target:
        mov     ax,[bx+OLDTOP]
        sub     ax,[ds:bp+top]
        mul     word [ds:bp+pitch]
        add     ax,[ds:bp+dest]
        mov     di,[bx+OLDLEFT]
        sub     di,[ds:bp+left]
        shl     di,1
        add     di,ax
        mov     ax,[bx+OLDH]
        mov     dx,[bx+OLDW]
        mov     bx,[ds:bp+pitch]
        sub     bx,dx
        sub     bx,dx
        ret

; ---------------------------------------------------------------- which sprites touch? si = T(0,1)

; Compare each sprite with all later ones. The first number found stays.
touching:
        mov     cx,1                    ; cx = number of the sprite at si
.next:  cmp     cx,[ds:bp+count]
        jae     .done
        mov     ax,[si]
        dec     ax
        cmp     ax,[ds:bp+pics]
        jae     .skip                   ; not shown
        mov     di,si
        mov     dx,cx
.other: add     di,ROW
        inc     dx
        mov     ax,[si+2]
        sub     ax,[di+2]
        jns     .x
        neg     ax
.x:     cmp     ax,[ds:bp+wide]
        jge     .apart
        mov     ax,[si+4]
        sub     ax,[di+4]
        jns     .y
        neg     ax
.y:     cmp     ax,[ds:bp+high]
        jge     .apart
        mov     ax,[di]
        dec     ax
        cmp     ax,[ds:bp+pics]
        jae     .apart
        cmp     word [si+10],0
        jne     .both
        mov     [si+10],dx
.both:  cmp     word [di+10],0
        jne     .apart
        mov     [di+10],cx
.apart: cmp     dx,[ds:bp+count]
        jb      .other
.skip:  add     si,ROW
        inc     cx
        jmp     short .next
.done:  ret
