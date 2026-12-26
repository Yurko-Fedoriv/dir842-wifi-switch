/* Counts in a loop of three instructions at the lowest priority and publishes the count: what it gets is what the router has to spare.
 * Deliberately tiny: a larger loop has to be loaded into the cache again after every burst of packets and shows too little. */
#include <fcntl.h>
#include <stdio.h>
#include <sys/resource.h>
#include <unistd.h>
int main(void)
{
	int fd = open("/var/spin", O_WRONLY | O_CREAT | O_TRUNC, 0600), l;
	unsigned long n = 0;
	char b[16];

	setpriority(PRIO_PROCESS, 0, 19);
	for (;;) {
		unsigned int i = 2000000;	/* about 9 ms */
		__asm__ __volatile__(".set noreorder\n1:\taddiu %0,%0,-1\n\tbnez %0,1b\n\tnop\n.set reorder" : "+r"(i));
		l = snprintf(b, sizeof(b), "%lu\n", ++n);
		if (lseek(fd, 0, SEEK_SET) || write(fd, b, l) != l)
			return 1;
	}
}
