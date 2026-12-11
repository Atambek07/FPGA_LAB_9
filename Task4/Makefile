MCU   = atmega8
F_CPU = 1000000UL
CC    = avr-gcc
CFLAGS = -mmcu=$(MCU) -DF_CPU=$(F_CPU) -Os -Wall -std=gnu99

all: main.hex

main.elf: main.c
	$(CC) $(CFLAGS) -o $@ $<
	avr-size --mcu=$(MCU) -C $@

main.hex: main.elf
	avr-objcopy -O ihex -R .eeprom $< $@

clean:
	rm -f main.elf main.hex

.PHONY: all clean
