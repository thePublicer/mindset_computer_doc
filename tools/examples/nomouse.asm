; NOMOUSE.COM: answers "there is no mouse" to PC programs that ask for a mouse driver (INT 33h).
; MS-DOS 2.11 leaves that interrupt empty, and a program that calls it runs off into nowhere.
; Start it once, before the program. It stays in memory until the next restart.
;
;   yasm -f bin nomouse.asm -o nomouse.com      (or nasm)

        cpu 186
        org 100h
        mov ax,2533h            ; MS-DOS: set interrupt vector 33h
        mov dx,mouse
        int 21h
        mov dx,the_end
        int 27h                 ; stay in memory up to the_end

mouse:  xor ax,ax               ; 0 = no mouse
        iret
the_end:
