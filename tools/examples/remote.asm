; Remote debugger, the Mindset's end. debugger.py is the other end and does the thinking; this
; program reads and writes memory, starts a program and stops it again. It never uses the screen
; after its greeting, so the program has it to itself.
; Build:  yasm -f bin remote.asm -o remote.com      (nasm works too)
;
; Usage:  REMOTE [baud rate] [port]      9600 and COM1 if not given; Esc ends it
;
; Requests and answers look like the ones of transfer.asm. When a program stops, a frame with the
; number 0, the result STOPPED and the state comes by itself. Any 03 byte stops a running program:
; the system timer's interrupt looks for one.

        cpu     186
        org     100h

BLOCK       equ 1024
BREAKPOINTS equ 16
SAMPLES     equ 1024                    ; for the profiler, 8 bytes each
DEPTH       equ 48                      ; words of the stack to search for the caller
TIMER_COUNT equ 0FF50h                  ; 80186 timer 0, and its highest count
STOPPED     equ 40h
DAMAGED     equ 0FFh
KEY_ESC     equ 27

BAD_COMMAND equ 1
BAD_BREAK   equ 2                       ; cannot put a breakpoint there
NO_MEMORY   equ 3
IN_DOS      equ 4
NO_PROGRAM  equ 5
HAS_PROGRAM equ 6

start:  cld
        mov     sp,stack_end
        call    arguments
        jnc     .good
        mov     dx,usage_text
        jmp     fail
.good:  mov     bx,(stack_end-start+100h+15)>>4
        mov     ah,4Ah                  ; keep only what this program needs
        int     21h
        mov     ah,34h                  ; where DOS keeps its "busy" flag
        int     21h
        mov     [dos_busy],bx
        mov     [dos_busy+2],es
        push    ds
        pop     es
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
        cmp     al,[last]               ; the same again: the answer got lost
        je      .again
.new:   mov     [last],al
        mov     [answer],al
        mov     bx,commands
.find:  cmp     byte [bx],0
        je      .unknown
        cmp     [bx],ah
        je      .found
        add     bx,3
        jmp     .find
.unknown:
        mov     al,BAD_COMMAND
        xor     cx,cx
        jmp     short .send
.found: mov     si,request_data
        mov     di,answer_data
        call    word [bx+1]             ; gives al = result, cx = bytes in answer_data
.send:  mov     [answer+1],al
        mov     [answer+2],cx
        call    seal
.again: call    send_answer
        xor     bx,bx
        xchg    bx,[then]               ; what to do once the answer is on its way
        test    bx,bx
        jz      wait_request
        call    flush
        jmp     bx
.damaged:
        mov     si,damaged_answer
        mov     cx,damaged_end-damaged_answer
        call    send
        jmp     wait_request

quit:   call    close_port
        mov     dx,bye_text
        call    print
        mov     ax,4C00h
        int     21h

fail:   call    print
        mov     ax,4C01h
        int     21h

; Add the CRC to the answer.
seal:   mov     si,answer
        mov     cx,[answer+2]
        add     cx,4
        call    crc
        mov     [si],ax                 ; si is after the data
        ret

send_answer:
        mov     si,answer_sync
        mov     cx,[answer+2]
        add     cx,3+4+2
        jmp     send

; Wait until the last byte has left.
flush:  mov     dx,[port]
        add     dx,LSR
        xor     cx,cx
.wait:  in      al,dx
        test    al,40h
        loopz   .wait
        ret

; ---------------------------------------------------------------- commands
; si = data of the request, di = answer_data. They return al = result, cx = bytes in the answer.

commands:
        db      'H'
        dw      hello
        db      'S'
        dw      state
        db      'W'
        dw      set_registers
        db      'M'
        dw      read_memory
        db      'P'
        dw      write_memory
        db      'I'
        dw      read_port
        db      'O'
        dw      write_port
        db      'L'
        dw      new_program
        db      'G'
        dw      go
        db      'T'
        dw      profile
        db      'K'
        dw      kill
        db      'Q'
        dw      end_debugger
        db      0

hello:  mov     ax,1<<8 | 'D'           ; "D", version 1
        stosw
        mov     cx,2
        jmp     short good

; Why it stopped, DOS busy, the program's PSP, its size, then the registers.
state:  mov     al,[reason]
        stosb
        les     bx,[dos_busy]
        mov     al,[es:bx]
        push    ds
        pop     es
        stosb
        mov     ax,[psp]
        stosw
        mov     ax,[psp_size]
        stosw
        mov     si,registers
        mov     cx,14
        rep     movsw
        mov     cx,6+28
        jmp     short good

set_registers:
        mov     di,registers
        mov     cx,14
        rep     movsw
nothing:
        xor     cx,cx
good:   xor     al,al
        ret

; Offset, segment, number of bytes.
read_memory:
        mov     cx,[si+4]
        cmp     cx,BLOCK
        ja      bad_command
        mov     bx,cx
        lds     si,[si]
        mov     ax,si                   ; whole words where possible
        or      al,cl
        test    al,1
        jnz     .bytes
        shr     cx,1
        rep     movsw
        jmp     short .done
.bytes: rep     movsb
.done:  push    cs
        pop     ds
        mov     cx,bx
        jmp     good

; Offset, segment, then the bytes. In a RAM cartridge only whole words work.
write_memory:
        mov     cx,[request+2]
        sub     cx,4
        jbe     bad_command
        les     di,[si]
        add     si,4
        mov     ax,di
        or      al,cl
        test    al,1
        jnz     .bytes
        shr     cx,1
        rep     movsw
        jmp     short .done
.bytes: rep     movsb
.done:  push    ds
        pop     es
        jmp     nothing

bad_command:
        mov     al,BAD_COMMAND
        jmp     short error
no_program:
        mov     al,NO_PROGRAM
error:  xor     cx,cx
        ret

; Port, 1 or 2 bytes.
read_port:
        mov     dx,[si]
        cmp     byte [si+2],2
        je      .word
        in      al,dx
        mov     ah,0
        jmp     short .store
.word:  in      ax,dx
.store: stosw
        mov     cx,2
        jmp     good

; Port, 1 or 2 bytes, value.
write_port:
        mov     dx,[si]
        mov     ax,[si+3]
        cmp     byte [si+2],2
        je      .word
        out     dx,al
        jmp     nothing
.word:  out     dx,ax
        jmp     nothing

; Get all free memory and make it a program without contents. debugger.py fills it.
new_program:
        mov     al,HAS_PROGRAM
        cmp     byte [loaded],0
        jne     error
        mov     bx,0FFFFh
        mov     ah,48h
        int     21h                     ; fails, but says how much there is
        cmp     bx,40h
        mov     al,NO_MEMORY
        jb      error
        mov     [psp_size],bx
        mov     ah,48h
        int     21h
        mov     dx,ax
        mov     al,NO_MEMORY
        jc      error
        mov     [psp],dx

        push    ds                      ; keep all interrupt vectors
        xor     si,si
        mov     ds,si
        mov     di,vectors
        mov     cx,512
        cli
        rep     movsw
        pop     ds
        sti
        mov     ax,2522h                ; DOS goes here when the program ends
        mov     dx,ended
        int     21h

        mov     dx,[psp]
        mov     si,dx
        add     si,[psp_size]
        mov     ah,55h                  ; make a PSP whose parent is this program
        int     21h
        mov     bx,[psp]
        mov     ah,50h                  ; and be that program from now on
        int     21h
        mov     ax,[psp]                ; the memory belongs to it: DOS frees it at the end
        dec     ax
        mov     es,ax
        inc     ax
        mov     [es:1],ax

        xor     ax,ax                   ; hook the vectors
        mov     es,ax
        mov     si,hooks
        cli
.hook:  lodsw
        mov     bx,ax
        lodsw
        mov     [es:bx],ax
        mov     [es:bx+2],cs
        cmp     si,hooks_end
        jb      .hook
        push    ds
        pop     es
        sti
        mov     byte [loaded],1
        mov     byte [reason],0
        jmp     nothing

hooks:  dw      0*4,on_divide, 1*4,on_step, 3*4,on_break, 6*4,on_opcode, 8*4,on_timer
hooks_end:

; 1 = one instruction, 0 = run. Then breakpoints, offset and segment each.
go:     cmp     byte [loaded],0
        jne     .loaded
        jmp     no_program
.loaded:
        lodsb
        mov     [stepping],al
        mov     cx,[request+2]
        dec     cx
        shr     cx,2
        mov     al,BAD_COMMAND
        cmp     cx,BREAKPOINTS
        jbe     .fits
        jmp     error
.fits:
        mov     word [break_count],0
        jcxz    .ready
        mov     di,break_list
