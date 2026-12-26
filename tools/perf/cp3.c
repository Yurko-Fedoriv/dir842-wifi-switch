/* /proc/cp3: event counters of the RLX5281. Test aid, not part of the image. Build: copy to drivers/net/cp3/ in the build tree with "obj-m += cp3.o"
   and "EXTRA_CFLAGS += -Dmips16=nomips16", make SUBDIRS=drivers/net/cp3 modules, strip, insmod on the router.
   "23 24 25 36" counts working cycles, waiting for data, waiting for code, data cache misses; read shows them. "cal": known loops for every
   event number. "pADDR": price of memory and register accesses (ADDR: a register, e.g. ba0004c8). */
#include <linux/module.h>
#include <linux/proc_fs.h>
#include <linux/kernel.h>
#include <linux/uaccess.h>
#define GET(hi, lo, v) do { unsigned int h, l; __asm__ __volatile__("mfc3 %0,$" #hi "\n\tnop\n\tmfc3 %1,$" #lo "\n\tnop" : "=r"(h), "=r"(l)); v = ((unsigned long long)h << 32) | l; } while (0)
static void on(void) { unsigned int s; __asm__ __volatile__("mfc0 %0,$12\n\tnop\n\tnop" : "=r"(s)); s |= 0x80000000; __asm__ __volatile__("mtc0 %0,$12\n\tnop\n\tnop\n\tnop" : : "r"(s)); }
static void mode(unsigned int m) { __asm__ __volatile__("ctc3 %0,$0\n\tnop\n\tnop" : : "r"(m)); }
static unsigned int R[4][32];
static void cal(void)
{
	static char area[512 * 1024] __attribute__((aligned(32)));
	int e, t, i; unsigned long flags;
	for (t = 0; t < 4; t++) for (e = 0; e < 32; e++) {
		unsigned long long v; unsigned int m = e < 16 ? 0x10 | e : 0x20 | (e & 15), n; volatile char *q = area; unsigned int sum = 0;
		local_irq_save(flags); on(); mode(0);
		__asm__ __volatile__("mtc3 $0,$8\n\tmtc3 $0,$9\n\tnop\n\tnop"); mode(m);
		if (t == 0) { n = 100000; __asm__ __volatile__(".set push\n\t.set noreorder\n1:\taddiu %0,%0,-1\n\tbnez %0,1b\n\tnop\n\t.set pop" : "+r"(n)); }
		if (t == 1) for (i = 0; i < 512 * 1024; i += 32) sum += q[i];
		if (t == 2) for (i = 0; i < 16384; i++) sum += q[(i & 63) * 32];
		if (t == 3) for (i = 0; i < 16384; i++) q[(i & 63) * 32] = i;
		mode(0); GET(9, 8, v); local_irq_restore(flags); R[t][e] = v;
	}
}
#include <asm/io.h>
#include <asm/cacheflush.h>
static char pr[1500];
static char parea[65536] __attribute__((aligned(32)));
static void price(unsigned int reg)
{
	int t, i, n = 0; unsigned long flags; volatile unsigned int *q = (volatile unsigned int *)parea, *u = (volatile unsigned int *)((unsigned int)parea | 0x20000000), *r = (volatile unsigned int *)reg; unsigned int sum = 0;
	static const char *nm[] = { "nothing", "register read", "register write", "uncached read", "uncached write", "uncached read+write", "flush clean 3000", "flush dirty 1500", "flush clean 64", "whole-cache flush", "load miss", "switch reg read" };
	for (t = 0; t < 12; t++) {
		unsigned long long a, b, c;
		for (i = 0; i < 16384; i += 8) sum += q[i];
		if (t == 7) for (i = 0; i < 375 * 16; i++) q[i] = i;
		local_irq_save(flags); on(); mode(0);
		__asm__ __volatile__("mtc3 $0,$8\n\tmtc3 $0,$9\n\tmtc3 $0,$10\n\tmtc3 $0,$11\n\tmtc3 $0,$12\n\tmtc3 $0,$13\n\tnop\n\tnop"); mode(0x17 | 0x18 << 8 | 0x19 << 16);
		for (i = 0; i < 16; i++) switch (t) {
			case 1: if (reg) sum += *r; break;
			case 2: if (reg) *r = sum & 0; break;
			case 3: sum += u[i * 8]; break;
			case 4: u[i * 8] = i; break;
			case 5: u[i * 8] |= i; break;
			case 6: dma_cache_wback_inv((unsigned long)(parea + i * 3008), 3000); break;
			case 7: dma_cache_wback_inv((unsigned long)(parea + i * 1500), 1500); break;
			case 8: dma_cache_wback_inv((unsigned long)(parea + i * 64), 64); break;
			case 9: __asm__ __volatile__("mtc0 $0,$20\n\tli $8,0x200\n\tmtc0 $8,$20\n\tnop\n\tnop" : : : "$8"); break;
			case 10: sum += q[4096 + i * 256]; break;
			case 11: sum += *(volatile unsigned int *)0xbb804128; break;
		}
		mode(0); GET(9, 8, a); GET(11, 10, b); GET(13, 12, c); local_irq_restore(flags);
		n += sprintf(pr + n, "%-20s work %u data-wait %u code-wait %u (each, of 16)\n", nm[t], (unsigned int)a / 16, (unsigned int)b / 16, (unsigned int)c / 16);
	}
	pr[n] = 0; if (sum == 12345) printk("x");
}
static int rd(char *page, char **start, off_t off, int count, int *eof, void *data)
{
	unsigned long flags; unsigned long long a, b, c, d;
	if (pr[0]) { int n = sprintf(page, "%s", pr); pr[0] = 0; *eof = 1; return n; }
	if (R[0][0] | R[0][7]) { int e, n = 0; for (e = 0; e < 32; e++) n += sprintf(page + n, "%2d: loop %u  missload %u  hitload %u  hitstore %u\n", e, R[0][e], R[1][e], R[2][e], R[3][e]); R[0][0] = R[0][7] = 0; *eof = 1; return n; }
	local_irq_save(flags); on(); GET(9, 8, a); GET(11, 10, b); GET(13, 12, c); GET(15, 14, d); local_irq_restore(flags);
	*eof = 1; return sprintf(page, "%llu %llu %llu %llu\n", a, b, c, d);
}
static int wr(struct file *f, const char __user *buf, unsigned long n, void *data)
{
	char s[40]; unsigned int e[4] = {0x10, 0x17, 0x13, 0x1b}; unsigned long flags; unsigned long k = n < 39 ? n : 39;
	if (copy_from_user(s, buf, k)) return -EFAULT;
	s[k] = 0; if (s[0] == 'p') { price(simple_strtoul(s + 1, NULL, 16)); return n; }
	if (s[0] == 'c') { cal(); return n; }
	sscanf(s, "%u %u %u %u", e, e + 1, e + 2, e + 3);
	local_irq_save(flags); on(); mode(0);
	__asm__ __volatile__("mtc3 $0,$8\n\tmtc3 $0,$9\n\tmtc3 $0,$10\n\tmtc3 $0,$11\n\tmtc3 $0,$12\n\tmtc3 $0,$13\n\tmtc3 $0,$14\n\tmtc3 $0,$15\n\tnop\n\tnop");
	mode(e[0] | e[1] << 8 | e[2] << 16 | e[3] << 24); local_irq_restore(flags);
	return n;
}
static int __init in(void) { struct proc_dir_entry *p = create_proc_entry("cp3", 0600, NULL); if (!p) return -ENOMEM; p->read_proc = rd; p->write_proc = wr; return 0; }
static void __exit out(void) { remove_proc_entry("cp3", NULL); }
module_init(in); module_exit(out); MODULE_LICENSE("GPL");
