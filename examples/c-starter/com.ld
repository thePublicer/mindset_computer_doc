/* A .COM file: everything in one 64 KB segment, starting at 100h. */
OUTPUT_FORMAT(binary)
ENTRY(_start)
SECTIONS
{
    . = 0x100;
    .text : { *(.start) *(.text .text.*) }
    .data : { *(.rodata .rodata.*) *(.data .data.*) . = ALIGN(2); }
    .bss (NOLOAD) : { __bss_start = .; *(.bss .bss.*) *(COMMON) . = ALIGN(2); __bss_end = .; }
    __bss_words = (__bss_end - __bss_start) / 2;
    ASSERT(__bss_end < 0xF000, "too big for a .COM file: leave 4 KB for the stack")
    /DISCARD/ : { *(.comment) *(.note*) *(.eh_frame*) }
}