.next:  lodsw
        mov     bx,ax
        stosw
        lodsw
        stosw
        mov     es,ax
        mov     al,[es:bx]
        mov     byte [es:bx],0CCh       ; INT 3
        mov     dl,[es:bx]
        push    ds
        pop     es
        stosb
        inc     word [break_count]
        cmp     dl,0CCh                 ; ROM?
        jne     .bad
        loop    .next
.ready: mov     word [then],resume
        jmp     nothing
.bad:   call    remove_breaks
        mov     al,BAD_BREAK
        jmp     error

; Take them out in the opposite order, in case two are at the same place.
remove_breaks:
        push    es
        mov     cx,[break_count]
        jcxz    .end
.next:  mov     di,cx
        dec     di
        imul    di,di,5
        mov     al,[break_list+di+4]
        les     di,[break_list+di]
        mov     [es:di],al
        loop    .next
        mov     [break_count],cx
.end:   pop     es
        ret

; Note where the program is, again and again while it runs. Data: timer counts from one time to the
; next (65217 are a second), or 0 to stop that. Gives offset and segment of the notes, how many
; there are, and how many fit.
profile:
        lodsw
        mov     [interval],ax
        mov     cx,[count]
        test    ax,ax
        jz      .tell
        xor     cx,cx
        mov     [count],cx
.tell:  mov     ax,samples
        stosw
        mov     ax,cs
        stosw
        mov     ax,cx
        stosw
        mov     ax,SAMPLES
        stosw
        mov     cx,8
        jmp     good

; End the program as if it had asked DOS for it.
kill:   cmp     byte [loaded],0
        jne     .loaded
        jmp     no_program
.loaded:
        les     bx,[dos_busy]
        mov     al,[es:bx]
        push    ds
        pop     es
        test    al,al
        mov     al,IN_DOS
        jz      .free
        jmp     error
.free:  mov     word [then],.now
        jmp     nothing
.now:   xor     bx,bx                   ; no display interrupt
        mov     es,bx
        mov     ah,0Fh
        int     0EFh
        xor     di,di                   ; all vectors as they were
        mov     si,vectors
        mov     cx,512
        cli
        rep     movsw
        sti
        push    ds
        pop     es
        mov     ax,2522h
        mov     dx,ended
        int     21h
        mov     si,silence              ; no sound, and back to text
        mov     ax,2501h
        mov     bx,0FFFFh
        mov     cx,03FFh
        int     0EEh
        mov     ax,0003h
        int     10h
        mov     byte [killed],1
        mov     ax,4C00h
        int     21h

end_debugger:
        mov     al,HAS_PROGRAM
        cmp     byte [loaded],0
        jne     .error
        mov     word [then],quit
        jmp     nothing
.error: jmp     error

; ---------------------------------------------------------------- running and stopping

resume: cli
        call    fast_timer
        mov     byte [running],1
        mov     ss,[r_ss]
        mov     sp,[r_sp]
        mov     ax,[r_flags]
        and     ah,0FEh
        or      ah,[stepping]           ; 1 = the trap flag
        push    ax
        push    word [r_cs]
        push    word [r_ip]
        mov     ax,[r_ax]
        mov     bx,[r_bx]
        mov     cx,[r_cx]
        mov     dx,[r_dx]
        mov     si,[r_si]
        mov     di,[r_di]
        mov     bp,[r_bp]
        mov     es,[r_es]
        mov     ds,[r_ds]
        iret

%macro  stop_at 2                       ; name, reason
%1:     cmp     byte [cs:running],0     ; not while this program itself works
        je      ignore
        mov     byte [cs:reason],%2
        jmp     stop
%endmacro

        stop_at on_step,   's'
        stop_at on_divide, 'd'
        stop_at on_opcode, 'o'
        stop_at on_break,  'b'
ignore: iret

; The BIOS does its work first. Then: has a byte arrived?
on_timer:
        cmp     word [cs:interval],0
        je      .bios
        call    sample
        jz      .bios
        iret                            ; one of the additional interrupts
.bios:  pushf
        call    far [cs:vectors+8*4]
        cmp     byte [cs:running],0
        je      ignore
        push    ax
        push    dx
        mov     dx,[cs:port]
        add     dx,LSR
        in      al,dx
        test    al,1
        jz      .old
        sub     dx,LSR
        in      al,dx
        cmp     al,3
        jne     .old
        mov     byte [cs:patience],10
.old:   cmp     byte [cs:patience],0
        jne     .want
        jmp     .no
