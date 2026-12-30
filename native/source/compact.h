#pragma once
#include <stdint.h>
#include <stddef.h>
#include <stdio.h>
#include <stdbool.h>
#define COMPACT_W 256u
#define COMPACT_H 192u
#define COMPACT_BYTES (COMPACT_W*COMPACT_H/2u)
#define COMPACT_ATLAS_RAM_LIMIT (1024u*1024u)
#define COMPACT_GLYPH_MAX COMPACT_BYTES
#define COMPACT_CMD_MAX 4096u
typedef struct {
    FILE *file;
    uint8_t *resident;
    void *cache;
    void *large_cache;
    uint32_t resident_size;
    bool component;
    uint32_t file_size,count;
} CompactAtlas;
bool compact_open(CompactAtlas*a,const char*path);
void compact_close(CompactAtlas*a);
bool compact_decode(CompactAtlas*a,const uint8_t*payload,size_t len,uint8_t*dst);
