#include "book.h"
#include <stdlib.h>
#include <string.h>
#include <limits.h>
uint16_t rd16(const uint8_t*p){return (uint16_t)p[0]|((uint16_t)p[1]<<8);}
uint32_t rd32(const uint8_t*p){return p[0]|((uint32_t)p[1]<<8)|((uint32_t)p[2]<<16)|((uint32_t)p[3]<<24);}
void wr32(uint8_t*p,uint32_t n){p[0]=n;p[1]=n>>8;p[2]=n>>16;p[3]=n>>24;}
uint32_t fnv(uint32_t state,const void*ptr,size_t n){const uint8_t*p=ptr;while(n--)state=(state^*p++)*16777619u;return state;}
bool lz10(const uint8_t*src,size_t len,uint8_t*dst,size_t cap){
    if(len<4||src[0]!=0x10||(((uint32_t)src[1])|((uint32_t)src[2]<<8)|((uint32_t)src[3]<<16))!=cap)return false;
    size_t i=4,o=0;
    while(o<cap){if(i>=len)return false;uint8_t flags=src[i++];
        for(unsigned n=0;n<8&&o<cap;n++,flags<<=1){
            if(flags&0x80){if(i+2>len)return false;unsigned a=src[i++],b=src[i++],count=(a>>4)+3,back=((a&15)<<8|b)+1;
                if(back>o||count>cap-o)return false;
                while(count--){dst[o]=dst[o-back];o++;}
            }else {if(i>=len)return false;dst[o++]=src[i++];}
        }
    }return true;
}
static long fsize(FILE*f){if(fseek(f,0,SEEK_END))return -1;return ftell(f);}
static bool at(FILE*f,uint64_t offset,void*buf,size_t n){return offset<=LONG_MAX&&!fseek(f,(long)offset,SEEK_SET)&&fread(buf,1,n,f)==n;}
void book_close(Book*b){if(b->index)fclose(b->index);if(b->pages)fclose(b->pages);if(b->nav)fclose(b->nav);if(b->labels)fclose(b->labels);if(b->numbers)fclose(b->numbers);compact_close(&b->atlas);memset(b,0,sizeof *b);}
bool book_open(Book*b,const char*idx,const char*pages,const char*nav,const char*labels,const char*numbers,uint32_t tag){
    memset(b,0,sizeof *b);b->index=fopen(idx,"rb");b->pages=fopen(pages,"rb");b->nav=fopen(nav,"rb");b->labels=fopen(labels,"rb");b->numbers=fopen(numbers,"rb");b->tag=tag;
    if(!b->index||!b->pages||!b->nav||!b->labels||!b->numbers)goto fail;
    uint8_t head[20]; if(!at(b->index,0,head,12)||rd32(head+4)!=1)goto fail;
    if(!memcmp(head,"ACDI",4))b->compact=true;else if(memcmp(head,"ARDI",4))goto fail;
    b->count=rd32(head+8); if(!b->count||b->count>PAGE_MAX||(uint64_t)fsize(b->index)!=12ull+16ull*b->count)goto fail;
    long n=fsize(b->pages); if(n<=0)goto fail;b->pages_size=(uint32_t)n;
    if(!at(b->nav,0,head,20)||memcmp(head,"ARNV",4)||rd32(head+4)!=1)goto fail;
    b->books=rd32(head+8);b->chapters=rd32(head+12);b->records=rd32(head+16);
    if(!b->books||b->books>65535u||!b->chapters||b->chapters>65535u||!b->records||b->records>b->count||
       (uint64_t)fsize(b->nav)!=20ull+16ull*b->books+20ull*b->chapters+16ull*b->records||
       (uint64_t)fsize(b->labels)!=(uint64_t)(b->books+b->chapters)*LABEL_BYTES)goto fail;
    if(!at(b->numbers,0,head,12)||memcmp(head,"ARNO",4)||rd32(head+4)!=1)goto fail;
    b->number_count=rd32(head+8);if(b->number_count>b->records||(uint64_t)fsize(b->numbers)!=12ull+12ull*b->number_count)goto fail;
    if(b->compact){
        char path[512];size_t base=0;const char*slash=strrchr(idx,'/');
        if(slash)base=(size_t)(slash-idx)+1;
        if(base+sizeof("atlas.bin")>sizeof(path))goto fail;
        memcpy(path,idx,base);memcpy(path+base,"atlas.bin",sizeof("atlas.bin"));
        if(!compact_open(&b->atlas,path))goto fail;
    }
    return true;
fail:book_close(b);return false;
}
bool book_get_page(Book*b,uint32_t p,Page*out){
    uint8_t r[16];if(p>=b->count||!at(b->index,12ull+16ull*p,r,sizeof r))return false;
    out->offset=rd32(r);out->size=rd32(r+4);out->book=rd16(r+8);out->chapter=rd16(r+10);out->record=rd32(r+12);
    return out->book&&out->book<=b->books&&out->chapter&&out->chapter<=b->chapters&&out->record&&out->record<=b->records&&out->size>=4&&out->size<=COMP_MAX&&out->offset<=b->pages_size&&out->size<=b->pages_size-out->offset;
}
bool book_read(Book*b,uint32_t p,uint8_t*out,uint8_t*comp,Page*meta){
    if(!book_get_page(b,p,meta))return false;
    return at(b->pages,meta->offset,comp,meta->size)&&(b->compact?compact_decode(&b->atlas,comp,meta->size,out):lz10(comp,meta->size,out,PAGE_BYTES));
}
bool book_info(Book*b,uint32_t id,BookInfo*out){
    uint8_t r[16];if(!id||id>b->books||!at(b->nav,20ull+16ull*(id-1),r,sizeof r))return false;
    out->first_page=rd32(r);out->first_chapter=rd32(r+4);out->chapter_count=rd32(r+8);out->label=rd32(r+12);
    return out->first_page<b->count&&out->first_chapter&&out->first_chapter<=b->chapters&&out->chapter_count&&out->chapter_count<=b->chapters-out->first_chapter+1&&out->label<b->books+b->chapters;
}
bool chapter_info(Book*b,uint32_t id,ChapterInfo*out){
    uint8_t r[20];if(!id||id>b->chapters||!at(b->nav,20ull+16ull*b->books+20ull*(id-1),r,sizeof r))return false;
    out->first_page=rd32(r);out->first_record=rd32(r+4);out->record_count=rd32(r+8);out->book=rd32(r+12);out->label=rd32(r+16);
    return out->first_page<b->count&&out->first_record&&out->first_record<=b->records&&out->record_count&&out->record_count<=b->records-out->first_record+1&&out->book&&out->book<=b->books&&out->label<b->books+b->chapters;
}
bool record_info(Book*b,uint32_t id,RecordInfo*out){
    uint8_t r[16];if(!id||id>b->records||!at(b->nav,20ull+16ull*b->books+20ull*b->chapters+16ull*(id-1),r,sizeof r))return false;
    out->first_page=rd32(r);out->page_count=rd32(r+4);out->book=rd32(r+8);out->chapter=rd32(r+12);
    return out->first_page<b->count&&out->page_count&&out->page_count<=b->count-out->first_page&&out->book&&out->book<=b->books&&out->chapter&&out->chapter<=b->chapters;
}
bool book_label(Book*b,uint32_t label,uint8_t*out){return label<b->books+b->chapters&&at(b->labels,(uint64_t)label*LABEL_BYTES,out,LABEL_BYTES);}

