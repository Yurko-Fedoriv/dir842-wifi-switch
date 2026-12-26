/*
 * fwupdate IMAGE: install a DIR-842 image from the running system and restart.
 *
 * Writes only the kernel (0x100000-0x26ffff) and root filesystem (0x270000-0x7fffff); the bootloader with its recovery page,
 * factory data and /flash are below 0x100000 and out of reach. The old signature is cleared first and the first sector of the
 * new root filesystem is written last, so if anything interrupts this the bootloader finds no system and offers recovery.
 */
#define _GNU_SOURCE
#include <arpa/inet.h>
#include <fcntl.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <sys/reboot.h>
#include <sys/stat.h>
#include <unistd.h>

#define KERNEL_AT 0x100000
#define ROOTFS_AT 0x270000
#define FLASH_END 0x800000
#define SECTOR 4096
struct erase_info { uint32_t start, length; };
#define MEMERASE _IOW('M', 2, struct erase_info)

struct section { uint32_t sig, start, burn, len; };

static void die(const char *why) { fprintf(stderr, "fwupdate: %s, nothing written\n", why); exit(1); }

static unsigned sum16(const uint8_t *b, uint32_t n)
{
	unsigned s = 0;
	for (uint32_t i = 0; i + 1 < n; i += 2) s += b[i] << 8 | b[i + 1];
	return s & 0xffff;
}

static uint32_t be(const uint8_t *p) { return (uint32_t)p[0] << 24 | p[1] << 16 | p[2] << 8 | p[3]; }

static struct section section(const uint8_t *b, const char *sig, uint32_t burn, uint32_t room, uint32_t left)
{
	struct section s = { be(b), be(b + 4), be(b + 8), be(b + 12) };
	if (left < 16 || memcmp(b, sig, 4) || s.burn != burn || s.len > left - 16 || s.len + 16 > room || (s.len & 1)) die("not an image for this router");
	if (sum16(b + 16, s.len)) die("damaged image (checksum)");
	return s;
}

/* one sector: skip if equal, else erase, write, compare; three tries */
static int put(int fd, uint32_t at, const uint8_t *data, uint32_t n)
{
	static uint8_t now[SECTOR], want[SECTOR];
	memset(want, 0xff, SECTOR); memcpy(want, data, n);
	for (int i = 0; i < 4; i++) {
		if (pread(fd, now, SECTOR, at) == SECTOR && !memcmp(now, want, SECTOR)) return 0;
		struct erase_info e = { at, SECTOR };
		if (i == 3 || ioctl(fd, MEMERASE, &e) < 0) continue;
		if (pwrite(fd, want, SECTOR, at) != SECTOR) continue;
	}
	return -1;
}

int main(int argc, char **argv)
{
	struct stat st;
	int f = argc == 2 ? open(argv[1], O_RDONLY) : -1, k = open("/dev/mtd0", O_RDWR), r = open("/dev/mtd1", O_RDWR), h, bad = 0;
	if (f < 0 || fstat(f, &st)) die("usage: fwupdate IMAGE");
	if (st.st_size < 1 << 20 || st.st_size > FLASH_END - KERNEL_AT || st.st_size % 4) die("wrong size");
	if (k < 0 || r < 0) die("cannot open flash");
	char mtd[512] = ""; int m = open("/proc/mtd", O_RDONLY); if (m >= 0) (void)!read(m, mtd, sizeof mtd - 1);
	if (!strstr(mtd, "mtd0: 00270000 00001000") || !strstr(mtd, "mtd1: 00590000 00001000")) die("unexpected flash layout");
	uint8_t *img = malloc(st.st_size);
	if (!img || read(f, img, st.st_size) != st.st_size) die("cannot read the image");
	uint32_t x = 0;
	for (long i = 0; i < st.st_size; i += 4) x ^= be(img + i);
	if (x) die("damaged image (xor)");
	struct section ks = section(img, "cr6c", KERNEL_AT, ROOTFS_AT - KERNEL_AT, st.st_size);
	const uint8_t *rb = img + 16 + ks.len;
	struct section rs = section(rb, "r6cr", ROOTFS_AT, FLASH_END - ROOTFS_AT, st.st_size - 16 - ks.len);
	rb += 16;
	/* what the bootloader checks at every start */
	if (memcmp(rb, "hsqs", 4) || be(rb + 8) + 640 + 2 != rs.len) die("the bootloader would not start this image");
	if (mlockall(MCL_CURRENT | MCL_FUTURE)) die("cannot lock memory");

	printf("image is good: kernel %u KB, system %u KB. Installing; the router restarts by itself in about a minute.\n", ks.len >> 10, rs.len >> 10);
	fflush(stdout);
	if (fork()) { sleep(1); _exit(0); }
	setsid(); sleep(2);
	/* nobody will feed the heartbeat or be able to load programs from the old root filesystem any more */
	if ((h = open("/proc/heartbeat", O_WRONLY)) >= 0) { (void)!write(h, "0\n", 2); close(h); }
	sync(); kill(-1, SIGKILL);
	pwrite(r, "\0\0\0\0", 4, 0);
	uint32_t n = 16 + ks.len;
	for (uint32_t at = 0; at < n; at += SECTOR) bad |= put(k, KERNEL_AT + at, img + at, n - at < SECTOR ? n - at : SECTOR);
	for (uint32_t at = (rs.len - 1) & ~(SECTOR - 1); at && !bad; at -= SECTOR) bad |= put(r, at, rb + at, rs.len - at < SECTOR ? rs.len - at : SECTOR);
	if (!bad) put(r, 0, rb, SECTOR);
	reboot(RB_AUTOBOOT);
	for (;;) pause();
}
