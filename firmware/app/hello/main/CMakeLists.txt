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

# Flash write guard (SPEC-010-R002/R003): redirect the SDK flash write/erase
# entry points to the refusing wrappers in flash_guard.c.  Keep this list equal
# to FLASH_GUARD_WRAPPED in flash_guard.h (check-image.py verifies the link).
foreach(sym bk_flash_write_bytes bk_flash_erase_sector bk_flash_erase_block
            bk_spec_flash_write_bytes bk_flash_partition_write)
    target_link_libraries(${COMPONENT_LIB} INTERFACE "-Wl,--wrap=${sym}")
endforeach()
