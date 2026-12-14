#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <ctype.h>
#include <conio.h>
#include <sys/utsname.h>

int main (void)
{
    char name_buffer[32];
    unsigned char screen_width, screen_height;
    struct utsname system_name;

    printf ("Hello from cc65 on the Apple-1!\n");
    printf ("Numbers: %d %u 0x%04X %ld\n", -42, 65535u, 0xBEEFu, 123456789L);
    screensize (&screen_width, &screen_height);
    uname (&system_name);
    printf ("Screen %ux%u, machine %s\n", screen_width, screen_height, system_name.machine);
    printf ("What is your name? ");
    if (fgets (name_buffer, sizeof name_buffer, stdin) != NULL) {
        name_buffer[strcspn (name_buffer, "\n")] = '\0';
        printf ("Nice to meet you, %s (%u chars).\n", name_buffer, (unsigned) strlen (name_buffer));
    }
    printf ("Press any key: ");
    printf ("got '%c', kbhit=%d\n", cgetc (), kbhit ());
    return 0;
}
