; File transfer over the RS-232 module, the Mindset's end. transfer.py is the other end and gives
; the orders; this program only carries them out.
; Build:  yasm -f bin transfer.asm -o transfer.com      (nasm works too)
;
; Usage:  TRANSFER [baud rate] [port]      9600 and COM1 if not given; Esc ends it
;
; A request:  A5 (for 15 ms) 5A, number, command, length (2 bytes), data, CRC-16 (2 bytes)
; An answer:  A5 A5 5A, the same number, 0 or an error, length, data, CRC-16
; Numbers are low byte first. The CRC (polynomial 1021h, start 0) covers number to data.
; A request with the number of the one before gets the same answer again, so nothing is done twice.

        cpu     186
        org     100h

BLOCK       equ 1024
EXISTS      equ 80                      ; DOS's number for "file exists"
DISK_FAIL   equ 0FDh
DISK_FULL   equ 0FEh
DAMAGED     equ 0FFh
KEY_ESC     equ 27

start:  cld
        mov     sp,stack_end
        call    arguments
        jnc     .good
        mov     dx,usage_text
        jmp     fail
.good:  mov     ax,2523h                ; ignore Ctrl+C
        mov     dx,ignore
        int     21h
        mov     ax,2524h                ; and take over disk errors
        mov     dx,disk_error
        int     21h
        mov     dx,dta
        mov     ah,1Ah
        int     21h
        call    crc_setup
        call    open_port
        mov     dx,port_text
        jnc     .ready
        jmp     fail
.ready: mov     dx,ready_text
        call    print

wait_request:
        call    receive
        jc      .damaged
        cmp     byte [escape],0
        jne     quit
        mov     al,[request]
        mov     ah,[request+1]
        cmp     ah,'H'                  ; a new start
        je      .new
        cmp     al,[answer]             ; the same again: the answer got lost
        je      .again
.new:   mov     [answer],al
        mov     bx,commands
.find:  cmp     byte [bx],0
        je      .unknown
        cmp     [bx],ah
        je      .found
        add     bx,3
        jmp     .find
.unknown:
        mov     al,1
        xor     cx,cx
        jmp     short .send
.found: call    word [bx+1]             ; gives al = result, cx = bytes in answer_data
.send:  mov     [answer+1],al
        mov     [answer+2],cx
        mov     si,answer
        add     cx,4
        call    crc
        mov     [si],ax                 ; si is after the data
.again: mov     si,answer_sync
        mov     cx,[answer+2]
        add     cx,3+4+2
        call    send
        cmp     byte [ending],0
        je      wait_request
        jmp     short quit
.damaged:
        mov     si,damaged_answer
        mov     cx,damaged_end-damaged_answer
        call    send
        jmp     wait_request

quit:   call    close_file
        call    close_port
        mov     dx,bye_text
        call    print
        mov     ax,4C00h
        int     21h

fail:   call    print
        mov     ax,4C01h
        int     21h

commands:
        db      'H'
        dw      hello
        db      'F'
        dw      first
        db      'G'
        dw      folders
        db      'N'
        dw      next
        db      'O'
        dw      open
        db      'R'
        dw      read
        db      'C'
        dw      create
        db      'W'
        dw      write
        db      'E'
        dw      end_file
        db      'D'
        dw      discard
        db      'X'
        dw      delete
        db      'Q'
        dw      end_program
        db      0

; ---------------------------------------------------------------- the commands
; Each gives al = 0 or an error, cx = number of bytes in answer_data.

hello:  call    close_file
        mov     byte [answer_data],1    ; version of these rules
        mov     ah,19h                  ; current drive
        int     21h
        add     al,'A'
        mov     [answer_data+1],al
        mov     ah,30h                  ; DOS version
        int     21h
        mov     [answer_data+2],ax
        mov     cx,4
        xor     al,al
        ret

; List files. first: data = name or wildcards. The answer has 22 bytes for each file, as DOS gives
; them: attribute, time, date, size (4), name (13). No bytes: that was all. folders: the same, with
; folders among the files.
folders:
        mov     cx,11h                  ; plain and read-only files, and folders
        jmp     short start_search
first:  mov     cx,1                    ; only files
start_search:
        mov     dx,request_data
        mov     ah,4Eh
        mov     di,answer_data
        jmp     short search
next:   mov     di,answer_data
again:  mov     ah,4Fh
search: int     21h
        jc      .end
        mov     si,dta+21
        mov     cx,22
        rep     movsb
        cmp     di,answer_data+BLOCK-22
        jbe     again
        jmp     short .full
