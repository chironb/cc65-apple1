#include <conio.h>
#include <apple1.h>
#include <apple1_upper_charmap.h>

static void print_with_monitor (const char* text)
{
    while (*text != '\0') {
        while (DSP & 0x80) {            /* Wait for the display, as ECHO does */
        }
        DSP = *text++;
    }
}

int main (void)
{
    char key;

    print_with_monitor ("straight to the display, in upper case\n");
    cputs ("press y or n: ");
    key = cgetc ();
    cputs (key == 'y' ? "yes, 'y' matched the y key\n" : "no match\n");
    return 0;
}