static bool number_row(Book*b,uint32_t n,uint32_t*r){
    uint8_t raw[12];if(n>=b->number_count||!at(b->numbers,12ull+12ull*n,raw,12))return false;
    for(unsigned k=0;k<3;k++)r[k]=rd32(raw+4*k);
    return r[0]&&r[0]<=b->books&&r[1]&&r[2]&&r[2]<=b->records;
}
uint32_t source_find(Book*b,uint32_t id,uint32_t num){
    uint32_t low=0,high=b->number_count,r[3];
    while(low<high){uint32_t mid=low+(high-low)/2;if(!number_row(b,mid,r))return 0;
        if(r[0]<id||(r[0]==id&&r[1]<num))low=mid+1;else high=mid;}
    if(number_row(b,low,r)&&r[0]==id&&r[1]==num){RecordInfo ri;if(record_info(b,r[2],&ri)&&ri.book==id)return r[2];}
    return 0;
}
uint32_t source_max(Book*b,uint32_t id){
    uint32_t low=0,high=b->number_count,r[3];
    while(low<high){uint32_t mid=low+(high-low)/2;if(!number_row(b,mid,r))return 0;if(r[0]<=id)low=mid+1;else high=mid;}
    if(low&&number_row(b,low-1,r)&&r[0]==id)return r[1];
    return 0;
}
