/* Start of a .COM program: clear the variables, call main, go back to DOS. */
        .arch   i186
        .code16
        .section .start, "ax"
        .global _start, ms_frame_interrupt, ms_frames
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

        .data
        .balign 2
ms_frames:
        .word   0
