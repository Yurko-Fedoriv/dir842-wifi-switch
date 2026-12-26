/* The driver's real client login code (8192cd_psk.c, unchanged), with the rest of the driver replaced by functions that report
 * what it does. Compiled like the driver; talks through t_main.c with ap.py. */
#include <linux/module.h>
#include <linux/netdevice.h>
#include <linux/random.h>
#include "./8192cd_cfg.h"
#include "./8192cd.h"
#include "./wifi.h"
#include "./8192cd_util.h"
#include "./8192cd_headers.h"
#include "./8192cd_security.h"
#undef SAVE_INT_AND_CLI
#undef RESTORE_INT
#define SAVE_INT_AND_CLI(x) ((x) = 0)
#define RESTORE_INT(x) ((void)(x))
#include "8192cd_psk.c"

extern void t_out(const char *what, int a, int b, const void *data, int len);
extern void *t_mem(int size);
static struct rtl8192cd_priv *P; static struct stat_info *S;

__MIPS16 struct stat_info *get_stainfo(struct rtl8192cd_priv *priv, unsigned char *a) { return memcmp(a, S->hwaddr, 6) ? NULL : S; }
int rtl8192cd_start_xmit(struct sk_buff *skb, struct net_device *dev) { t_out("TX", 0, 0, skb->data, skb->len); return 0; }
static struct sk_buff *t_skb(void) { struct sk_buff *s = t_mem(sizeof(*s)); s->head = s->data = t_mem(2048); s->tail = s->data; s->end = s->head + 2048; return s; }
struct sk_buff *dev_alloc_skb(unsigned int n) { return t_skb(); }
__MIPS16 struct sk_buff *alloc_skb_from_queue(struct rtl8192cd_priv *priv) { return t_skb(); }
unsigned char *skb_put(struct sk_buff *s, unsigned int n) { unsigned char *t = s->tail; s->tail += n; s->len += n; return t; }
int rtl8192cd_ioctl_priv_daemonreq(struct net_device *dev, struct iw_point *w)
{
	unsigned char *m = w->pointer; DOT11_SET_KEY *k = w->pointer; DOT11_SET_PORT *p = w->pointer;
	if (m[0] == DOT11_EVENT_SET_KEY) t_out(k->KeyType == DOT11_KeyType_Group ? "GROUPKEY" : "PAIRKEY", k->KeyIndex, k->EncType, k->KeyMaterial, 16);
	else if (m[0] == DOT11_EVENT_SET_802DOT11 || m[0] == DOT11_EVENT_SET_PORT) t_out("PORT", p->PortStatus, 0, NULL, 0);
	else if (m[0] == DOT11_EVENT_DISCONNECT_REQ) t_out("DISCONNECT", 0, 0, NULL, 0);
	return 0;
}
int get_assoc_sta_num(struct rtl8192cd_priv *priv) { return 1; }

void t_setup(const char *ssid, const char *pass, const unsigned char *me, const unsigned char *ap)
{
	P = t_mem(sizeof(*P)); S = t_mem(sizeof(*S)); P->pmib = t_mem(sizeof(*P->pmib)); P->dev = t_mem(sizeof(*P->dev)); P->pshare = t_mem(sizeof(*P->pshare));
	P->wpa_global_info = t_mem(sizeof(WPA_GLOBAL_INFO)); S->wpa_sta_info = t_mem(sizeof(WPA_STA_INFO)); P->drv_state = DRV_STATE_OPEN;
	P->pmib->dot11OperationEntry.opmode = WIFI_STATION_STATE;
	memcpy(P->pmib->dot11OperationEntry.hwaddr, me, 6); memcpy(S->hwaddr, ap, 6);
	P->pmib->dot11StationConfigEntry.dot11DesiredSSIDLen = strlen(ssid); memcpy(P->pmib->dot11StationConfigEntry.dot11DesiredSSID, ssid, strlen(ssid));
	strcpy(P->pmib->dot1180211AuthEntry.dot11PassPhrase, pass);
	P->pmib->dot1180211AuthEntry.dot11EnablePSK = 2; P->pmib->dot1180211AuthEntry.dot11PrivacyAlgrthm = 2; P->pmib->dot1180211AuthEntry.dot11WPA2Cipher = 8;
	psk_init(P);
}
void t_joined(void) { psk_indicate_evt(P, DOT11_EVENT_ASSOCIATION_IND, S->hwaddr, NULL, 0); }
void t_rx(unsigned char *m, int n) { psk_indicate_evt(P, DOT11_EVENT_EAP_PACKET, S->hwaddr, m, n); }
