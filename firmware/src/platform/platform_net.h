/*
 * platform_net.h - UDP sockets for the discovery responders (image B).
 */
#ifndef IVVFCAM_PLATFORM_NET_H
#define IVVFCAM_PLATFORM_NET_H

/* Start the responder thread: UDP 10104 (search) and 17900 (info). Safe to call once. */
int platform_net_start(void);

#endif /* IVVFCAM_PLATFORM_NET_H */
