#include <stdio.h>
#include <stdlib.h>

void read_input() {
    char buffer[50];
    
    printf("Enter your name: ");
    // Issue: Dangerous 'gets' function allows buffer overflow!
    gets(buffer); 
    
    printf("Hello, %s\n", buffer);
}

int main() {
    // Issue: using malloc without free (Memory Leak)
    int *numbers = (int*)malloc(10 * sizeof(int));
    
    // TODO: implement the rest of the array logic
    
    read_input();
    return 0;
}
