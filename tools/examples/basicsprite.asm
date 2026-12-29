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
; Against flicker it works from the top down, ahead of the lines that go to the screen. Sprites on the same
; lines make a band. For each band it puts the old background back, keeps the new one, and draws.
; The processor does the first two and the graphics chip the last: that is faster than three lists for the chip.
;
; BASIC can move its arrays at any time, so nothing here may depend on the address.

        cpu     186
        org     0

ROW     equ     12              ; bytes that T has for each sprite
BLOCK   equ     20              ; bytes in a parameter block of BLT Copy

; What we know about each sprite
OLD     equ     0               ; where its background came from: address on the screen,
OLDW    equ     2               ;   words in a line (0 = nothing kept),
OLDH    equ     4               ;   lines,
OLDTOP  equ     6               ;   first line
NEW     equ     8               ; the same for its new place
NEWW    equ     10
NEWH    equ     12
NEWTOP  equ     14
KEPT    equ     16              ; where its background is kept
TOP     equ     18              ; first and last line + 1 of both places together
BOTTOM  equ     20
BAND    equ     22
FROMX   equ     24              ; first dot and line of the picture, if it is cut at the left or at the top
FROMY   equ     26
PLACEX  equ     28
DOTS    equ     30              ; how much of the width can be seen
SLOT    equ     32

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
order:  dw      0               ;   count words,
bands:  dw      0               ;   count + 1 times two words,
blocks: dw      0               ;   count * BLOCK bytes,
under:  dw      0               ;   count * keep bytes,
images: dw      0               ;   and the pictures. This must be even
moved:  dw      0               ; bytes in all pictures
number: dw      16              ; colors
colors: times 16 dw 0

fresh:  db      1               ; the first call also sets the colors
odd:    db      0               ; 1 = the pictures are moved by one, because the array begins at an odd address
shown:  db      0               ; set after each picture
old:    dd      0               ; BASIC's own routine for that
table:  dw      0               ; T(0,1)
screen: dw      0, 0, 0, 0      ; where the screen is, bytes in a line, lines
state:  times 36 dw 0           ; what BASIC has set in the graphics chip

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
        call    make_bands
        call    make_blocks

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
        les     bx,[ds:bp+screen]
        mov     cx,[ds:bp+screen+4]
        mov     dx,[ds:bp+screen+6]
        mov     ah,04h          ; Set Destination Buffer. BASIC's VIEW no longer cuts anything off
        call    graphics
        call    wait_picture            ; as late as possible: the lines at the top come soon
        call    draw_bands
        cmp     byte [ds:bp+fresh],0
        je      .colored
        mov     byte [ds:bp+fresh],0
        lea     bx,[bp+colors]
        mov     cx,[ds:bp+number]
        xor     dx,dx
        mov     ax,0A00h        ; Set Palette, border in color 0
        call    graphics_own
.colored:
        mov     ah,18h          ; GCP Wait
        call    graphics
        lea     bx,[bp+state]
        mov     ah,1Dh          ; Restore GCP
        call    graphics_own
        pop     si
        call    touching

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

place:  xor     ax,ax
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
        shl     ax,1
        mov     cx,ax
        mov     ax,[bx+NEWTOP]
        mul     word [ds:bp+screen+4]
        add     ax,cx
        add     ax,[ds:bp+screen]
        mov     [bx+NEW],ax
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
        loop    .next
        ret

; Write how many of the list belong to each band. A band ends where the next sprite begins below all before it.
make_bands:
        mov     si,bp
        add     si,[ds:bp+order]
        mov     di,bp
        add     di,[ds:bp+bands]
        mov     cx,dx
        xor     dx,dx                   ; dx = where the band ends
        mov     word [di],0
        jcxz    .done
        sub     di,4
.next:  lodsw
        mov     bx,ax
        cmp     [bx+TOP],dx
        jl      .in
        add     di,4                    ; a new band
        mov     word [di],0
        mov     word [di+2],0
.in:    inc     word [di]
        mov     [bx+BAND],di
        cmp     [bx+BOTTOM],dx
        jle     .more
        mov     dx,[bx+BOTTOM]
.more:  loop    .next
        mov     word [di+4],0           ; the end
.done:  ret

; A block for BLT Copy for each sprite, band after band. In a band, the last sprite is on top.
make_blocks:
        push    ds
        pop     es
        mov     di,bp
        add     di,[ds:bp+blocks]
        mov     si,bp
        add     si,[ds:bp+bands]
.band:  cmp     word [si],0
        je      .done
        mov     bx,bp
        add     bx,[ds:bp+slots]
        mov     dx,[ds:bp+table]
        mov     cx,[ds:bp+count]
.next:  cmp     word [bx+NEWW],0
        je      .skip
        cmp     [bx+BAND],si
        jne     .skip
        inc     word [si+2]
        push    dx
        xchg    si,dx
        mov     ax,[si]                 ; the number of its picture
        xchg    si,dx
        dec     ax
        mul     word [ds:bp+size]
        add     ax,[ds:bp+images]
        add     ax,bp
        pop     dx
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
        mov     ax,[bx+PLACEX]
        stosw
        mov     ax,[bx+NEWTOP]
        stosw
        mov     ax,[bx+DOTS]
        stosw
        mov     ax,[bx+NEWH]
        stosw
        mov     ax,0FFFFh
        stosw
.skip:  add     bx,SLOT
        add     dx,ROW
        loop    .next
        add     si,4
        jmp     short .band
.done:  ret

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

draw_bands:
        mov     bx,bp
        add     bx,[ds:bp+bands]
        mov     dx,bp
        add     dx,[ds:bp+blocks]       ; dx = next block
        mov     si,bp
        add     si,[ds:bp+order]        ; si = next in the list
.band:  mov     cx,[bx]
        jcxz    .done
        push    si
        push    cx
.back:  lodsw                           ; the old background comes back
        call    put_back
        loop    .back
        pop     cx
        pop     si
.keep:  lodsw                           ; the new one is kept
        call    keep_new
        loop    .keep
        mov     cx,[bx+2]
        jcxz    .drawn
        push    bx
        push    si
        push    dx
        mov     bx,dx
        push    cx
        xor     dx,dx
        xor     si,si
        xor     di,di
        mov     ax,0800h                ; BLT Copy. The next band is on other lines, so we need not wait
        call    graphics_own
        pop     cx
        pop     dx
        imul    cx,cx,BLOCK
        add     dx,cx
        pop     si
        pop     bx
.drawn: add     bx,4
        jmp     short .band
.done:  ret

put_back:
        pusha
        mov     bx,ax
        mov     cx,[bx+OLDW]
        jcxz    .none
        mov     dx,[bx+OLDH]
        mov     si,[bx+KEPT]
        mov     di,[bx+OLD]
        mov     es,[ds:bp+screen+2]
        mov     bx,cx
        shl     bx,1
        neg     bx
        add     bx,[ds:bp+screen+4]     ; from the end of a line to the next
        mov     ax,cx
.line:  mov     cx,ax
        rep     movsw
        add     di,bx
        dec     dx
        jnz     .line
.none:  popa
        ret

keep_new:
        pusha
        mov     bx,ax
        lea     si,[bx+NEW]             ; the new place is the old one from now on
        lea     di,[bx+OLD]
        push    ds
        pop     es
        mov     cx,4
        rep     movsw
        mov     cx,[bx+NEWW]
        jcxz    .none
        mov     dx,[bx+NEWH]
        mov     di,[bx+KEPT]
        mov     si,[bx+NEW]
        mov     bx,cx
        shl     bx,1
        neg     bx
        add     bx,[ds:bp+screen+4]
        mov     ax,cx
        push    ds
        mov     ds,[ds:bp+screen+2]
.line:  mov     cx,ax
        rep     movsw
        add     si,bx
        dec     dx
        jnz     .line
        pop     ds
.none:  popa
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
