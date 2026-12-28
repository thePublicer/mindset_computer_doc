; The start of the test disk that testdisk.py makes: a boot sector, and the file MINIDOS.SYS.
; Build:  yasm -f bin minidos.asm -o minidos.bin      (nasm works too)
;
; It lets the disk start a Mindset without MS-DOS. It is not a real DOS: it knows just the calls that
; TEST.COM and the programs on that disk use, one open file at a time, and writing only at its end.
; It is made for 360 KB disks: 9 sectors, 2 sides, 2 sectors for each cluster.

        cpu     186

SYSTEM  equ     0100h                   ; segment of this program
FIRST   equ     12                      ; first sector of the files
META    equ     11                      ; sectors with both FATs and the directory, from sector 1 on
ROOT    equ     4*512                   ; where the directory starts in them
ENTRIES equ     112
CLUSTERS equ    354

; ---------------------------------------------------------------- the boot sector, at 0000:7C00

        section .boot start=0 vstart=7C00h
        jmp     short boot
        nop
        db      'MINDSET '              ; the same numbers as in makedisk.py
        dw      512
        db      2
        dw      1
        db      2
        dw      ENTRIES, 720
        db      0FDh
        dw      2, 9, 2, 0

boot:   cli
        xor     ax,ax
        mov     ss,ax
        mov     sp,7C00h
        sti
        cld
        mov     ds,ax
        push    word SYSTEM
        pop     es
        xor     bx,bx                   ; MINIDOS.SYS is the first file, in one piece
        mov     si,FIRST
        mov     di,(system_end-system+511)/512
.next:  mov     bp,4                    ; tries
.try:   mov     ax,si
        mov     cl,9
        div     cl                      ; al = track, ah = sector
        mov     cl,ah
        inc     cx
        mov     dh,al
        and     dh,1
        shr     al,1
        mov     ch,al
        mov     dl,0
        mov     ax,0201h
        int     13h
        jnc     .good
        mov     ah,0
        int     13h
        dec     bp
        jnz     .try
        jmp     short .bad
.good:  add     bx,512
        inc     si
        dec     di
        jnz     .next
        cmp     word [es:2],'MS'
        jne     .bad
        jmp     SYSTEM:0
.bad:   mov     si,bad_text
.print: lodsb
        or      al,al
        jz      .wait
        mov     ah,0Eh
        mov     bx,7
        int     10h
        jmp     .print
.wait:  mov     ah,0
        int     16h
        int     19h
bad_text db     13,10,'This disk cannot start. Any key: try again',13,10,0
        times 510-($-$$) db 0
        dw      0AA55h

; ---------------------------------------------------------------- MINIDOS.SYS, at SYSTEM:0000

        section .system follows=.boot align=1 vstart=0
system: jmp     short begin
        dw      'MS'

begin:  cld
        cli
        mov     ax,cs
        mov     ds,ax
        mov     es,ax
        mov     ss,ax
        mov     sp,stack_end
        xor     ax,ax                   ; nothing else is running yet
        mov     [parent],ax
        mov     [entry],ax
        mov     word [free_seg],SYSTEM+(memory_end+15)/16
        push    es
        mov     es,ax
        mov     di,20h*4                ; interrupts 20h to 2Fh
        mov     cx,16
.vector:
        mov     ax,nothing
        stosw
        mov     ax,cs
        stosw
        loop    .vector
        mov     word [es:20h*4],int20
        mov     word [es:21h*4],int21
        lds     si,[es:1Eh*4]           ; the BIOS expects 8 sectors on a track: say 9
        mov     [cs:old_table],si
        mov     [cs:old_table+2],ds
        mov     word [es:1Eh*4],table
        mov     [es:1Eh*4+2],cs
        pop     es
        mov     di,table
        mov     cx,11
        rep     movsb
        push    cs
        pop     ds
        mov     byte [table+4],9
        sti
        mov     ax,3
        int     10h
        push    cs                      ; start TEST.COM
        pop     es
        mov     si,first_name
        call    parse
        call    execute                 ; comes back only if that fails
over:   mov     si,no_text
.show:  call    print
        call    key
        xor     ax,ax                   ; the next system must not find our table
        mov     es,ax
        mov     ax,[old_table]
        mov     [es:1Eh*4],ax
        mov     ax,[old_table+2]
        mov     [es:1Eh*4+2],ax
        int     19h
nothing: iret

