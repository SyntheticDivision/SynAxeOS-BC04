cmake_minimum_required(VERSION 3.16)

set(SRCS
    "main.c"
    "nvs_config.c"
    "pool_fields.c"
    "nvs_device.c"
    "work_queue.c"
    "system.c"
    "device.c"
    "api_helper.c"
    "statistic.c"
    "history.c"
    "network.c"
    "./http_server/http_server.c"
    "./http_server/api_auth.c"
    "./http_server/theme_api.c"
    "./self_test/self_test.c"
    "./tasks/stratum_task.c"
    "./tasks/stratum_poolb_task.c"
    "./tasks/create_jobs_task.c"
    "./tasks/asic_result_task.c"
    "./tasks/asic_task.c"
    "./tasks/health_maintennance.c"
    "./tasks/protocol_task.c"
    "./tasks/socket_api_task.c"
    "./tasks/influx_task.c"
    "./tasks/hashrate_monitor_task.c"
    "./tasks/ping_task.c"
    "./tasks/http_task.c"
)

set(INCLUDE_DIRS 
    "."
    "tasks"
    "self_test"
    "http_server"
    "../components/connect/include"
    "../components/dns_server/include"
    "../components/stratum/include"
    "../components/asic/include"
    "../components/bc_hal/include"
    "../components/protocol/include"
    "../components/influx/include"
)

set(PRIV_REQUIRES
    "app_update"
    "driver"
    "esp_app_format"
    "esp_event"
    "esp_http_server"
    "esp_http_client"
    "esp_netif"
    "esp_timer"
    "esp_wifi"
    "json"
    "nvs_flash"
    "spiffs"
    "vfs"
    "esp_driver_i2c"
    "spi_flash"
    "protocol"
    "esp_lcd"
    "esp-tls"
    "esp_eth"
    "bc_hal"
    "dual_pool"
# EMBED_FILES "http_server/recovery_page.html"
)

set(EMBED_FILES 
    "http_server/recovery_page.html"
)

# Every supported device module builds the same display stack. These were
# four near-identical copies of this block; they differed only in embedding
# secure/flash_encryption_key.bin, which was never part of the source
# release and is no longer referenced (see docs/OTA-FORMAT.md).
set(DISPLAY_MODULES "lotto" "DC02" "DC04" "BC01" "BC02" "BC04" "BC06" "BC08")

if("${CONFIG_DEVICE_MODULE}" IN_LIST DISPLAY_MODULES)
    message(STATUS "Device module: ${CONFIG_DEVICE_MODULE} (display stack enabled)")

    list(APPEND SRCS
        "./displays/images/ui_font_DigitalNumbers16.c"
        "./displays/images/ui_font_DigitalNumbers28.c"
        "./displays/images/ui_font_OpenSansBold13.c"
        "./displays/images/ui_font_OpenSansBold14.c"
        "./displays/images/ui_font_OpenSansBold24.c"
        "./displays/images/ui_font_OpenSansBold45.c"
        "./displays/images/ui_font_vt323_21.c"
        "./displays/images/ui_font_vt323_35.c"
        "./displays/lvgl_porting.c"
        "./displays/lv_input.c"
        "./displays/lvgl_screen.c"
        "./displays/images/themes/themes.c"
    )

    list(APPEND INCLUDE_DIRS
        "displays"
        "displays/images"
        "displays/images/themes"
    )

    list(APPEND PRIV_REQUIRES
        "lvgl"
        "esp_lcd"
    )

    include_directories("./displays")

    add_definitions(-DLV_LVGL_H_INCLUDE_SIMPLE)
else()
    message(STATUS "Device module: ${CONFIG_DEVICE_MODULE} (no display stack)")
endif()


idf_component_register(
    SRCS ${SRCS}
    INCLUDE_DIRS ${INCLUDE_DIRS}
    PRIV_REQUIRES ${PRIV_REQUIRES}
    EMBED_FILES   ${EMBED_FILES}
)

