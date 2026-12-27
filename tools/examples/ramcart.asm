; Copy a cartridge file into a RAM cartridge. ramcart.py writes this program ready to run.
; Build:  yasm -f bin ramcart.asm -o ramcart.com      (nasm works too)
;
; The cartridge connector has no signal for "only this byte": writing one byte also changes the
; one next to it. So everything here goes to the cartridge as whole words, at even addresses.

        cpu     186
        org     100h

start:  cld
        mov     sp,stack_end    ; the file goes right behind this program
        call    arguments
        cmp     byte [slot],0
        je      .one
        mov     byte [slot_number],'2'
        mov     word [cart],0C000h
.one:   cmp     byte [erase],0
        jne     .erase

        call    load            ; the file is all right before anything is changed
        call    find_memory
        mov     dx,replace_text
        call    ask
        call    slow
        call    copy
        call    compare
        mov     dx,done_text
        jmp     .end

.erase: mov     word [size],8   ; is it there, and can it be written?
        call    find_memory
        mov     dx,erase_text
        call    ask
        call    slow
        mov     es,[cart]
        mov     word [es:0],0   ; without its first letters the BIOS ignores it
        cmp     word [es:0],0
        mov     dx,compare_text
        jne     fail
        mov     dx,erased_text
.end:   call    say
        mov     ax,4C00h
        int     21h

fail:   push    dx
        mov     dx,error_text
        call    say
        pop     dx
        call    say
        mov     ax,4C01h
        int     21h

; Explain the use, and stop.
usage:  mov     dx,usage_text
        call    say
        mov     ax,4C01h
        int     21h

; Read the command line: a file name or /E, then perhaps the slot, 1 or 2.
arguments:
        mov     si,81h
        call    .skip
        cmp     al,13
        je      usage
        cmp     al,'/'
        jne     .name
        inc     si
        lodsb
        and     al,0DFh
        cmp     al,'E'
        jne     usage
        inc     byte [erase]
        jmp     .slot
.name:  mov     di,name
.copy:  lodsb
        cmp     al,' '
        jbe     .ended
        stosb
        jmp     .copy
.ended: dec     si
        mov     byte [di],0
.slot:  call    .skip
        cmp     al,13
        je      .done
        sub     al,'1'
        cmp     al,1
        ja      usage
        mov     [slot],al
        inc     si
        call    .skip
        cmp     al,13
        jne     usage
.done:  ret
.skip:  lodsb                   ; to the next character that is not a space
        cmp     al,' '
        je      .skip
        cmp     al,9
        je      .skip
        dec     si
        ret

; Read the file behind this program and check that the BIOS would start it.
load:   mov     ax,cs
        add     ax,(program_end-start+100h+15)>>4
        mov     [file],ax
        mov     bx,[2]          ; end of memory, in paragraphs
        sub     bx,ax
        mov     dx,memory_text
        jbe     .stop
        cmp     bx,1000h
        jae     .open
.stop:  jmp     fail
.open:
        mov     dx,name
        mov     ax,3D00h
        int     21h
        mov     dx,open_text
        jc      .stop
        mov     bx,ax
        mov     ds,[cs:file]
        xor     dx,dx
        mov     cx,8000h        ; 64 KB in two halves
        mov     [0],cx          ; an empty file must not find an old one here
        mov     ah,3Fh
        int     21h
        jc      .bad
        mov     si,ax           ; bytes read
        cmp     ax,8000h
        jne     .read
        mov     dx,8000h
        mov     cx,8000h
        mov     ah,3Fh
        int     21h
        jc      .bad
        add     si,ax           ; 0 stands for 64 KB
        jnz     .read
        push    cs              ; is there more?
        pop     ds
        mov     dx,byte_read
        mov     cx,1
        mov     ah,3Fh
        int     21h
        jc      .bad
        test    ax,ax
        mov     dx,big_text
        jnz     .stop
.read:  push    cs
        pop     ds
        mov     ah,3Eh
        int     21h
        mov     es,[file]
        mov     dx,kind_text
        cmp     word [es:0],'AD'
        jne     .fail
        mov     ax,[es:2]       ; the BIOS wants bits 0 and 4
        and     al,11h
        cmp     al,11h
        jne     .fail
        mov     al,[es:4]       ; size in 4 KB units, and it must be the size of the file
        and     al,3Fh
        jz      .fail
        cmp     al,16
        ja      .fail
        mov     ah,0
        shl     ax,11           ; in words; 64 KB is 8000h
        mov     [size],ax
        shl     ax,1
        mov     dx,sum_text
        cmp     ax,si
        jne     .fail
        mov     cx,[size]
        xor     si,si
        xor     bx,bx
.add:   add     bx,[es:si]
        inc     si
        inc     si
        loop    .add
        test    bx,bx
        jnz     .fail
        ret
.bad:   push    cs
        pop     ds
        mov     dx,read_text
.fail:  jmp     fail

; Is there writable memory in the slot, and enough of it? Everything is put back.
find_memory:
        mov     al,[slot]
        mov     ah,14h          ; ROM/RAM Cart Status: sets the wait state
        int     0EEh
        mov     es,[cart]
        xor     di,di
        call    .word
        mov     dx,none_text
        jne     .fail
        mov     cx,[size]       ; every 2 KB
        dec     cx
        shr     cx,10
        jcxz    .end
.next:  add     di,800h
        call    .word
        mov     dx,small_text
        jne     .fail
        loop    .next
        mov     di,800h         ; a smaller memory shows up several times
.fold:  mov     ax,[es:0]
        mov     bx,[es:di]
        mov     word [es:0],1234h
        mov     word [es:di],0EDCBh
        cmp     word [es:0],1234h
        mov     [es:di],bx
        mov     [es:0],ax
        mov     dx,small_text
        jne     .fail
        shl     di,1
        jz      .end
        mov     ax,di
        shr     ax,1
        cmp     ax,[size]
        jb      .fold
.end:   ret
.fail:  jmp     fail
; Zero flag: the word at es:di can be written.
.word:  mov     ax,[es:di]
        mov     bx,1248h
        call    .try
        jne     .put
        mov     bx,0EDB7h
        call    .try
.put:   mov     [es:di],ax      ; leaves the flags alone
        ret
.try:   mov     [es:di],bx
        mov     dx,[2]          ; something else on the lines in between
        cmp     [es:di],bx
        ret

; Turn on the wait state, in case the memory is slow. Formatting it is the BIOS's way to do that.
slow:   mov     al,[slot]
        mov     ah,15h          ; RAM Cart Format
        mov     cx,0022h        ; RAM, one wait state, no files
        mov     si,1
        int     0EEh
        ret

; The first word comes last, so that half a program never starts.
copy:   mov     es,[cart]
        mov     word [es:0],0
        mov     di,2
        mov     si,di
        mov     cx,[size]
        dec     cx
        mov     ds,[file]
        rep     movsw
        mov     ax,[0]
        mov     [es:0],ax
        push    cs
        pop     ds
        ret

compare:
        mov     al,[slot]
        mov     ah,14h          ; now with the wait state that the program asks for
        int     0EEh
        mov     es,[cart]
        xor     si,si
        xor     di,di
        mov     cx,[size]
        mov     ds,[file]
        repe    cmpsw
        push    cs
        pop     ds
        je      .end
        mov     word [es:0],0   ; do not let it start
        mov     dx,compare_text
        jmp     fail
.end:   ret

; Print the question at dx and stop unless the answer is Y.
ask:    call    say
        mov     ax,0C01h        ; empty the keyboard buffer, then read a key and show it
        int     21h
        and     al,0DFh
        push    ax
        mov     dx,line_text
        call    say
        pop     ax
        cmp     al,'Y'
        mov     dx,nothing_text
        jne     .stop
        ret
.stop:  call    say
        mov     ax,4C01h
        int     21h

say:    mov     ah,9
        int     21h
        ret

usage_text:     db "RAMCART file.bin [slot]  put a cartridge file into a RAM cartridge",13,10
                db "RAMCART /E [slot]        make the RAM cartridge stop starting",13,10
                db "The slot is 1 (left) or 2 (right).",13,10,"$"
replace_text:   db "This replaces everything in the RAM cartridge. Go on (Y/N)? $"
erase_text:     db "What is in the RAM cartridge will be lost. Go on (Y/N)? $"
nothing_text:   db "Nothing was changed.",13,10,"$"
done_text:      db "Copied and compared. It starts when you press ALT-RESET.",13,10,"$"
erased_text:    db "Done. It does not start any more.",13,10,"$"
line_text:      db 13,10,"$"
error_text:     db "RAMCART: $"
memory_text:    db "not enough memory. This needs about 128 KB.",13,10,"$"
open_text:      db "cannot find that file.",13,10,"$"
read_text:      db "cannot read the file.",13,10,"$"
big_text:       db "the file is bigger than 64 KB.",13,10,"$"
kind_text:      db "this is not a cartridge program. Make one with makecart.py.",13,10,"$"
sum_text:       db "the file is damaged: wrong size or checksum.",13,10,"$"
none_text:      db "no memory that can be written in slot "
slot_number:    db "1.",13,10,"$"
small_text:     db "the RAM cartridge is too small for this file.",13,10,"$"
compare_text:   db "the cartridge does not hold what was written to it.",13,10,"$"

cart:           dw 8000h
slot:           db 0
erase:          db 0

        section .bss
file:           resw 1
size:           resw 1                  ; in words
byte_read:      resb 1
name:           resb 128
                resb 256
stack_end:
program_end:
