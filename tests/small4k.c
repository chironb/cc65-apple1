#include <stdio.h>

int main (void)
{
    unsigned char line_number;
    char answer[16];

    for (line_number = 1; line_number <= 3; ++line_number) {
        printf ("Line %u of a 4K program\n", line_number);
    }
    printf ("Type something: ");
    fgets (answer, sizeof answer, stdin);
    printf ("You typed: %s", answer);
    return 0;
}
