# Host tests for the pure C modules (wifi.txt parser, discovery responders).
# Plain gcc, no framework.  `make` builds and runs everything twice: strict warnings, and with
# AddressSanitizer + UndefinedBehaviorSanitizer.  Run from this directory (tests read vectors/).
CC ?= gcc
SRC := ../src
CFLAGS := -std=c11 -Wall -Wextra -Werror -Wpedantic -I$(SRC)/provision -I$(SRC)/discovery -I.
SAN := -fsanitize=address,undefined -fno-sanitize-recover=all -g
BUILD := build

all: run run-san

$(BUILD):
	mkdir -p $(BUILD)

$(BUILD)/test_wifi_txt: test_wifi_txt.c $(SRC)/provision/wifi_txt.c $(SRC)/provision/wifi_txt.h check.h | $(BUILD)
	$(CC) $(CFLAGS) -o $@ test_wifi_txt.c $(SRC)/provision/wifi_txt.c

$(BUILD)/test_discovery: test_discovery.c $(SRC)/discovery/discovery.c $(SRC)/discovery/discovery.h check.h | $(BUILD)
	$(CC) $(CFLAGS) -o $@ test_discovery.c $(SRC)/discovery/discovery.c

$(BUILD)/test_wifi_txt_san: test_wifi_txt.c $(SRC)/provision/wifi_txt.c check.h | $(BUILD)
	$(CC) $(CFLAGS) $(SAN) -o $@ test_wifi_txt.c $(SRC)/provision/wifi_txt.c

$(BUILD)/test_discovery_san: test_discovery.c $(SRC)/discovery/discovery.c check.h | $(BUILD)
	$(CC) $(CFLAGS) $(SAN) -o $@ test_discovery.c $(SRC)/discovery/discovery.c

run: $(BUILD)/test_wifi_txt $(BUILD)/test_discovery
	$(BUILD)/test_wifi_txt
	$(BUILD)/test_discovery

run-san: $(BUILD)/test_wifi_txt_san $(BUILD)/test_discovery_san
	$(BUILD)/test_wifi_txt_san
	$(BUILD)/test_discovery_san

clean:
	rm -rf $(BUILD)

.PHONY: all run run-san clean
