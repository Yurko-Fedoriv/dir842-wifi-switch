// wlan-scan IFACE [NAME]: look around without leaving the network, print "address channel signal name" per access point,
// strongest first; with NAME only the access points of that network. The driver goes through all channels, the link stands
// still meanwhile. Uses the two calls the vendor web pages use; the layout is struct bss_desc in the driver's ieee802_mib.h.
#define _GNU_SOURCE
#include <stdio.h>
#include <string.h>
#include <unistd.h>
#include <sys/ioctl.h>
#include <sys/socket.h>

struct bss {
	unsigned char bssid[6], ssid[32]; void *p1; unsigned short ssidlen; unsigned char meshid[32]; void *p2; unsigned short meshidlen;
	unsigned int bsstype; unsigned short beacon; unsigned char dtim; unsigned int stamp[2]; unsigned short atim, capability;
	unsigned char channel; unsigned int basicrate, supportrate; unsigned char bdsa[6], rssi, sq, network;
	unsigned char p2pname[33], p2prole; unsigned short p2pcfg; unsigned char p2paddr[6];
};
static struct { signed char n; unsigned char pad[3]; struct bss b[64]; } db;
struct req { char name[16]; void *data; unsigned short len, flags; char pad[8]; };

int main(int argc, char **argv)
{
	struct req r; int s = socket(AF_INET, SOCK_DGRAM, 0), i, t;
	if (argc < 2) return 2;
	memset(&r, 0, sizeof r); strncpy(r.name, argv[1], 15); r.data = &db; r.len = 1;
	for (t = 0; ; t++) {	// refused while another scan runs
		if (ioctl(s, 0x8B33, &r) < 0) { perror("scan"); return 1; }
		if (db.n == 0) break;
		if (t == 10) { fprintf(stderr, "scan: busy\n"); return 1; }
		sleep(1);
	}
	for (t = 0; t < 100; t++) {
		usleep(200000); db.n = 0; r.len = sizeof db;
		if (ioctl(s, 0x8B34, &r) < 0) { perror("list"); return 1; }
		if (db.n >= 0) break;
	}
	if (db.n < 0 || db.n > 64) { fprintf(stderr, "scan: no answer\n"); return 1; }
	for (i = 0; i < db.n; i++) {
		struct bss *b = &db.b[i]; int n = b->ssidlen > 32 ? 32 : b->ssidlen, k;
		if (argc > 2 && (n != strlen(argv[2]) || memcmp(b->ssid, argv[2], n))) continue;
		for (k = 0; k < 6; k++) printf("%02x", b->bssid[k]);
		printf(" %d %d ", b->channel, b->rssi);
		for (k = 0; k < n; k++) putchar(b->ssid[k] < 32 || b->ssid[k] > 126 ? '?' : b->ssid[k]);
		putchar('\n');
	}
	return 0;
}
