; A level that scrolls, with fast sprites, for the Mindset's BASIC. See docs/basic-scrolling.md
; Build:  yasm -f bin basicscroll.asm -o basicscroll.bin      (nasm works too)
;
; The level editor puts this in front of the level (For BASIC, Save .LVL). BASIC loads both into an array:
;
;   DEF SEG:BLOAD "HILLS.LVL",VARPTR(S(0))
;   S=VARPTR(S(0)):CALL S(T(0,1))
;
; T has six numbers for each sprite, as in basicsprite.asm. T(1,0) and T(2,0) say which part of the level can be
; seen, and T(3,0) and T(4,0) how far that moves with each call. If no other sprite touches sprite n, T(5,n) is the
; type of the level's tile there, as a negative number.
;
; What can be seen of the level is kept in memory as a ribbon: all of its lines, one after the other. One word further
; on in memory, the same ribbon shows the level one word (4 dots) further to the right, and only the last word of each
; line is new. So scrolling costs little. At the end of the memory for it, everything is drawn once more.
; Sprites are drawn on the ribbon, never on the screen, and the old background is put back the next time.
;
; Then all lines are copied to the screen. That is slower than the line of light that goes down the screen. So we
; start right after it (the BIOS can call us at any line) and stay behind it, and are done before the next one catches up. Nothing tears or flickers.
;
; BASIC can move its arrays at any time, so nothing here may depend on the address.

        cpu     186
        org     0

ROW     equ     12              ; bytes that T has for each sprite
BLOCK   equ     20              ; bytes in a parameter block of BLT Copy
PITCH   equ     160             ; bytes in a line: 320 dots in 16 colors
BLANK   equ     62              ; lines between the end of a picture and the first line of the next

; What we know about each sprite
OLDW    equ     0               ; where its background came from: words in a line (0 = nothing kept), lines, address
OLDH    equ     2               ;   in the ribbon
OLDAT   equ     4
SLOT    equ     6

        jmp     start
        align   4
count:  dw      16              ; the level editor fills these in. Sprites
pics:   dw      1               ; pictures
wide:   dw      16
high:   dw      16
row:    dw      8               ; bytes in a line of a picture
size:   dw      128             ; bytes in a picture
lines:  dw      128             ; lines of the level that can be seen
first:  dw      24              ; the line of the screen where they begin
keep:   dw      160             ; bytes to keep the background of one sprite
mapw:   dw      20              ; the level, in tiles
maph:   dw      8
tile:   dw      4               ; a tile has 1 << tile dots
images: dw      0               ; places from the start: the sprites' pictures. This must be even
moved:  dw      0               ;   bytes in them
tiles:  dw      0               ;   the level's tiles
types:  dw      0               ;   a byte for each tile
map:    dw      0               ;   a byte for each square
slots:  dw      0               ;   count * SLOT bytes,
blocks: dw      0               ;   count * BLOCK bytes,
under:  dw      0               ;   count * keep bytes,
ribbon: dw      0               ;   and the ribbon. This must be even
spare:  dw      0               ; bytes that the ribbon can move
colors: times 16 dw 0

fresh:  db      1               ; the first call also sets the colors
odd:    db      0               ; 1 = the pictures are moved by one, because the array begins at an odd address
again:  db      1               ; draw the whole ribbon
shown:  db      0               ; set after each picture
old:    dd      0               ; BASIC's own routine for that
table:  dw      0               ; T(0,1)
screen: dw      0, 0, 0, 0      ; where the screen is, bytes in a line, lines
state:  times 36 dw 0           ; what BASIC has set in the graphics chip
viewx:  dw      0               ; what can be seen: words from the left,
viewy:  dw      0               ;   and lines from the top
drift:  dw      0               ; how far the ribbon has moved
blits:  dw      0               ; sprites to draw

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
        mov     [ds:bp+table],si
        mov     ah,01h          ; Get Screen Mode
        call    graphics
        cmp     al,2
        je      .right
        jmp     .done           ; another SCREEN: drawing would only make a mess

