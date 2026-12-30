#include "../source/book.h"
#include "../source/compact.h"
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
static uint8_t out[PAGE_BYTES];
static void make_atlas(const char*path){
    // Two exact components: 3x2 odd width with row-crossing nibble order;
    // 1x1 overlap to prove max, not OR. No padding between rows.
    uint8_t b[40]={0};memcpy(b,"ACMP",4);wr32(b+4,1);wr32(b+8,2);
    wr32(b+12,36);wr32(b+16,3);b[20]=3;b[22]=2;
    wr32(b+24,39);wr32(b+28,1);b[32]=1;b[34]=1;
    b[36]=0x21;b[37]=0x43;b[38]=0x65;b[39]=0x03;
    FILE*f=fopen(path,"wb");assert(f);assert(fwrite(b,1,sizeof b,f)==sizeof b);assert(fclose(f)==0);
}
static unsigned px(unsigned x,unsigned y){unsigned i=y*256+x;return(out[i>>1]>>((i&1)*4))&15;}
int main(void){
    char dir[]="/tmp/compact-test-XXXXXX";assert(mkdtemp(dir));char p[120];snprintf(p,sizeof p,"%s/atlas.bin",dir);make_atlas(p);
    CompactAtlas a;assert(compact_open(&a,p)&&a.component&&a.count==2);
    uint8_t cmd[]={2,0,0,0,0,0,0,5,7,1,0,0,5,7};
    assert(compact_decode(&a,cmd,sizeof cmd,out));
    assert(px(5,7)==3&&px(6,7)==2&&px(7,7)==3&&px(5,8)==4&&px(6,8)==5&&px(7,8)==6&&px(8,8)==0);
    assert(!compact_decode(&a,cmd,sizeof cmd-1,out));
    cmd[2]=1;assert(!compact_decode(&a,cmd,sizeof cmd,out));cmd[2]=0;
    cmd[7]=255;assert(!compact_decode(&a,cmd,sizeof cmd,out));cmd[7]=5;
    cmd[6]=1;assert(!compact_decode(&a,cmd,sizeof cmd,out));cmd[6]=0;
    // Corrupt descriptor after reopening ensures checked length/offset.
    compact_close(&a);FILE*f=fopen(p,"r+b");assert(f);assert(!fseek(f,12,SEEK_SET));uint8_t bad[]={255,255,255,127};assert(fwrite(bad,1,4,f)==4);fclose(f);
    assert(compact_open(&a,p));assert(!compact_decode(&a,cmd,sizeof cmd,out));compact_close(&a);
    unlink(p);rmdir(dir);puts("PASS compact odd-width rows, max overlap, bounds, truncation, u24 id and malformed atlas offset");return 0;
}
