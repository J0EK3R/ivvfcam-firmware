/*
 * platform_heartbeat.h - 1 Hz heartbeat task for the stage-1 image.
 */
#ifndef IVVFCAM_PLATFORM_HEARTBEAT_H
#define IVVFCAM_PLATFORM_HEARTBEAT_H

/* Create the heartbeat thread; prints "hb <n> up=<s>s" once per second. */
void platform_heartbeat_start(void);

#endif /* IVVFCAM_PLATFORM_HEARTBEAT_H */