.right: call    align_pictures
        mov     ah,05h          ; Get Destination Buffer
        call    graphics
        mov     [ds:bp+screen],bx
        mov     [ds:bp+screen+2],es
        mov     [ds:bp+screen+4],cx
        mov     [ds:bp+screen+6],dx
        push    ds
        pop     es
        call    put_back
        call    scroll
        call    places

        mov     ah,18h          ; GCP Wait: BASIC's last drawing must be done
        call    graphics
        lea     bx,[bp+state]
        mov     ax,1C01h        ; Save GCP
        call    graphics_own
        cmp     word [ds:bp+blits],0
        je      .drawn
        mov     ax,2200h        ; Set Param Block Mode: one block after the other
        call    graphics
        mov     bx,0FFFFh
        mov     ah,06h          ; Set Write Mask: all bits
        call    graphics
        mov     bx,0100h
        mov     ah,02h          ; Set Transfer Mode: color 0 is see-through
        call    graphics
        call    ribbon_start
        mov     cx,PITCH
        mov     dx,[ds:bp+lines]
        mov     ah,04h          ; Set Destination Buffer
        call    graphics_own
        mov     bx,bp
        add     bx,[ds:bp+blocks]
        mov     cx,[ds:bp+blits]
        xor     dx,dx
        xor     si,si
        xor     di,di
        mov     ax,0800h        ; BLT Copy
        call    graphics_own
.drawn: cmp     byte [ds:bp+fresh],0
        je      .colored
        mov     byte [ds:bp+fresh],0
        lea     bx,[bp+colors]
        mov     cx,16
        xor     dx,dx
        mov     ax,0A00h        ; Set Palette, border in color 0
        call    graphics_own
.colored:
        mov     si,[ds:bp+table]
        call    touching
        call    ground
        mov     ah,18h          ; GCP Wait
        call    graphics
        lea     bx,[bp+state]
        mov     ah,1Dh          ; Restore GCP
        call    graphics_own
        call    wait_picture
        call    show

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

; bx = the address of the ribbon's first word that can be seen
ribbon_start:
        mov     bx,bp
        add     bx,[ds:bp+ribbon]
        add     bl,[ds:bp+odd]
        adc     bh,0
        add     bx,[ds:bp+drift]
        ret

; The graphics chip needs even addresses, but an array can begin at an odd one.
align_pictures:
        mov     ax,bp
        and     al,1
        cmp     al,[ds:bp+odd]
        je      .done
        mov     [ds:bp+odd],al
        mov     byte [ds:bp+again],1    ; the ribbon is just drawn anew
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

; ---------------------------------------------------------------- the ribbon

; Put the backgrounds of all sprites back. They were all kept before the first sprite was drawn
put_back:
        mov     bx,bp
        add     bx,[ds:bp+slots]
        mov     si,bp
        add     si,[ds:bp+under]
        mov     cx,[ds:bp+count]
.next:  push    cx
        push    si
        mov     dx,[bx+OLDW]
        or      dx,dx
        jz      .none
        mov     word [bx+OLDW],0
        cmp     byte [ds:bp+again],0
        jne     .none                   ; the ribbon is drawn anew anyway
        mov     ax,[bx+OLDH]
        mov     di,bx
        call    ribbon_start            ; it has not moved yet
        xchg    bx,di
        add     di,[bx+OLDAT]
        push    bx
        mov     bx,PITCH
        sub     bx,dx
        sub     bx,dx
.line:  mov     cx,dx
        rep     movsw
        add     di,bx
        dec     ax
        jnz     .line
        pop     bx
.none:  pop     si
        pop     cx
        add     si,[ds:bp+keep]
        add     bx,SLOT
        loop    .next
        ret

; Move what can be seen, stop at the level's edges, and draw what is new
scroll: mov     si,[ds:bp+table]
        sub     si,ROW                  ; T(0,0)
        mov     ax,[si+2]
        add     ax,[si+6]
        mov     bx,[ds:bp+mapw]
        mov     dx,320
        call    limit
        mov     [si+2],ax
        shr     ax,2                    ; 4 dots are a word
        push    ax
        mov     ax,[si+4]
        add     ax,[si+8]
        mov     bx,[ds:bp+maph]
        mov     dx,[ds:bp+lines]
        call    limit
        mov     [si+4],ax
        pop     bx                      ; bx = words, ax = lines
        mov     cx,bx
        sub     cx,[ds:bp+viewx]        ; cx, dx = how far it moves
        mov     dx,ax
        sub     dx,[ds:bp+viewy]
        mov     [ds:bp+viewx],bx
        mov     [ds:bp+viewy],ax
        cmp     byte [ds:bp+again],0
        jne     .all
        cmp     cx,80                   ; nothing of the old part can be seen?
        jge     .all
        cmp     cx,-80
        jle     .all
        cmp     dx,[ds:bp+lines]
        jge     .all
        mov     ax,dx
        neg     ax
        cmp     ax,[ds:bp+lines]
        jge     .all
        imul    ax,dx,PITCH
        add     ax,cx
        add     ax,cx
        add     ax,[ds:bp+drift]
        js      .all                    ; less than half the memory, so there is no overflow
        cmp     ax,[ds:bp+spare]
        ja      .all
        mov     [ds:bp+drift],ax

        push    dx
        xor     ax,ax                   ; new words at the left or at the right
        jcxz    .across
        or      cx,cx
        jns     .right
        neg     cx
        jmp     short .column