.want:
        dec     byte [cs:patience]      ; inside the BIOS? Better wait until it is done, but
        jz      .now                    ; not longer than half a second
        push    bp
        mov     bp,sp
        cmp     word [bp+8],0F000h      ; cs of the program
        pop     bp
        jae     .no
.now:   pop     dx
        pop     ax
        cli
        mov     byte [cs:reason],'k'

; The stack holds ip, cs and flags of the program.
stop:   mov     byte [cs:running],0
        mov     byte [cs:patience],0
        mov     [cs:r_ds],ds
        push    cs
        pop     ds
        mov     [r_ax],ax
        mov     [r_bx],bx
        mov     [r_cx],cx
        mov     [r_dx],dx
        mov     [r_si],si
        mov     [r_di],di
        mov     [r_bp],bp
        mov     [r_es],es
        pop     word [r_ip]
        pop     word [r_cs]
        pop     ax
        and     ah,0FEh
        mov     [r_flags],ax
        mov     [r_ss],ss
        mov     [r_sp],sp
        mov     ax,cs
        mov     ss,ax
        mov     sp,stack_end
        mov     es,ax
        cld
        call    normal_timer
        call    remove_breaks
        sti

; Tell debugger.py, and wait for its orders.
report: mov     di,answer_data
        call    state
        mov     word [answer],STOPPED<<8
        mov     [answer+2],cx
        call    seal
        call    send_answer
        jmp     wait_request

on_timer.no:
        pop     dx
        pop     ax
        iret

; DOS comes here when the program has ended.
ended:  cli
        mov     byte [cs:running],0
        mov     byte [cs:patience],0
        cld
        mov     ax,cs
        mov     ds,ax
        mov     es,ax
        mov     ss,ax
        mov     sp,stack_end
        call    normal_timer
        call    remove_breaks
        mov     si,hooks                ; give back the vectors
        xor     ax,ax
        mov     es,ax
.next:  lodsw
        mov     bx,ax
        lodsw
        mov     dx,[vectors+bx]
        mov     [es:bx],dx
        mov     dx,[vectors+bx+2]
        mov     [es:bx+2],dx
        cmp     si,hooks_end
        jb      .next
        push    ds
        pop     es
        sti
        mov     ah,4Dh                  ; its result
        int     21h
        mov     [r_ax],ax
        mov     byte [reason],'e'
        cmp     byte [killed],0
        je      .own
        mov     byte [reason],'x'
        mov     byte [killed],0
        mov     dx,ready_text           ; the screen is empty now
        call    print
.own:   mov     byte [loaded],0
        jmp     report

; ---------------------------------------------------------------- profiler

; Timer 0 comes 18.2 times a second. Make it come more often if the profiler wants that. The BIOS
; still gets as many as before. Nothing to do if the program has taken over the timer.
fast_timer:
        cmp     word [interval],0
        je      .end
        mov     dx,TIMER_COUNT+2
        in      ax,dx
        mov     [normal],ax
        mov     [fast],ax
        mov     word [divide],1
        mov     word [left],1
        xor     dx,dx
        mov     es,dx
        mov     cx,cs
        cmp     [es:8*4+2],cx
        push    ds
        pop     es
        jne     .end
        div     word [interval]
        test    ax,ax
        jz      .end
        mov     [divide],ax
        mov     [left],ax
        mov     cx,ax
        mov     ax,[normal]
        xor     dx,dx
        div     cx
        mov     [fast],ax
        jmp     short set_timer
.end:   ret

normal_timer:
        cmp     word [interval],0
        je      .end
        mov     dx,TIMER_COUNT+2
        in      ax,dx
        cmp     ax,[fast]
        jne     .end                    ; the program has set it: leave it alone
        mov     ax,[normal]
        mov     [fast],ax
        jmp     short set_timer
.end:   ret

; ax = the highest count
set_timer:
        push    ax
        xor     ax,ax
        mov     dx,TIMER_COUNT
        out     dx,ax
        pop     ax
        inc     dx
        inc     dx
        out     dx,ax
        ret

