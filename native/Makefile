BLOCKSDS ?= /opt/blocksds/core
BLOCKSDSEXT ?= /opt/blocksds/external
NAME := SahihDSi
GAME_ICON := icon.gif
GAME_TITLE := SahihDSi
GAME_SUBTITLE := Offline Arabic reader
GAME_AUTHOR := AbdulWahab Fanar
LIBDIRS := $(BLOCKSDS)/libs/libnds
LIBS := -lnds9
NITROFSDIR := nitrofs
override SOURCES_C := $(sort $(wildcard source/*.c))
include $(BLOCKSDS)/sys/default_makefiles/rom_arm9/Makefile