.right: mov     ax,80
        sub     ax,cx
.column: xor    bx,bx
        mov     dx,[ds:bp+lines]
        call    draw
.across: pop    dx
        or      dx,dx                   ; new lines at the top or at the bottom
        jz      .done
        xor     bx,bx
        or      dx,dx
        jns     .down
        neg     dx
        jmp     short .lines
.down:  mov     bx,[ds:bp+lines]
        sub     bx,dx
.lines: xor     ax,ax
        mov     cx,80
        jmp     short draw
.done:  ret

.all:   mov     byte [ds:bp+again],0
        mov     ax,[ds:bp+spare]        ; leave the room where it will go: before the ribbon, or behind it
        or      cx,cx
        js      .place
        or      dx,dx
        js      .place
        xor     ax,ax
.place: mov     [ds:bp+drift],ax
        xor     ax,ax
        xor     bx,bx
        mov     cx,80
        mov     dx,[ds:bp+lines]
        jmp     short draw

; ax = a place in the level, bx = its size in tiles, dx = dots or lines that can be seen: keep it inside
limit:  mov     cx,[ds:bp+tile]
        shl     bx,cl
        sub     bx,dx
        cmp     ax,bx
        jle     .low
        mov     ax,bx
.low:   or      ax,ax
        jns     .done
        xor     ax,ax
.done:  ret

; Draw a part of the level: from word ax and line bx of what can be seen, cx words and dx lines. Tile by tile
draw:   mov     si,bp
        push    bp
        sub     sp,14
        mov     bp,sp                   ; our data is [si+...] or [di+...] here, and this on the stack:
WORDS   equ     0
LINES_  equ     2
X       equ     4                       ; place in the level
Y       equ     6
GOAL    equ     8                       ; address in the ribbon
LEFT    equ     10                      ; words that are left in this row
HERE    equ     12                      ; lines that this row of tiles has
        mov     [bp+WORDS],cx
        mov     [bp+LINES_],dx
        push    bx
        push    ax
        imul    di,bx,PITCH
        add     di,ax
        add     di,ax
        add     di,si
        add     di,[si+ribbon]
        add     di,[si+drift]
        mov     al,[si+odd]
        xor     ah,ah
        add     di,ax
        mov     [bp+GOAL],di
        pop     ax
        pop     bx
        add     ax,[si+viewx]
        mov     [bp+X],ax
        add     bx,[si+viewy]
        mov     [bp+Y],bx

.row:   mov     cx,[si+tile]
        mov     ax,1
        shl     ax,cl                   ; ax = lines in a tile
        mov     bx,[bp+Y]
        mov     dx,ax
        dec     dx
        and     dx,bx                   ; dx = line in the tile
        sub     ax,dx
        cmp     ax,[bp+LINES_]
        jbe     .lines
        mov     ax,[bp+LINES_]
.lines: mov     [bp+HERE],ax
        shr     bx,cl                   ; the row in the map
        mov     ax,bx
        push    dx
        mul     word [si+mapw]
        pop     dx
        add     ax,[si+map]
        add     ax,si
        mov     bx,ax                   ; bx = the row's first square
        mov     ax,[bp+WORDS]
        mov     [bp+LEFT],ax
        mov     ax,[bp+X]
        dec     cx
        dec     cx                      ; cl = shift for words in a tile
        mov     di,ax
        shr     di,cl
        add     bx,di                   ; bx = the first square
        mov     di,1
        shl     di,cl                   ; di = words in a tile
        push    di
        dec     di
        and     di,ax                   ; di = word in the tile
        pop     ax
        push    word [bp+GOAL]
.tile:  ; bx = square, di = word in the tile, ax = words in a tile, dx = line in the tile
        push    ax
        push    bx
        push    dx
        push    si
        mov     cx,ax
        sub     cx,di
        cmp     cx,[bp+LEFT]
        jbe     .words
        mov     cx,[bp+LEFT]
