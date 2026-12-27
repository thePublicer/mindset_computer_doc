# make            bricks.com, and bricks.map with the names for tools/debugger.py
# make GAME=mine  mine.com, from mine.c
# make cart       a cartridge image, bricks.bin
# make disk       a floppy image, bricks.img

GAME  = bricks
CC    = ia16-elf-gcc
LD    = ia16-elf-ld
TOOLS = ../../tools

CFLAGS = -march=i80186 -mtune=i80186 -mcmodel=tiny -Os -std=gnu99 -Wall -Wextra \
         -ffreestanding -ffixed-ds -fno-asynchronous-unwind-tables

$(GAME).com: start.o mindset.o $(GAME).o com.ld
	$(LD) -T com.ld -Map $(GAME).map -o $@ start.o mindset.o $(GAME).o `$(CC) $(CFLAGS) -print-libgcc-file-name`

%.o: %.c mindset.h
	$(CC) $(CFLAGS) -c -o $@ $<

start.o: start.S
	$(CC) $(CFLAGS) -c -o $@ $<

cart: $(GAME).com
	$(TOOLS)/makecart.py build $< -o $(GAME).bin

disk: $(GAME).com
	$(TOOLS)/makedisk.py create $(GAME).img $< --force

.PHONY: cart disk
