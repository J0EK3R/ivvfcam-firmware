# Image B "net": image A plus SD wifi.txt, Wi-Fi station join and the discovery responders.
# IVVFCAM_FW_DIR (the repo's firmware/ directory) and IVVFCAM_GEN_DIR (generated version
# header) are exported by build.sh; the SDK checkout stays pristine.
set(fw $ENV{IVVFCAM_FW_DIR})
set(srcs
    app_main.c
    ${fw}/src/platform/platform_console.c
    ${fw}/src/platform/platform_heartbeat.c
    ${fw}/src/platform/flash_guard.c
    )
# The SDK also builds this component for the CPU1 companion image (never started).  SD, Wi-Fi
# and sockets exist on CPU0 only, so their sources are added for the CPU0 build only.
if (CONFIG_SYS_CPU0)
    list(APPEND srcs
        ${fw}/src/platform/platform_sd.c
        ${fw}/src/platform/platform_wifi.c
        ${fw}/src/platform/platform_net.c
        ${fw}/src/provision/wifi_txt.c
        ${fw}/src/discovery/discovery.c
        )
endif()
set(incs . ${fw}/src/platform ${fw}/src/version ${fw}/src/provision ${fw}/src/discovery
    $ENV{IVVFCAM_GEN_DIR})
armino_component_register(SRCS "${srcs}" INCLUDE_DIRS "${incs}")

# Flash write guard + CPU1 guard (SPEC-010-R002/R003/R005), list in guard_symbols.txt.
file(STRINGS ${fw}/src/platform/guard_symbols.txt guard_lines REGEX "^[a-z_0-9]+$")
foreach(sym ${guard_lines})
    target_link_libraries(${COMPONENT_LIB} INTERFACE "-Wl,--wrap=${sym}")
endforeach()
