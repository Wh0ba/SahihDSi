#include "../source/book.h"
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
static uint8_t comp1[COMP_MAX],comp2[COMP_MAX],a[PAGE_BYTES],b[PAGE_BYTES];
static bool load(Book*book,const char*dir){
    char idx[512],payload[512],nav[512],labels[512],nums[512];
    snprintf(idx,sizeof idx,"%s/index.bin",dir);snprintf(payload,sizeof payload,"%s/pages.bin",dir);
    snprintf(nav,sizeof nav,"%s/nav.bin",dir);snprintf(labels,sizeof labels,"%s/labels.bin",dir);snprintf(nums,sizeof nums,"%s/numbers.bin",dir);
    return book_open(book,idx,payload,nav,labels,nums,1);
}
int main(int argc,char**argv){
    assert(argc==3);Book original,compact;assert(load(&original,argv[1]));assert(load(&compact,argv[2]));
    assert(!original.compact&&compact.compact&&compact.atlas.component);
    assert(original.count==compact.count&&original.books==compact.books&&original.chapters==compact.chapters&&original.records==compact.records);
    clock_t t=clock();
    for(uint32_t i=0;i<original.count;i++){
        Page pa,pb;assert(book_read(&original,i,a,comp1,&pa));assert(book_read(&compact,i,b,comp2,&pb));
        assert(pa.book==pb.book&&pa.chapter==pb.chapter&&pa.record==pb.record);
        if(memcmp(a,b,PAGE_BYTES)){fprintf(stderr,"Mismatch on page %lu\n",(unsigned long)i);return 1;}
    }
    printf("PASS %lu / %lu pages identical packed 4bpp and book/chapter/record indexes (%.2f s host)\n",(unsigned long)original.count,(unsigned long)compact.count,(double)(clock()-t)/CLOCKS_PER_SEC);
    book_close(&original);book_close(&compact);return 0;
}