.end:   cmp     al,DISK_FAIL
        je      nothing
        cmp     al,3                    ; no such folder
        je      nothing
.full:  mov     cx,di
        sub     cx,answer_data
        xor     al,al
        ret

; Open a file to send. The answer: time, date, size.
open:   call    close_file
        mov     dx,sending_text
        call    print_name
        mov     dx,request_data
        mov     ax,3D00h
        int     21h
        jc      nothing
        mov     [handle],ax
        mov     bx,ax
        mov     ax,5700h
        int     21h
        jc      nothing
        mov     [answer_data],cx
        mov     [answer_data+2],dx
        xor     cx,cx
        xor     dx,dx
        mov     ax,4202h                ; the end is the size
        int     21h
        jc      nothing
        mov     [answer_data+4],ax
        mov     [answer_data+6],dx
        xor     cx,cx
        xor     dx,dx
        mov     ax,4200h
        int     21h
        jc      nothing
        mov     cx,8
        xor     al,al
        ret

nothing:
        xor     cx,cx
        ret

; The next bytes of the file. None: that was all.
read:   mov     bx,[handle]
        mov     cx,BLOCK
        mov     dx,answer_data
        mov     ah,3Fh
        int     21h
        jc      nothing
        mov     cx,ax
        xor     al,al
        ret

; Make a file. Data: 1 to replace an old one or 0, then the name.
create: call    close_file
        mov     si,request_data+1
        mov     di,file_name
        mov     cx,80
        rep     movsb
        mov     byte [di-1],0
        cmp     byte [request_data],0
        jne     .make
        mov     dx,file_name
        mov     ax,3D00h
        int     21h
        jc      .none
        mov     bx,ax
        mov     ah,3Eh
        int     21h
        mov     al,EXISTS
        jmp     nothing
.none:  cmp     al,2                    ; anything but "not found" is a problem
        je      .make
        jmp     nothing
.make:  mov     dx,receiving_text
        mov     si,file_name
        call    print_text
        mov     dx,file_name
        xor     cx,cx
        mov     ah,3Ch
        int     21h
        jc      failed
        mov     [handle],ax
        mov     byte [writing],1
        xor     al,al
        jmp     nothing

write:  mov     bx,[handle]
        mov     cx,[request+2]
        mov     dx,request_data
        mov     ah,40h
        int     21h
        jnc     written
failed: jmp     nothing
written:
        cmp     ax,[request+2]
        mov     al,DISK_FULL
        jne     failed
        xor     al,al
        jmp     nothing

; Close the file. After writing, the data is its time and date.
end_file:
        mov     bx,[handle]
        cmp     byte [writing],0
        je      .close
        mov     cx,[request_data]
        mov     dx,[request_data+2]
        mov     ax,5701h
        int     21h
        mov     byte [writing],0
.close: mov     ah,3Eh
        int     21h
        mov     word [handle],-1
        jc      failed
        xor     al,al
        jmp     nothing

; Give up on the file that is being written, and delete it.
discard:
        call    close_file
        xor     al,al
        jmp     nothing

; Delete the file with this name.
delete: call    close_file
        mov     dx,deleting_text
        call    print_name
        mov     dx,request_data
        mov     ah,41h
        int     21h
        jc      failed
        xor     al,al
        jmp     nothing

end_program:
        mov     byte [ending],1
        xor     al,al
        jmp     nothing

; Close what is open. Delete it if it was not finished.
close_file:
        mov     bx,[handle]
        cmp     bx,-1
        je      .done
        mov     ah,3Eh
        int     21h
        mov     word [handle],-1
        cmp     byte [writing],0
        je      .done
        mov     byte [writing],0
        mov     dx,file_name
        mov     ah,41h
        int     21h
.done:  ret

; DOS calls this when a disk does not work. DOS 2 can only ask, ignore or end the program, so
; go straight back to the program instead, as if the DOS call had failed.
disk_error:
        add     sp,6                    ; the way back into DOS
        pop     ax
        pop     bx
        pop     cx
        pop     dx
        pop     si
        pop     di
        pop     bp
        pop     ds
        pop     es
        push    bp
        mov     bp,sp
        or      byte [bp+6],1           ; carry
        pop     bp
        mov     ah,54h                  ; any call above 0Ch puts DOS in order again
        int     21h
        mov     ax,DISK_FAIL
ignore: iret

; ---------------------------------------------------------------- the serial port

DATA    equ     0                       ; the 8250's registers, two apart
IER     equ     2
LCR     equ     6
MCR     equ     8
LSR     equ     10

