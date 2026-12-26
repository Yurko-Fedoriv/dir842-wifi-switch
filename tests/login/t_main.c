#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdarg.h>
extern void t_setup(const char *, const char *, const unsigned char *, const unsigned char *); extern void t_joined(void); extern void t_rx(unsigned char *, int);
unsigned long jiffies = 1000; int malloc_sizes[64][8];
void *t_mem(int n) { return calloc(1, n + 64); }
void *kmem_cache_alloc(void *c, unsigned f) { return calloc(1, 8192); }
void *__kmalloc(unsigned n, unsigned f) { return calloc(1, n + 64); }
void kfree(const void *p) { } void dev_kfree_skb_any(void *p) { }
int del_timer(void *t) { return 0; } int mod_timer(void *t, unsigned long e) { return 0; } void init_timer_key(void *t, const char *n, void *k) { }
void get_random_bytes(void *b, int n) { FILE *f = fopen("/dev/urandom", "r"); if (!f || fread(b, 1, n, f) != n) abort(); fclose(f); }
int get_array_val(unsigned char *d, char *s, int n) { abort(); }
int panic_printk(const char *f, ...) { va_list a; va_start(a, f); fputs("LOG ", stdout); vprintf(f, a); va_end(a); return 0; }
void t_out(const char *w, int a, int b, const void *d, int n) { const unsigned char *p = d; printf("%s %d %d ", w, a, b); while (n-- > 0) printf("%02x", *p++); puts(""); }
static int unhex(const char *s, unsigned char *o) { int n = 0; unsigned v; while (sscanf(s, "%2x", &v) == 1) { o[n++] = v; s += 2; } return n; }
int main(void)
{
	static char l[8192]; static unsigned char m[4096], a[2][8]; char ssid[64], pass[80], x[16], y[16];
	setvbuf(stdout, NULL, _IOLBF, 0);
	while (fgets(l, sizeof l, stdin)) {
		if (sscanf(l, "SETUP %63s %79s %15s %15s", ssid, pass, x, y) == 4) { unhex(x, a[0]); unhex(y, a[1]); t_setup(ssid, pass, a[0], a[1]); }
		else if (!strncmp(l, "JOINED", 6)) t_joined();
		else if (!strncmp(l, "RX ", 3)) t_rx(m, unhex(l + 3, m));
		puts("END"); fflush(stdout);
	}
	return 0;
}