int20:  mov     ah,4Ch
; All registers go on the caller's stack. Then we use our own, because the BIOS needs some room.
int21:  cld
        pusha
        push    ds
        push    es
        push    cs
        pop     ds
        cli
        mov     [user+2],ss
        mov     [user],sp
        mov     bp,sp
        push    ss
        pop     es
        push    cs
        pop     ss
        mov     sp,stack_end
        sti
AX_     equ     18                      ; es:bp = the registers of the caller
BX_     equ     12
CX_     equ     16
DX_     equ     14
DS_     equ     2
ES_     equ     0
FLAGS_  equ     24

again:  mov     di,calls
.find:  cmp     byte [di],0FFh
        je      .unknown
        cmp     ah,[di]
        je      .found
        add     di,3
        jmp     .find
.unknown:
        mov     ax,1
        stc
        jmp     short .done
.found: call    [di+1]                  ; with ax, cx, dx and bx of the caller
.done:  les     bp,[user]
        mov     [es:bp+AX_],ax
        jc      .carry                  ; the answer
        and     byte [es:bp+FLAGS_],0FEh
        jmp     short back
.carry: or      byte [es:bp+FLAGS_],1
back:   cli
        mov     ss,[user+2]
        mov     sp,[user]
        pop     es
        pop     ds
        popa
        iret

calls:
%macro  dos 2
        db      %1
        dw      %2
%endmacro
        dos     01h, echo_key
        dos     02h, put
        dos     07h, get
        dos     08h, get
        dos     09h, text
        dos     0Ah, input
        dos     0Bh, waiting
        dos     0Ch, flush
        dos     25h, set_vector
        dos     30h, version
        dos     35h, get_vector
        dos     3Ch, create
        dos     3Dh, open
        dos     3Eh, good
        dos     40h, write
        dos     42h, good               ; there is only the end of the file
        dos     4Ah, resize
        dos     4Bh, start
        dos     4Ch, terminate
        db      0FFh

; ---------------------------------------------------------------- text and keys

put:    push    ax
        mov     al,dl
        call    tty
        pop     ax
        clc
        ret
tty:    push    ax
        push    bx
        mov     ah,0Eh
        mov     bx,7
        int     10h
        pop     bx
        pop     ax
        ret
text:   push    ax
        push    ds
        mov     ds,[es:bp+DS_]
        mov     si,dx
.next:  lodsb
        cmp     al,'$'
        je      .end
        call    tty
        jmp     .next
.end:   pop     ds
        pop     ax
        clc
        ret
print:  lodsb                           ; our own, up to a 0
        or      al,al
        jz      .end
        call    tty
        jmp     print
.end:   ret
key:    mov     ah,0
        int     16h
        ret
get:    push    ax
        call    key
        mov     bl,al
        pop     ax
        mov     al,bl
        clc
        ret
echo_key:
        call    get
        jmp     tty
waiting:
        push    ax
        mov     ah,1
        int     16h
        pop     ax
        mov     al,0
        jz      .none
        dec     al
.none:  clc
        ret
flush:  push    ax                      ; forget the keys, then do the call in al
.next:  mov     ah,1
        int     16h
        jz      .empty
        call    key
        jmp     .next
.empty: pop     ax
        cmp     al,0Ah
        ja      good
        mov     ah,al
        pop     bx                      ; not back to the first call
        jmp     again
input:  push    ax                      ; ds:dx = room, length, text
        push    ds
        mov     ds,[es:bp+DS_]
        mov     si,dx
        xor     bx,bx
.next:  call    key
        cmp     al,13
        je      .end
        cmp     al,8
        je      .delete
        cmp     al,' '
        jb      .next
        mov     cl,[si]
        dec     cx
        cmp     bl,cl
        jae     .next
        mov     [si+bx+2],al
        inc     bx
        call    tty
        jmp     .next
.delete:
        or      bx,bx
        jz      .next
        dec     bx
        call    tty
        mov     al,' '
        call    tty
        mov     al,8
        call    tty
        jmp     .next
.end:   mov     [si+bx+2],al
        mov     [si+1],bl
        call    tty
        pop     ds
        pop     ax
good:   clc
        ret

; ---------------------------------------------------------------- vectors and memory

set_vector:
        mov     bx,[es:bp+DS_]
        push    es
        call    vector
        mov     [es:di],dx
        mov     [es:di+2],bx
        pop     es
        jmp     good
get_vector:
        push    es
        call    vector
        mov     cx,[es:di]
        mov     dx,[es:di+2]
        pop     es
        mov     [es:bp+BX_],cx
        mov     [es:bp+ES_],dx
        jmp     good