; Carry set if there is no such port.
open_port:
        push    ds
        mov     bx,[port_number]
        shl     bx,1
        push    byte 40h
        pop     ds
        mov     dx,[bx]
        pop     ds
        cmp     dx,1
        jb      .end
        mov     [port],dx
        push    dx
        mov     dx,[port_number]
        mov     ax,00E3h                ; let the BIOS set up its side: 9600 baud, 8N1
        int     14h
        pop     dx
        add     dx,LCR
        mov     al,83h                  ; then our own baud rate
        out     dx,al
        mov     dx,[port]
        mov     ax,[divisor]
        out     dx,al
        inc     dx
        inc     dx
        mov     al,ah
        out     dx,al
        add     dx,LCR-IER
        mov     al,3
        out     dx,al
        mov     dx,[port]
        add     dx,IER
        in      al,dx
        mov     [old_ier],al
        xor     al,al                   ; no interrupts: this program asks the chip itself
        out     dx,al
        add     dx,MCR-IER
        mov     al,3                    ; "ready"
        out     dx,al
        clc
.end:   ret

close_port:
        mov     dx,[port]
        add     dx,LSR                  ; let the last byte go out
        xor     cx,cx
.wait:  in      al,dx
        test    al,40h
        loopz   .wait
        mov     dx,[port]
        add     dx,IER
        mov     al,[old_ier]
        out     dx,al
        mov     dx,[port_number]
        mov     ax,00E3h
        int     14h
        ret

; Send cx bytes from si.
send:   mov     bx,[port]
.next:  lea     dx,[bx+LSR]
.wait:  in      al,dx
        test    al,20h
        jz      .wait
        lodsb
        mov     dx,bx
        out     dx,al
        loop    .next
        ret

; Get a request. Carry set: it was damaged. [escape] is set if somebody pressed Esc.
receive:
        mov     bx,[port]
.idle:  lea     dx,[bx+LSR]
        mov     cx,200
.look:  in      al,dx
        test    al,1
        jnz     .starts
        loop    .look
        push    byte 40h                ; a key? Asking INT 16h takes so long that bytes get lost
        pop     es
        mov     ax,[es:1Ah]
        cmp     ax,[es:1Ch]
        push    ds
        pop     es
        je      .idle
        xor     ah,ah
        int     16h
        cmp     al,KEY_ESC
        jne     .idle
        mov     byte [escape],1
        clc
        ret
.starts:
        mov     dx,0FF28h               ; 80186 interrupt mask: hold the screen interrupts, because
        in      ax,dx                   ; in text modes the BIOS spends milliseconds in them, and
        push    ax                      ; the keyboard. Above 19200 baud hold all but memory refresh
        or      al,0E0h
        cmp     word [divisor],5
        jae     .calm
        or      al,0F9h
.calm:  out     dx,ax
        mov     byte [bad],0
        lea     dx,[bx+LSR]
.sync:  call    get                     ; skip to 5A after A5
        jc      .late
        cmp     al,0A5h
        jne     .sync
.mark:  call    get
        jc      .late
        cmp     al,0A5h
        je      .mark
        cmp     al,5Ah
        jne     .sync
        mov     byte [bad],0            ; errors before this do not matter
        mov     di,request
        mov     cx,4
        call    get_many
        jc      .late
        mov     cx,[request+2]
        cmp     cx,BLOCK
        ja      .late
        inc     cx
        inc     cx
        call    get_many
        jc      .late
        call    .unmask
        cmp     byte [bad],0
        jne     .wrong
        mov     si,request
        mov     cx,[request+2]
        add     cx,4
        call    crc
        cmp     ax,[si]
        jne     .wrong
        mov     byte [si],0             ; ends a name
        clc
        ret
.late:  call    .unmask
.wrong: mov     cx,10                   ; wait for silence before complaining
.quiet: call    get
        jnc     .wrong
        stc
        ret
.unmask:
        pop     si                      ; the return address
        pop     ax
        push    dx
        mov     dx,0FF28h
        out     dx,ax
        pop     dx
        jmp     si

; al = the next byte. Carry set: none came for a quarter of a second.
get:    push    cx
        xor     cx,cx
.wait:  in      al,dx
        test    al,1
        jnz     .here
        loop    .wait
        pop     cx
        stc
        ret
.here:  and     al,1Eh                  ; lost or damaged on the way
        or      [bad],al
        sub     dx,LSR
        in      al,dx
        add     dx,LSR
        pop     cx
        clc
        ret

