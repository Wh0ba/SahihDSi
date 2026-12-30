#include "compact.h"
#include "book.h"
#include <limits.h>
#include <stdlib.h>
#include <string.h>
/*
 * Exact component atlas decoder. No font shaping or interpolation runs
 * on the console: each shape is a verbatim crop of the original rendered
 * 4bpp image. Max-compositing the bounded placements is lossless.
 */
#define CACHE_COUNT 128u
#define LARGE_COUNT 4u
#define CACHE_PIX 2048u
#define ATLAS_PREFIX_MAX (2u*1024u*1024u)
#define ATLAS_FIRST_PIXELS (512u*1024u)
typedef struct {uint32_t id;uint16_t w,h;uint8_t pix[CACHE_PIX];} CachedGlyph;
typedef struct {uint32_t id;uint16_t w,h;uint8_t pix[COMPACT_BYTES];} LargeGlyph;
static uint8_t scratch[COMPACT_BYTES];
static bool bytes_at(CompactAtlas*a,uint32_t off,void*buf,size_t len){
    if(off>a->file_size||len>a->file_size-off)return false;
    if(a->resident&&off<=a->resident_size&&len<=a->resident_size-off){memcpy(buf,a->resident+off,len);return true;}
    return !fseek(a->file,(long)off,SEEK_SET)&&fread(buf,1,len,a->file)==len;
}
void compact_close(CompactAtlas*a){if(a->file)fclose(a->file);free(a->resident);free(a->cache);free(a->large_cache);memset(a,0,sizeof *a);}
bool compact_open(CompactAtlas*a,const char*path){
    memset(a,0,sizeof *a);a->file=fopen(path,"rb");if(!a->file)return false;
    if(fseek(a->file,0,SEEK_END))goto fail;
    long n=ftell(a->file);if(n<12||(uint64_t)n>INT32_MAX)goto fail;a->file_size=(uint32_t)n;
    uint8_t head[12];if(!bytes_at(a,0,head,sizeof head)||rd32(head+4)!=1||memcmp(head,"ACMP",4))goto fail;
    a->component=true;a->count=rd32(head+8);
    if(!a->count||a->count>0xffffffu||12ull+12ull*a->count>a->file_size)goto fail;
    /* Prefer all descriptors plus half a MiB of early/frequent shapes.
     * Bound the allocation even for corrupt atlases; fall back to seeks on
     * memory-constrained/loaders. DS/DSi share this same safe path.
     */
    uint64_t want=12ull+12ull*a->count+ATLAS_FIRST_PIXELS;
    uint32_t prefix=want>ATLAS_PREFIX_MAX?ATLAS_PREFIX_MAX:(uint32_t)want;
    if(prefix>a->file_size)prefix=a->file_size;
    uint8_t*mem=malloc(prefix);
    if(mem){if(!bytes_at(a,0,mem,prefix)){free(mem);goto fail;}a->resident=mem;a->resident_size=prefix;}
    if(a->resident_size<a->file_size){
        a->cache=calloc(CACHE_COUNT,sizeof(CachedGlyph));if(a->cache)for(unsigned i=0;i<CACHE_COUNT;i++)((CachedGlyph*)a->cache)[i].id=UINT32_MAX;
        a->large_cache=calloc(LARGE_COUNT,sizeof(LargeGlyph));if(a->large_cache)for(unsigned i=0;i<LARGE_COUNT;i++)((LargeGlyph*)a->large_cache)[i].id=UINT32_MAX;
    }
    return true;
fail:compact_close(a);return false;
}
static bool glyph_info(CompactAtlas*a,uint32_t id,uint32_t*offset,uint32_t*length,unsigned*w,unsigned*h){
    uint8_t r[12];if(id>=a->count||!bytes_at(a,12u+12u*id,r,sizeof r))return false;
    *offset=rd32(r);*length=rd32(r+4);*w=rd16(r+8);*h=rd16(r+10);
    uint32_t pixels=(uint32_t)(*w)*(*h);
    return *w&&*h&&*w<=COMPACT_W&&*h<=COMPACT_H&&
      *offset>=12u+12u*a->count&&*offset<=a->file_size&&*length<=a->file_size-*offset&&
      *length==(pixels+1)/2u&&*length<=sizeof scratch;
}
static const uint8_t* glyph_data(CompactAtlas*a,uint32_t id,unsigned*w,unsigned*h){
    uint32_t offset,length;
    CachedGlyph*cache=a->cache?((CachedGlyph*)a->cache)+(id%CACHE_COUNT):NULL;
    LargeGlyph*large=a->large_cache?((LargeGlyph*)a->large_cache)+(id%LARGE_COUNT):NULL;
    if(cache&&cache->id==id){*w=cache->w;*h=cache->h;return cache->pix;}
    if(large&&large->id==id){*w=large->w;*h=large->h;return large->pix;}
    if(!glyph_info(a,id,&offset,&length,w,h))return NULL;
    if(a->resident&&offset<=a->resident_size&&length<=a->resident_size-offset)return a->resident+offset;
    if(cache&&length<=sizeof(cache->pix)){
        cache->id=UINT32_MAX;
        if(!bytes_at(a,offset,cache->pix,length))return NULL;
        cache->w=(uint16_t)*w;cache->h=(uint16_t)*h;cache->id=id;return cache->pix;
    }
    if(large&&length<=sizeof(large->pix)){
        large->id=UINT32_MAX;
        if(!bytes_at(a,offset,large->pix,length))return NULL;
        large->w=(uint16_t)*w;large->h=(uint16_t)*h;large->id=id;return large->pix;
    }
    if(!bytes_at(a,offset,scratch,length))return NULL;
    return scratch;
}
static __attribute__((optimize("O3"))) bool draw_component(CompactAtlas*a,uint8_t*dst,uint32_t id,unsigned x,unsigned y){
    unsigned w,h;const uint8_t*src=glyph_data(a,id,&w,&h);
    if(!src||x+w>COMPACT_W||y+h>COMPACT_H)return false;
    /* Large even-aligned frames and strokes use byte-parallel nibble max. */
    if(!((x|w)&1u)){
        for(unsigned j=0;j<h;j++){
            uint8_t*d=dst+((y+j)*COMPACT_W+x)/2;
            const uint8_t*s=src+j*w/2;
            for(unsigned i=0;i<w/2;i++){unsigned v=s[i];if(!v)continue;unsigned old=d[i];
                if(!old)d[i]=(uint8_t)v;
                else{unsigned lo=v&15u,hi=v&240u;d[i]=(uint8_t)((lo>(old&15u)?lo:old&15u)|(hi>(old&240u)?hi:old&240u));}
            }
        }
    }else for(unsigned j=0;j<h;j++){
        uint32_t di=(y+j)*COMPACT_W+x,si=j*w;
        for(unsigned i=0;i<w;i++,di++,si++){
            unsigned alpha=(src[si>>1]>>((si&1u)*4u))&15u;
            if(alpha){
                unsigned shift=(di&1u)*4u;uint8_t old=dst[di>>1];
                if(((old>>shift)&15u)<alpha)dst[di>>1]=(uint8_t)((old&~(15u<<shift))|(alpha<<shift));
            }
        }
    }return true;
}
bool compact_decode(CompactAtlas*a,const uint8_t*payload,size_t len,uint8_t*dst){
    if(len<4||!a->component)return false;
    unsigned count=rd16(payload),flags=rd16(payload+2);
    if(!count||count>COMPACT_CMD_MAX||flags)return false;
    size_t needed=4u+(size_t)count*5u;
    if(len!=needed)return false;
    memset(dst,0,COMPACT_BYTES);
    for(unsigned i=0;i<count;i++){
        const uint8_t*p=payload+4u+i*5u;
        uint32_t id=rd16(p)|((uint32_t)p[2]<<16);
        if(!draw_component(a,dst,id,p[3],p[4]))return false;
    }
    return true;
}