vector: xor     di,di                   ; es:di = vector al
        mov     es,di
        mov     di,ax
        and     di,0FFh
        shl     di,2
        ret
version:
        xor     ax,ax                   ; 0.0: TEST.COM says "none"
        jmp     good
resize: mov     ax,[es:bp+ES_]          ; es = the program, bx = the paragraphs it keeps
        add     ax,bx
        mov     [free_seg],ax
        jmp     good

; ---------------------------------------------------------------- starting and ending programs

start:  or      al,al
        jne     bad_call
        push    es
        push    bp
        mov     es,[es:bp+DS_]
        mov     si,dx
        call    parse
        call    execute                 ; comes back only if it did not start
        pop     bp
        pop     es
        stc
        ret
bad_call:
        mov     ax,1
        stc
        ret

; Start the program "name". ax = the error if that fails.
execute:
        call    read_meta
        jc      .disk
        call    find
        mov     ax,2
        jc      .end
        mov     ax,[di+28]              ; its size; all are smaller than 64 KB
        mov     cl,4
        shr     ax,cl
        add     ax,[free_seg]
        add     ax,10h+80h              ; the prefix, and 2 KB at least for its stack
        mov     bx,ax
        int     12h
        mov     cl,6
        shl     ax,cl
        mov     [top],ax
        cmp     bx,ax
        mov     ax,8
        ja      .end
        mov     ax,[di+28]
        add     ax,511
        rcr     ax,1
        mov     al,ah
        xor     ah,ah
        mov     cx,ax                   ; its sectors
        mov     si,[di+26]              ; its first cluster
        mov     ax,[free_seg]
        add     ax,10h
        mov     es,ax
.piece: jcxz    .loaded
        mov     dx,si                   ; how many clusters follow each other on the disk?
        xor     di,di
.more:  add     di,2
        mov     ax,si
        call    next_cluster
        inc     si
        cmp     ax,si
        je      .more
        xchg    ax,si                   ; si = where it goes on
        cmp     di,cx
        jbe     .size
        mov     di,cx
.size:  sub     cx,di
        push    cx
        mov     cx,di
        mov     ax,dx
        call    sector
        xor     bx,bx
        mov     dl,2
        call    disk
        pop     cx
        jc      .disk
        shl     di,5
        mov     ax,es
        add     ax,di
        mov     es,ax
        jmp     .piece
.disk:  mov     ax,5
.end:   ret

.loaded:
        cli
        cmp     word [parent],0         ; the first program has none
        jne     .run
        mov     ax,[entry]
        or      ax,ax
        jz      .first
        mov     ax,[user]
        mov     [parent_sp],ax
        mov     ax,[user+2]
        mov     [parent],ax
.first: mov     byte [entry],1
.run:   mov     ax,[free_seg]
        mov     es,ax
        xor     di,di                   ; the prefix: INT 20h, end of memory, no command line
        mov     cx,80h
        push    ax
        xor     ax,ax
        rep     stosw
        pop     ax
        mov     word [es:0],20CDh
        mov     dx,[top]
        mov     [es:2],dx
        mov     byte [es:81h],13
        sub     dx,ax
        mov     cx,0FFFEh               ; its stack: 64 KB, or what there is
        cmp     dx,1000h
        jae     .stack
        shl     dx,4
        mov     cx,dx
        dec     cx
        dec     cx
.stack: mov     ss,ax
        mov     sp,cx
        mov     ds,ax
        push    byte 0                  ; a plain ret finds INT 20h
        push    ax
        push    word 100h
        xor     ax,ax
        sti
        retf

terminate:
        mov     ax,[parent]
        or      ax,ax
        jz      .last
        mov     word [parent],0
        mov     [user+2],ax
        mov     ax,[parent_sp]
        mov     [user],ax
        les     bp,[user]
        and     byte [es:bp+FLAGS_],0FEh        ; it started well
        jmp     back
.last:  mov     sp,stack_end
        mov     si,end_text
        jmp     over.show

; ---------------------------------------------------------------- the file

open:   call    get_name
        call    read_meta
        jc      denied
        call    find
        mov     ax,2
        jc      .end
        mov     [entry_at],di
        mov     si,[di+26]              ; its last cluster
        mov     [last],si
        or      si,si
        jz      .good
.next:  mov     ax,si
        mov     [last],si
        call    next_cluster
        mov     si,ax
        cmp     ax,CLUSTERS+2
        jb      .next
.good:  mov     ax,5                    ; the file number
        clc