; cx bytes to di. This has to keep up with the line.
get_many:
        xor     si,si
.wait:  in      al,dx
        test    al,1
        jnz     .here
        dec     si
        jnz     .wait
        stc
        ret
.here:  mov     ah,al
        sub     dx,LSR
        in      al,dx
        add     dx,LSR
        stosb
        and     ah,1Eh
        or      [bad],ah
        loop    get_many
        clc
        ret

; ---------------------------------------------------------------- CRC-16

crc_setup:
        mov     di,crc_table
        xor     bx,bx
.byte:  mov     ah,bl
        xor     al,al
        mov     cx,8
.bit:   shl     ax,1
        jnc     .zero
        xor     ax,1021h
.zero:  loop    .bit
        stosw
        inc     bl
        jnz     .byte
        ret

; ax = CRC of cx bytes at si; si moves past them
crc:    xor     dx,dx
.next:  lodsb
        xor     al,dh
        mov     bl,al
        xor     bh,bh
        shl     bx,1
        mov     dh,dl
        xor     dl,dl
        xor     dx,[crc_table+bx]
        loop    .next
        mov     ax,dx
        ret

; ---------------------------------------------------------------- command line and text

; Carry set if it makes no sense.
arguments:
        mov     si,81h
        call    number
        jc      .bad
        test    dx,dx
        jnz     .rate
        test    ax,ax
        jz      .good                   ; nothing given
.rate:  mov     bx,ax                   ; divisor = 93750 / rate, to the nearest whole number
        mov     cx,dx
        mov     dx,1
        mov     ax,93750-65536
        test    cx,cx
        jnz     .fast                   ; over 65535
        cmp     bx,2
        jb      .bad
        mov     cx,bx
        shr     cx,1
        add     ax,cx
        adc     dx,0
        div     bx
        test    ax,ax
        jz      .fast
        mov     [divisor],ax
        jmp     short .port
.fast:  mov     word [divisor],1
.port:  call    number
        jc      .bad
        test    ax,ax
        jz      .good
        dec     ax
        cmp     ax,3
        jae     .bad
        mov     [port_number],ax
.good:  clc
        ret
.bad:   stc
        ret

; dx:ax = the next number, 0 if there is none. Carry set: something else.
number: xor     cx,cx
        xor     di,di
.space: lodsb
        cmp     al,' '
        je      .space
.digit: cmp     al,13
        je      .end
        cmp     al,' '
        je      .done
        sub     al,'0'
        cmp     al,10
        jae     .bad
        xor     ah,ah
        push    ax
        mov     ax,cx
        mov     bx,10
        mul     bx
        mov     cx,ax
        imul    di,di,10
        add     di,dx
        pop     ax
        add     cx,ax
        adc     di,0
        lodsb
        jmp     .digit
.end:   dec     si                      ; stay at the end of the line
.done:  mov     ax,cx
        mov     dx,di
        clc
        ret
.bad:   stc
        ret

; Print the text at dx, the name in the request, and a new line.
print_name:
        mov     si,request_data
print_text:
        call    print
.next:  lodsb
        test    al,al
        jz      .end
        mov     dl,al
        mov     ah,2
        int     21h
        jmp     .next
.end:   mov     dx,line_text
print:  mov     ah,9
        int     21h
        ret

usage_text      db 'Usage: TRANSFER [baud rate] [port 1-3]',13,10
                db 'Without them: 9600 baud, port 1',13,10,'$'
port_text       db 'No RS-232 module found for this port.',13,10,'$'
ready_text      db 'Ready. Now start transfer.py on the',13,10
                db 'other computer. Esc ends.',13,10,'$'
receiving_text  db 'Receiving $'
sending_text    db 'Sending $'
deleting_text   db 'Deleting $'
line_text       db 13,10,'$'
bye_text        db 'Transfer ended.',13,10,'$'

port_number     dw 0
divisor         dw 10
port            dw 0
handle          dw -1
writing         db 0
ending          db 0
escape          db 0
bad             db 0
old_ier         db 0
damaged_answer  db 0A5h,0A5h,5Ah,0,DAMAGED,0,0
                dw 0CF63h               ; its CRC
damaged_end:
answer_sync     db 0A5h,0A5h,5Ah
answer:                                 ; what follows is not part of the file

        absolute answer
                resb 4
answer_data     resb BLOCK
                resb 2
                alignb 2
request         resb 4
request_data    resb BLOCK
                resb 2
file_name       resb 80
dta             resb 43
                alignb 2
crc_table       resw 256
                resb 512
stack_end:
