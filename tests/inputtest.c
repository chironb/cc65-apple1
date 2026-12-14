#include <stdio.h>
#include <string.h>
#include <conio.h>

int main (void)
{
    char line_buffer[40];
    int first_number, second_number;
    unsigned line_count = 0;

    cprintf ("conio: %s\r\n", "cprintf with CR LF");
    cputs ("cputs line\r\n");

    printf ("Two numbers: ");
    if (scanf ("%d %d", &first_number, &second_number) == 2) {
        printf ("Sum = %d\n", first_number + second_number);
    }
    fgets (line_buffer, sizeof line_buffer, stdin);     /* rest of that line */

    printf ("Lines until CTRL-D:\n");
    while (fgets (line_buffer, sizeof line_buffer, stdin) != NULL) {
        ++line_count;
        line_buffer[strcspn (line_buffer, "\n")] = '\0';
        printf ("[%s]\n", line_buffer);
    }
    printf ("%u lines, then end of file\n", line_count);
    return 0;
}
