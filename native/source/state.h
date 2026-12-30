#pragma once
#include <stdint.h>
#include <stdbool.h>
typedef struct {uint32_t seq,page,bookmark;bool night;} ReaderState;
bool state_decode(ReaderState*s,uint32_t tag,uint32_t count,const uint8_t raw[32]);
void state_encode(const ReaderState*s,uint32_t tag,uint8_t raw[32]);
bool state_load(const char*dir,uint32_t tag,uint32_t count,ReaderState*s);
bool state_save(const char*dir,uint32_t tag,ReaderState*s);
