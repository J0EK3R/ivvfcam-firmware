/*
 * platform_net.c - UDP 10104 / 17900 sockets around the pure discovery handlers.
 *
 * One thread waits with select() on both sockets.  All protocol decisions are made in
 * src/discovery (host-tested); this file only moves datagrams:
 *  - 10104: reply to 255.255.255.255:10104, to the requester and to its x.x.x.255 (SPEC-001-R004);
 *  - 17900: reply to the requester, source port 17900 (SPEC-001-R013).
 * Every request and response is logged as one UART line.
 */
#include <string.h>
#include <lwip/sockets.h>
#include <os/os.h>

#include "discovery.h"
#include "version.h"
#include "platform_console.h"
#include "platform_net.h"
#include "platform_wifi.h"

#define SEARCH_PORT 10104
#define INFO_PORT 17900
#define SESSION_PORT 10105          /* reported in the search reply; nothing listens there yet */
#define NET_STACK 6144

/* Open a UDP socket bound to the wildcard address, broadcast-capable. */
static int open_udp(uint16_t port)
{
	struct sockaddr_in a;
	int on = 1;
	int fd = socket(AF_INET, SOCK_DGRAM, 0);

	if (fd < 0)
		return -1;
	setsockopt(fd, SOL_SOCKET, SO_REUSEADDR, &on, sizeof(on));
	setsockopt(fd, SOL_SOCKET, SO_BROADCAST, &on, sizeof(on));
	memset(&a, 0, sizeof(a));
	a.sin_family = AF_INET;
	a.sin_port = htons(port);
	a.sin_addr.s_addr = htonl(INADDR_ANY);
	if (bind(fd, (struct sockaddr *)&a, sizeof(a)) < 0) {
		close(fd);
		return -1;
	}
	return fd;
}

/* Send len bytes to ip4[4]:port. */
static void send_to(int fd, const uint8_t ip4[4], uint16_t port, const uint8_t *buf, size_t len)
{
	struct sockaddr_in a;

	memset(&a, 0, sizeof(a));
	a.sin_family = AF_INET;
	a.sin_port = htons(port);
	memcpy(&a.sin_addr.s_addr, ip4, 4);
	sendto(fd, buf, len, 0, (struct sockaddr *)&a, sizeof(a));
}

/* Handle one datagram on the search socket. */
static void serve_search(int fd, const disc_identity_t *id)
{
	uint8_t req[64], rep[DISC_SEARCH_REPLY_LEN], targets[3][4], from_ip[4];
	struct sockaddr_in from;
	socklen_t fl = sizeof(from);
	int n = recvfrom(fd, req, sizeof(req), 0, (struct sockaddr *)&from, &fl);

	if (n <= 0 || discovery_handle_10104(req, (size_t)n, id, rep) == 0)
		return;
	memcpy(from_ip, &from.sin_addr.s_addr, 4);
	platform_console_printf("disc10104 from %u.%u.%u.%u\r\n", from_ip[0], from_ip[1], from_ip[2], from_ip[3]);
	discovery_search_targets(from_ip, targets);
	send_to(fd, targets[0], SEARCH_PORT, rep, sizeof(rep));          /* broadcast */
	send_to(fd, targets[1], ntohs(from.sin_port), rep, sizeof(rep)); /* requester ip:port */
	send_to(fd, targets[2], SEARCH_PORT, rep, sizeof(rep));          /* requester /24 broadcast */
}

/* Handle one datagram on the info socket. */
static void serve_info(int fd, const disc_identity_t *id, uint16_t *seq)
{
	uint8_t req[64], rep[DISC_INFO_REPLY_LEN];
	struct sockaddr_in from;
	socklen_t fl = sizeof(from);
	int n = recvfrom(fd, req, sizeof(req), 0, (struct sockaddr *)&from, &fl);

	if (n <= 0 || discovery_handle_17900(req, (size_t)n, id, seq, rep) == 0)
		return;
	{
		uint8_t ip[4];

		memcpy(ip, &from.sin_addr.s_addr, 4);
		platform_console_printf("info17900 from %u.%u.%u.%u\r\n", ip[0], ip[1], ip[2], ip[3]);
	}
	sendto(fd, rep, sizeof(rep), 0, (struct sockaddr *)&from, fl);   /* back to the requester */
}

/* Responder thread: wait for an address, bind both sockets, serve forever. */
static void net_task(beken_thread_arg_t arg)
{
	disc_identity_t id;
	uint16_t seq = 0;
	int fs, fi;

	(void)arg;
	for (;;) {                                  /* identity can change after a re-join */
		memset(&id, 0, sizeof(id));
		if (platform_wifi_get_identity(&id))
			break;
		rtos_delay_milliseconds(500);
	}
	discovery_test_uid(id.mac, id.uid);         /* explicit test identity IVVTEST-... */
	strcpy(id.model, IVVFCAM_MODEL);
	id.session_port = SESSION_PORT;
	fs = open_udp(SEARCH_PORT);
	fi = open_udp(INFO_PORT);
	if (fs < 0 || fi < 0) {
		platform_console_printf("net: socket setup failed (%d, %d)\r\n", fs, fi);
		return;
	}
	platform_console_printf("net: discovery up uid=%s\r\n", id.uid);
	for (;;) {
		fd_set rd;
		struct timeval tv = {1, 0};
		int maxfd = (fs > fi ? fs : fi) + 1;

		FD_ZERO(&rd);
		FD_SET(fs, &rd);
		FD_SET(fi, &rd);
		if (select(maxfd, &rd, NULL, NULL, &tv) <= 0)
			continue;
		platform_wifi_get_identity(&id);        /* refresh addresses (keeps the old ones if down) */
		if (FD_ISSET(fs, &rd))
			serve_search(fs, &id);
		if (FD_ISSET(fi, &rd))
			serve_info(fi, &id, &seq);
	}
}

int platform_net_start(void)
{
	beken_thread_t th;

	return rtos_create_thread(&th, BEKEN_APPLICATION_PRIORITY, "ivv_net", net_task, NET_STACK, 0) == BK_OK ? 0 : -1;
}