# The OTA container pad (docs/OTA-FORMAT.md). The updater needs it to read the
# shipping update format, but it is not kept in the source tree: it comes from
# a local file, ota-pad.hex at the top of the tree or wherever
# STAYOPEN_OTA_PAD_FILE points, and is turned into ota_pad.h here. Every
# published update image carries it; `python tools/ota_pad.py setup <image>`
# recovers it from one with no key. Only needed with the obfuscated container.
if(CONFIG_STAYOPEN_OTA_OBFUSCATED)
    # A relative path is taken from the top of the tree, as tools/ota_pad.py
    # takes it. The variable is read at configure time only: after changing
    # it, reconfigure.
    if(DEFINED ENV{STAYOPEN_OTA_PAD_FILE} AND NOT "$ENV{STAYOPEN_OTA_PAD_FILE}" STREQUAL "")
        get_filename_component(OTA_PAD_FILE "$ENV{STAYOPEN_OTA_PAD_FILE}" ABSOLUTE
                               BASE_DIR "${CMAKE_CURRENT_SOURCE_DIR}/..")
    else()
        get_filename_component(OTA_PAD_FILE "${CMAKE_CURRENT_SOURCE_DIR}/../ota-pad.hex" ABSOLUTE)
    endif()
    set(OTA_PAD_HELP
        "Create it once from any published update image (a release's -www-ota.bin):\n"
        "    python tools/ota_pad.py setup <update image>\n"
        "or set STAYOPEN_OTA_PAD_FILE. See tools/ota_pad.py and docs/OTA-FORMAT.md.")
    if(NOT EXISTS "${OTA_PAD_FILE}")
        message(FATAL_ERROR "No OTA pad file at ${OTA_PAD_FILE}.\n" ${OTA_PAD_HELP})
    endif()
    set_property(DIRECTORY APPEND PROPERTY CMAKE_CONFIGURE_DEPENDS "${OTA_PAD_FILE}")

    # Same rules as tools/ota_pad.py: hex digits, with # comments, spaces,
    # colons and commas ignored.
    file(READ "${OTA_PAD_FILE}" OTA_PAD_TEXT)
    string(REGEX REPLACE "#[^\n]*" "" OTA_PAD_TEXT "${OTA_PAD_TEXT}")
    string(REGEX REPLACE "[ \t\r\n:,]" "" OTA_PAD_TEXT "${OTA_PAD_TEXT}")
    if(NOT OTA_PAD_TEXT MATCHES "^[0-9A-Fa-f]+$")
        message(FATAL_ERROR "${OTA_PAD_FILE} is not hex.\n" ${OTA_PAD_HELP})
    endif()
    string(LENGTH "${OTA_PAD_TEXT}" OTA_PAD_DIGITS)
    if(NOT OTA_PAD_DIGITS EQUAL 32)
        message(FATAL_ERROR "${OTA_PAD_FILE} holds ${OTA_PAD_DIGITS} hex digits, not 32.\n" ${OTA_PAD_HELP})
    endif()
    # Well-formed is not enough: a wrong pad builds firmware and update
    # images that agree with each other and that no fielded miner accepts.
    # Same digest as PAD_SHA256 in tools/ota_pad.py, over the lowercase hex.
    string(TOLOWER "${OTA_PAD_TEXT}" OTA_PAD_TEXT)
    string(SHA256 OTA_PAD_DIGEST "${OTA_PAD_TEXT}")
    if(NOT OTA_PAD_DIGEST STREQUAL "bffe7b546cbf83af57db7be1c28381f490218c7dd0e607acfce8030d1d624ecc")
        message(FATAL_ERROR "${OTA_PAD_FILE} holds 16 bytes, but not the pad the miners use.\n" ${OTA_PAD_HELP})
    endif()
    string(REGEX REPLACE "([0-9a-f][0-9a-f])" "0x\\1, " OTA_PAD_BYTES "${OTA_PAD_TEXT}")

    set(OTA_PAD_DIR "${CMAKE_CURRENT_BINARY_DIR}/ota_pad")
    file(WRITE "${OTA_PAD_DIR}/ota_pad.h.tmp"
        "/* Generated from the local OTA pad file by main/CMakeLists.txt. Do not commit. */\n"
        "#pragma once\n"
        "#define OTA_PAD_BYTES { ${OTA_PAD_BYTES}}\n")
    # Copied only when it changes, so an untouched pad does not rebuild.
    configure_file("${OTA_PAD_DIR}/ota_pad.h.tmp" "${OTA_PAD_DIR}/ota_pad.h" COPYONLY)
    target_include_directories(${COMPONENT_LIB} PRIVATE "${OTA_PAD_DIR}")
    message(STATUS "OTA pad: ${OTA_PAD_FILE}")
endif()


set(WEB_SRC_DIR "${CMAKE_CURRENT_SOURCE_DIR}/http_server/axe-os")

if("$ENV{GITHUB_ACTIONS}" STREQUAL "true")
    message(STATUS "Running on GitHub Actions. Web ui will be prebuilt.")

    spiffs_create_partition_image(www ${WEB_SRC_DIR}/dist/axe-os FLASH_IN_PROJECT)
else()
    find_program(NPM_EXECUTABLE npm)
    if(EXISTS "${WEB_SRC_DIR}/dist/index.html")
        message(STATUS "Using the web UI already built at ${WEB_SRC_DIR}/dist")
        spiffs_create_partition_image(www ${WEB_SRC_DIR}/dist/ FLASH_IN_PROJECT)
    else()
        if(NOT NPM_EXECUTABLE)
            message(FATAL_ERROR "npm is not found! Please install it to proceed.")
        endif()

        ExternalProject_Add(
            web_ui_dist
            PREFIX ${CMAKE_BINARY_DIR}/web_ui_dist
            SOURCE_DIR ${WEB_SRC_DIR}
            DOWNLOAD_COMMAND ""
            CONFIGURE_COMMAND
                ${NPM_EXECUTABLE}  i
            USES_TERMINAL_BUILD true
            BUILD_COMMAND
                ${NPM_EXECUTABLE} run build
            INSTALL_COMMAND ""
            BUILD_ALWAYS OFF
            BUILD_IN_SOURCE TRUE
            BUILD_BYPRODUCTS
                "${WEB_SRC_DIR}/dist/index.html"
        )

        add_dependencies(${COMPONENT_LIB} web_ui_dist)

        spiffs_create_partition_image(www ${WEB_SRC_DIR}/dist/ FLASH_IN_PROJECT DEPENDS web_ui_dist)
    endif()
endif()