.end:   ret
denied: mov     ax,5
        stc
        ret

create: call    get_name
        call    read_meta
        jc      denied
        mov     di,meta+ROOT
        mov     cx,ENTRIES
.next:  cmp     byte [di],0
        je      .free
        cmp     byte [di],0E5h
        je      .free
        add     di,32
        loop    .next
        jmp     denied
.free:  mov     [entry_at],di
        push    es
        push    ds
        pop     es
        mov     si,name
        mov     cx,11
        rep     movsb
        mov     al,20h
        stosb
        mov     cx,10
        xor     ax,ax
        rep     stosw
        mov     word [di-8],21h         ; 1 January 1980: we do not know the date
        pop     es
        mov     [last],ax
        call    write_entry
        jc      denied
        mov     ax,5
        ret

; Write cx bytes from ds:dx of the caller to the end of the file. ax = how many fitted.
write:  mov     [wanted],cx
        mov     [from],dx
        mov     word [done],0
.next:  mov     cx,[wanted]
        sub     cx,[done]
        jnz     .some
        jmp     .end
.some:  mov     di,[entry_at]
        mov     ax,[di+28]
        test    ax,1023
        jnz     .inside
        call    another                 ; the next cluster
        jnc     .new
        jmp     .end                    ; the disk is full
.new:   mov     di,[entry_at]
        mov     ax,[di+28]
.inside:
        mov     si,ax
        and     si,511                  ; where in the sector
        mov     al,ah
        shr     al,1
        and     ax,1                    ; which sector of the cluster
        push    ax
        mov     ax,[last]
        call    sector
        pop     bx
        add     ax,bx
        mov     [where],ax
        push    es
        push    ds
        pop     es
        mov     bx,data
        push    cx
        mov     cx,1
        mov     dl,2
        or      si,si
        jz      .read                   ; a new sector: nothing to keep
        call    disk
.read:  pop     cx
        pop     es
        jc      .denied
        mov     ax,512
        sub     ax,si
        cmp     cx,ax
        jbe     .copy
        mov     cx,ax
.copy:  push    cx
        lea     di,[si+data]
        mov     si,[from]
        add     si,[done]
        push    ds
        push    es
        mov     ds,[es:bp+DS_]
        push    cs
        pop     es
        rep     movsb
        pop     es
        pop     ds
        push    es
        push    ds
        pop     es
        mov     ax,[where]
        mov     bx,data
        mov     cx,1
        mov     dl,3
        call    disk
        pop     es
        pop     cx
        jc      .denied
        mov     di,[entry_at]
        add     [di+28],cx
        adc     word [di+30],0
        add     [done],cx
        jmp     .next
.end:   push    es                      ; the data is there: now both FATs and the directory
        push    ds
        pop     es
        mov     ax,1
        mov     bx,meta
        mov     cx,2
        mov     dl,3
        call    disk
        jc      .bad
        mov     ax,3
        mov     bx,meta
        mov     cx,2
        mov     dl,3
        call    disk
.bad:   pop     es
        jc      .denied
        call    write_entry
        jc      .denied
        mov     ax,[done]
        ret
.denied:
        jmp     denied

; Give the file another cluster. Carry = none left.
another:
        mov     si,2
.next:  mov     ax,si
        call    next_cluster
        or      ax,ax
        jz      .free
        inc     si
        cmp     si,CLUSTERS+2
        jb      .next
        stc
        ret
.free:  mov     ax,si
        mov     dx,0FFFh
        call    set_cluster
        mov     ax,[last]
        mov     [last],si
        mov     dx,si
        or      ax,ax
        jnz     set_cluster
        mov     di,[entry_at]
        mov     [di+26],si
        ret

; ---------------------------------------------------------------- names, FAT and sectors

get_name:
        push    es
        mov     es,[es:bp+DS_]
        mov     si,dx
        call    parse
        pop     es
        ret

; The name at es:si, such as TEST.COM, as the directory has it.
parse:  push    es
        push    ds
        pop     es
        mov     di,name
        mov     cx,11
        mov     al,' '
        rep     stosb
        pop     es
        mov     di,name
.next:  mov     al,[es:si]
        inc     si
        or      al,al
        jz      .end
        cmp     al,'.'
        je      .dot
        cmp     di,name+11
        jae     .next
        mov     [di],al
        inc     di
        jmp     .next
.dot:   mov     di,name+8
        jmp     .next
.end:   ret

; di = the directory entry of "name". Carry = not there.
find:   push    es
        push    ds
        pop     es
        mov     di,meta+ROOT
        mov     dx,ENTRIES
