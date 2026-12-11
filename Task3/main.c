#include <avr/io.h>      // библиотека ввода-вывода
#include <util/delay.h>  // библиотека с функцией задержки _delay_ms

// Задание 3: по очереди выводим цифры даты рождения 24.06.2008 (2 4 0 6 2 0 0 8).
// Между цифрами индикатор гаснет на 200 мс, чтобы были видны повторы (0 0).
int main(void)
{
    DDRD = 0b01111111;          // PD0...PD6 на вывод
my_label:
    PORTD = 0b01011011; _delay_ms(800); PORTD = 0; _delay_ms(200);  // 2
    PORTD = 0b01100110; _delay_ms(800); PORTD = 0; _delay_ms(200);  // 4
    PORTD = 0b00111111; _delay_ms(800); PORTD = 0; _delay_ms(200);  // 0
    PORTD = 0b01111101; _delay_ms(800); PORTD = 0; _delay_ms(200);  // 6
    PORTD = 0b01011011; _delay_ms(800); PORTD = 0; _delay_ms(200);  // 2
    PORTD = 0b00111111; _delay_ms(800); PORTD = 0; _delay_ms(200);  // 0
    PORTD = 0b00111111; _delay_ms(800); PORTD = 0; _delay_ms(200);  // 0
    PORTD = 0b01111111; _delay_ms(800); PORTD = 0; _delay_ms(1000); // 8, пауза перед повтором
    goto my_label;
}