.words: sub     [bp+LEFT],cx            ; cx = words to copy in each line
        push    cx
        push    ax
        mov     cx,[si+tile]
        shl     dx,cl
        shr     dx,1                    ; two dots are a byte
        shl     di,1
        add     di,dx                   ; di = place in the tile
        mov     al,[bx]
        xor     ah,ah
        shl     cx,1
        dec     cx
        shl     ax,cl                   ; bytes in a tile: 128 or 32
        add     di,ax
        add     di,[si+tiles]
        add     si,di
        pop     ax
        shl     ax,1                    ; ax = bytes in a line of the tile
        pop     cx
        mov     di,[bp+GOAL]
        mov     dx,[bp+HERE]
        sub     ax,cx
        sub     ax,cx                   ; from the end of a line to the next, in the tile
        mov     bx,PITCH
        sub     bx,cx
        sub     bx,cx                   ; and in the ribbon
        push    cx
        cmp     cx,2                    ; one or two new words are the usual case, and faster this way
        jb      .one
        je      .two
.line:  push    cx
        rep     movsw
        pop     cx
        add     si,ax
        add     di,bx
        dec     dx
        jnz     .line
        jmp     short .copied
.two:   movsw
        movsw
        add     si,ax
        add     di,bx
        dec     dx
        jnz     .two
        jmp     short .copied
.one:   movsw
        add     si,ax
        add     di,bx
        dec     dx
        jnz     .one
.copied:
        pop     cx
        shl     cx,1
        add     [bp+GOAL],cx
        pop     si
        pop     dx
        pop     bx
        pop     ax
        inc     bx
        xor     di,di
        cmp     word [bp+LEFT],0
        je      .end
        jmp     .tile
.end:
        pop     di                      ; the next row of tiles
        mov     ax,[bp+HERE]
        add     [bp+Y],ax
        imul    cx,ax,PITCH
        add     di,cx
        mov     [bp+GOAL],di
        sub     [bp+LINES_],ax
        jz      .done
        jmp     .row
.done:  add     sp,14
        pop     bp
        ret

; ---------------------------------------------------------------- the sprites

; Move all sprites, keep their backgrounds, and make a list for BLT Copy
places: mov     word [ds:bp+blits],0
        mov     si,[ds:bp+table]
        mov     bx,bp
        add     bx,[ds:bp+slots]
        mov     ax,bp
        add     ax,[ds:bp+under]
        mov     di,bp
        add     di,[ds:bp+blocks]
        mov     cx,[ds:bp+count]
.next:  push    ax
        push    cx
        call    place
        pop     cx
        pop     ax
        add     ax,[ds:bp+keep]
        add     si,ROW
        add     bx,SLOT
        loop    .next
        ret

; si = its numbers in T, bx = its slot, ax = where to keep the background, di = next block for BLT Copy
place:  mov     word [si+10],0          ; touches nothing
        push    ax
        mov     ax,[si]
        dec     ax
        cmp     ax,[ds:bp+pics]
        jae     .out                    ; hidden. Also for 0 and below
        push    di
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
        mov     ax,[si+8]               ; it moves
        add     [si+4],ax
        mov     ax,[si+6]
        add     [si+2],ax
        mov     word [di],0             ; the part of the picture begins here
        mov     word [di+2],0
        mov     ax,[si+2]
        mov     dx,[ds:bp+wide]
        mov     cx,320
        call    cut
        jle     .away
        mov     [di+4],ax
        mov     [di+8],dx
        inc     di
        inc     di
        mov     ax,[si+4]
        mov     dx,[ds:bp+high]
        mov     cx,[ds:bp+lines]
        call    cut
        jle     .away
        mov     [di+4],ax
        mov     [di+8],dx
        dec     di
        dec     di
        mov     word [di+12],0FFFFh
        inc     word [ds:bp+blits]
        jmp     short .seen
.away:  pop     di
.out:   pop     ax
        ret

.seen:  pop     ax                      ; the block stays
        pop     ax                      ; ax = where to keep the background
        push    di
        push    si
        push    ax
        mov     ax,[di+4]               ; the words that it covers
        mov     dx,[di+8]
        add     dx,ax
        dec     dx
        shr     dx,2
        shr     ax,2
        sub     dx,ax
        inc     dx
        mov     [bx+OLDW],dx
        imul    cx,[di+6],PITCH
        add     ax,ax
        add     ax,cx
        mov     [bx+OLDAT],ax
        mov     cx,[di+10]
        mov     [bx+OLDH],cx
        pop     di
        push    bx
        call    ribbon_start
        add     ax,bx
        mov     si,ax
        mov     ax,cx                   ; ax = lines
        mov     bx,PITCH
        sub     bx,dx
        sub     bx,dx
.line:  mov     cx,dx
        rep     movsw
        add     si,bx
        dec     ax
        jnz     .line
        pop     bx
        pop     si
        pop     di
        add     di,14
        ret

; ax = place, dx = size, cx = the edge. Gives what can be seen of both, how much is missing at the beginning in [di],
; and flags for "jle: nothing"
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

; Which sprites touch? si = T(0,1)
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

; What does the level have where the sprites are? Looks at the middle of all four sides, and takes the highest type
ground: mov     si,[ds:bp+table]
        mov     cx,[ds:bp+count]
.next:  mov     ax,[si]
        dec     ax
        cmp     ax,[ds:bp+pics]
        jae     .skip
        cmp     word [si+10],0
        jne     .skip
        push    cx
        push    word 0                  ; the highest type so far
        mov     dx,[ds:bp+wide]
        shr     dx,1
        mov     ax,[si+4]
        call    row_at
        jc      .top
        mov     ax,dx
        call    type_at
.top:   mov     ax,[si+4]
        add     ax,[ds:bp+high]
        dec     ax
        call    row_at
        jc      .bottom
        mov     ax,dx
        call    type_at
.bottom: mov    ax,[ds:bp+high]
        shr     ax,1
        add     ax,[si+4]
        call    row_at
        jc      .sides
        xor     ax,ax
        call    type_at
        mov     ax,[ds:bp+wide]
        dec     ax
        call    type_at
.sides: pop     ax
        neg     ax
        mov     [si+10],ax
        pop     cx
.skip:  add     si,ROW
        loop    .next
        ret

row_at:                                 ; ax = a line of the screen. Gives di = the first square of that row
        cmp     ax,[ds:bp+lines]
        jae     .out                    ; not on the screen. Also for less than 0
        add     ax,[ds:bp+viewy]
        mov     cx,[ds:bp+tile]
        shr     ax,cl
        push    dx
        mul     word [ds:bp+mapw]
        pop     dx
        add     ax,bp
        add     ax,[ds:bp+map]
        mov     di,ax
        clc
        ret
.out:   stc
        ret

type_at:                                ; ax = a place across sprite si, di = the row
        add     ax,[si+2]
        cmp     ax,320
        jae     .out
        mov     bx,[ds:bp+viewx]
        shl     bx,2
        add     ax,bx
        mov     cx,[ds:bp+tile]
        shr     ax,cl
        mov     bx,ax
        mov     bl,[bx+di]
        xor     bh,bh
        add     bx,bp
        add     bx,[ds:bp+types]
        mov     al,[bx]
        xor     ah,ah
        mov     bx,sp
        cmp     ax,[ss:bx+2]
        jbe     .out
        mov     [ss:bx+2],ax
.out:   ret

; ---------------------------------------------------------------- to the screen

wait_picture:
        mov     ah,10h          ; Get Display Int Address
        call    graphics
        mov     [ds:bp+old],bx
        mov     [ds:bp+old+2],es
        mov     byte [ds:bp+shown],0
        lea     bx,[bp+after]
        mov     ah,0Fh          ; Set Display Int Address
        call    graphics_own
        mov     ax,[ds:bp+lines]        ; few lines are copied before the next picture gets to them. We can start
        mov     cx,ax                   ;   as soon as this one ends, and that is the usual line for the call
        shr     ax,1
        add     cx,ax
        mov     ax,[ds:bp+first]
        add     ax,BLANK
        cmp     ax,cx
        jae     .wait
        mov     ax,[ds:bp+first]        ; otherwise let the picture show the first line, and stay behind it
        inc     ax
        call    call_at
.wait:  cmp     byte [ds:bp+shown],0
        je      .wait
        mov     al,199
        call    call_at
        les     bx,[ds:bp+old]
        mov     ah,0Fh
        jmp     graphics

call_at:
        xor     bx,bx
        mov     ah,07h          ; Set Display Interrupt (INT EEh): after line al
        push    bp
        push    ds
        int     0EEh
        pop     ds
        pop     bp
        ret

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

; Copy the ribbon to the screen
show:
        mov     ax,[ds:bp+first]
        mul     word [ds:bp+screen+4]
        add     ax,[ds:bp+screen]
        mov     di,ax
        call    ribbon_start
        mov     si,bx
        imul    cx,[ds:bp+lines],PITCH/2
        mov     es,[ds:bp+screen+2]
        rep     movsw                   ; the lines are as long as those of the screen
        push    ds
        pop     es
        ret
