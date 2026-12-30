#pragma once
#include <stdint.h>
#include <stddef.h>
#include <stdio.h>
#include <stdbool.h>
#include "compact.h"
#define PAGE_PIXELS (256u*192u)
#define PAGE_BYTES (PAGE_PIXELS/2u)
#define COMP_MAX (32u*1024u)
#define PAGE_MAX 1000000u
#define LABEL_W 200u
#define LABEL_H 28u
#define LABEL_BYTES (LABEL_W*LABEL_H/2u)
typedef struct {uint32_t offset,size;uint16_t book,chapter;uint32_t record;} Page;
typedef struct {FILE *index,*pages,*nav,*labels,*numbers;uint32_t count,books,chapters,records,pages_size,tag,number_count;bool compact;CompactAtlas atlas;} Book;
typedef struct {uint32_t first_page,first_chapter,chapter_count,label;} BookInfo;
typedef struct {uint32_t first_page,first_record,record_count,book,label;} ChapterInfo;
typedef struct {uint32_t first_page,page_count,book,chapter;} RecordInfo;
uint16_t rd16(const uint8_t *p);
uint32_t rd32(const uint8_t *p);
void wr32(uint8_t*p,uint32_t n);
uint32_t fnv(uint32_t state,const void *ptr,size_t n);
bool lz10(const uint8_t *src,size_t len,uint8_t *dst,size_t cap);
bool book_open(Book*b,const char*index_path,const char*pages_path,const char*nav_path,const char*label_path,const char*number_path,uint32_t tag);
bool book_get_page(Book*b,uint32_t p,Page*out);
bool book_read(Book*b,uint32_t p,uint8_t*out,uint8_t*comp,Page*meta);
bool book_info(Book*b,uint32_t id,BookInfo*out);
bool chapter_info(Book*b,uint32_t id,ChapterInfo*out);
bool record_info(Book*b,uint32_t id,RecordInfo*out);
bool book_label(Book*b,uint32_t label,uint8_t*out);
uint32_t source_max(Book*b,uint32_t id);
uint32_t source_find(Book*b,uint32_t id,uint32_t num);
void book_close(Book*b);