; Called by on_timer. Zero flag set: this one is for the BIOS too.
sample: push    bp
        mov     bp,sp                   ; bp+4 = ip, cs and flags of what was interrupted
        push    ax
        push    bx
        push    cx
        push    dx
        push    si
        push    di
        push    ds
        push    es
        push    cs
        pop     ds
        mov     dx,0FF22h               ; 80186 interrupt controller: done with the timer. The
        mov     ax,8                    ; screen's interrupt gets lost if it has to wait
        out     dx,ax
        sti
        cld
        mov     dx,TIMER_COUNT+2
        in      ax,dx
        cmp     ax,[fast]
        je      .ours
        mov     [fast],ax               ; the program has set its own rate
        mov     [normal],ax
        mov     word [divide],1
        mov     word [left],1
.ours:  xor     ax,ax
        mov     es,ax
        mov     ax,cs
        cmp     [es:8*4+2],ax
        je      .hooked
        cmp     word [divide],1
        je      .hooked
        call    normal_timer            ; it has taken over the interrupt, and wants the usual rate
        mov     word [divide],1
        mov     word [left],1
.hooked:
        cmp     byte [running],0
        je      .done
        mov     bx,[count]
        cmp     bx,SAMPLES
        jae     .done
        inc     word [count]
        shl     bx,3
        add     bx,samples
        mov     ax,[bp+4]
        mov     [bx],ax
        mov     ax,[bp+6]
        mov     [bx+2],ax
        mov     word [bx+4],0
        mov     word [bx+6],0
        call    .inside
        jb      .done
        lea     si,[bp+10]              ; in the BIOS or DOS. Who called it? Look for an address in
        mov     cx,DEPTH                ; the program that follows an INT
.next:  mov     ax,[ss:si+2]
        call    .inside
        jae     .no
        mov     es,ax
        mov     di,[ss:si]
        cmp     byte [es:di-2],0CDh
        je      .found
.no:    inc     si
        inc     si
        loop    .next
        les     si,[dos_busy]           ; DOS has its own stack, but notes the one of the program
        cmp     byte [es:si],0
        je      .done
        mov     es,[psp]
        les     si,[es:2Eh]
        mov     ax,[es:si+14h]
        call    .inside
        jae     .done
        mov     di,[es:si+12h]
.found: mov     [bx+4],di
        mov     [bx+6],ax
.done:  dec     word [left]
        jnz     .end
        mov     ax,[divide]
        mov     [left],ax
        xor     ax,ax                   ; zero flag
.end:   pop     es
        pop     ds
        pop     di
        pop     si
        pop     dx
        pop     cx
        pop     bx
        pop     ax
        pop     bp
        ret

; Carry set if segment ax belongs to the program. Keeps ax.
.inside:
        push    ax
        sub     ax,[psp]
        cmp     ax,[psp_size]
        pop     ax
        ret

; ---------------------------------------------------------------- serial port

LCR         equ 6
IER         equ 2
MCR         equ 8
LSR         equ 10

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
        cmp     byte [loaded],0         ; keys are for the program, if there is one
        jne     .idle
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

print:  mov     ah,9
        int     21h
        ret

usage_text      db 'Usage: REMOTE [baud rate] [port 1-3]',13,10
                db 'Without them: 9600 baud, port 1',13,10,'$'
port_text       db 'No RS-232 module found for this port.',13,10,'$'
ready_text      db 'Ready. Now start debugger.py on the',13,10
                db 'other computer. Esc ends.',13,10,'$'
bye_text        db 'Debugger ended.',13,10,'$'

port_number     dw 0
divisor         dw 10
port            dw 0
break_count     dw 0
interval        dw 0                    ; of the profiler, 0 = off
count           dw 0
normal          dw 0                    ; highest counts of the timer
fast            dw 0
divide          dw 1                    ; interrupts for each one that the BIOS gets
left            dw 1
then            dw 0
psp             dw 0
psp_size        dw 0
last            db 0
loaded          db 0
running         db 0
patience        db 0                    ; timer ticks until a stop, 0 = none wanted
stepping        db 0
reason          db 0
killed          db 0
escape          db 0
bad             db 0
old_ier         db 0
silence         times 26 db 0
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
dos_busy        resw 2
registers:
r_ax            resw 1
r_bx            resw 1
r_cx            resw 1
r_dx            resw 1
r_si            resw 1
r_di            resw 1
r_bp            resw 1
r_sp            resw 1
r_ds            resw 1
r_es            resw 1
r_ss            resw 1
r_cs            resw 1
r_ip            resw 1
r_flags         resw 1
break_list      resb BREAKPOINTS*5
                alignb 2
vectors         resw 512
crc_table       resw 256
samples         resb SAMPLES*8
                resb 768
stack_end:
