# Image A "hello": one component with the application and the platform layer.
# IVVFCAM_FW_DIR (the repo's firmware/ directory) and IVVFCAM_GEN_DIR (generated
# version header) are exported by build.sh; the SDK checkout stays pristine.
set(fw $ENV{IVVFCAM_FW_DIR})
set(srcs
    app_main.c
    ${fw}/src/platform/platform_console.c
    ${fw}/src/platform/platform_heartbeat.c
    ${fw}/src/platform/flash_guard.c
    )
set(incs . ${fw}/src/platform ${fw}/src/version $ENV{IVVFCAM_GEN_DIR})
armino_component_register(SRCS "${srcs}" INCLUDE_DIRS "${incs}")

# Flash write guard + CPU1 guard (SPEC-010-R002/R003/R005): redirect the listed SDK
# entry points to the refusing wrappers in flash_guard.c.  The list lives in
# guard_symbols.txt (check-image.py verifies the linked ELF against it).
file(STRINGS ${fw}/src/platform/guard_symbols.txt guard_lines REGEX "^[a-z_0-9]+$")
foreach(sym ${guard_lines})
    target_link_libraries(${COMPONENT_LIB} INTERFACE "-Wl,--wrap=${sym}")
endforeach()
