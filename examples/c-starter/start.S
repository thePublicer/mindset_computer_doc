/* Start of a .COM program: clear the variables, call main, go back to DOS. */
        .arch   i186
        .code16
        .section .start, "ax"
        .global _start, ms_frame_interrupt, ms_frames, ms_bios, memset, memcpy
_start: cld
        mov     $__bss_start, %di
        mov     $__bss_words, %cx
        xor     %ax, %ax
        rep stosw
        call    main
        call    ms_end                  /* stops the frame calls and the sound */
        mov     $0x4C00, %ax
        int     $0x21

        .text
/* The BIOS far-calls this 60 times a second in graphics modes. It keeps every register. */
ms_frame_interrupt:
        incw    %cs:ms_frames
        lret

/* void ms_bios(int number, ms_regs *r): any interrupt. The BIOS may change every register. */
ms_bios:
        push    %bp
        mov     %sp, %bp
        push    %si
        push    %di
        push    %es
        push    %ds
        movb    4(%bp), %al
        movb    %al, %cs:call + 1       /* the number goes into the instruction */
        mov     6(%bp), %si
        mov     (%si), %ax
        mov     2(%si), %bx
        mov     4(%si), %cx
        mov     6(%si), %dx
        mov     10(%si), %di
        mov     12(%si), %es
        mov     8(%si), %si
        push    %bp
call:   int     $0
        pop     %bp
        pop     %ds
        push    %si
        mov     6(%bp), %si
        mov     %ax, (%si)
        mov     %bx, 2(%si)
        mov     %cx, 4(%si)
        mov     %dx, 6(%si)
        popw    8(%si)
        mov     %di, 10(%si)
        mov     %es, 12(%si)
        cld
        pop     %es
        pop     %di
        pop     %si
        pop     %bp
        ret

/* The compiler calls these two by itself, to clear or copy a struct or an array. Functions must
   keep si, di, bp, ds and es. */
memset: push    %di
        push    %es
        push    %ds
        pop     %es
        mov     %sp, %bx
        mov     6(%bx), %di
        mov     8(%bx), %ax
        mov     10(%bx), %cx
        rep stosb
        mov     6(%bx), %ax
        pop     %es
        pop     %di
        ret
memcpy: push    %si
        push    %di
        push    %es
        push    %ds
        pop     %es
        mov     %sp, %bx
        mov     8(%bx), %di
        mov     10(%bx), %si
        mov     12(%bx), %cx
        mov     %di, %ax
        rep movsb
        pop     %es
        pop     %di
        pop     %si
        ret

        .data
        .balign 2
ms_frames:
        .word   0