.next:  push    di
        mov     si,name
        mov     cx,11
        repe    cmpsb
        pop     di
        je      .end                    ; and no carry
        add     di,32
        dec     dx
        jnz     .next
        stc
.end:   pop     es
        ret

; ax = what the FAT says about cluster ax
next_cluster:
        push    bx
        mov     bx,ax
        shr     bx,1
        pushf
        add     bx,ax
        mov     ax,[meta+bx]
        popf
        jnc     .even
        shr     ax,4
.even:  and     ah,0Fh
        pop     bx
        ret
; dx = the new value for cluster ax, in both FATs
set_cluster:
        push    cx
        mov     bx,ax
        shr     bx,1
        pushf
        add     bx,ax
        mov     cx,0F000h
        popf
        jnc     .even
        shl     dx,4
        mov     cx,000Fh
.even:  and     [meta+bx],cx
        or      [meta+bx],dx
        and     [meta+1024+bx],cx
        or      [meta+1024+bx],dx
        pop     cx
        clc
        ret
; ax = the first sector of cluster ax
sector: dec     ax
        dec     ax
        shl     ax,1
        add     ax,FIRST
        ret

read_meta:                              ; every time: somebody may have changed the disk
        push    es
        push    ds
        pop     es
        mov     ax,1
        mov     bx,meta
        mov     cx,META
        mov     dl,2
        call    disk
        pop     es
        ret
write_entry:                            ; the sector of the directory with our file
        push    es
        push    ds
        pop     es
        mov     bx,[entry_at]
        sub     bx,meta
        mov     al,bh
        shr     al,1
        cbw
        and     bx,0FE00h
        add     bx,meta
        inc     ax
        mov     cx,1
        mov     dl,3
        call    disk
        pop     es
        ret

; Read (dl=2) or write (dl=3) cx sectors from sector ax on, at es:bx. Carry = it did not work.
disk:   pusha
        mov     [action],dl
        mov     si,ax
        mov     di,cx
.next:  or      di,di
        jz      .end                    ; and no carry
        mov     bp,4                    ; tries
.try:   mov     ax,si
        mov     cl,9
        div     cl                      ; al = track, ah = sector
        mov     dl,9                    ; the rest of the track, or less
        sub     dl,ah
        mov     cl,ah
        inc     cx
        mov     dh,al
        and     dh,1
        shr     al,1
        mov     ch,al
        mov     al,dl
        xor     ah,ah
        cmp     ax,di
        jbe     .count
        mov     ax,di
.count: mov     [count],ax
        mov     ah,[action]
        mov     dl,0
        push    si
        push    di
        push    bp
        push    bx
        int     13h
        pop     bx
        pop     bp
        pop     di
        pop     si
        jnc     .good
        mov     ah,0
        int     13h
        dec     bp
        jnz     .try
        stc
        jmp     short .end
.good:  mov     ax,[count]
        add     si,ax
        sub     di,ax
        shl     ax,9
        add     bx,ax
        jmp     .next
.end:   popa
        ret

first_name db   'TEST.COM',0
no_text db      13,10,'TEST.COM does not start. Is the test disk in drive A?',13,10
        db      'Any key: try again',13,10,0
end_text db     13,10,'You can take the disk out and switch off now. Any key: start from drive A',13,10,0
        align   2,db 0
system_end:

; ---------------------------------------------------------------- memory after the program

VARS    equ     0A00h                   ; the program has to end before this
        times   VARS-(system_end-system) db 0   ; an error here: the program is too long
user    equ     VARS                    ; far pointer to the registers of the caller
parent_sp equ   VARS+4
parent  equ     VARS+6                  ; segment of the stack of the program that started this one, or 0
entry   equ     VARS+8                  ; not 0: the first program is running
free_seg equ    VARS+10                 ; where the next program goes
top     equ     VARS+12
entry_at equ    VARS+14                 ; of the open file, in meta
last    equ     VARS+16                 ; its last cluster
wanted  equ     VARS+18
from    equ     VARS+20
done    equ     VARS+22
where   equ     VARS+24
count   equ     VARS+26
action  equ     VARS+28
name    equ     VARS+30                 ; 11 bytes
old_table equ   VARS+42                 ; far pointer
table   equ     VARS+46                 ; 11 bytes for the disk controller
data    equ     VARS+58                 ; one sector
meta    equ     data+512
stack_end equ   meta+META*512+1024
memory_end equ  stack_end
