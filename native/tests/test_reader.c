#include "../source/book.h"
#include "../source/state.h"
#include <stdlib.h>
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>
#include <sys/stat.h>
static uint8_t comp[COMP_MAX],out[PAGE_BYTES],label[LABEL_BYTES];
static void test_lz(void){
    uint8_t literal[]={0x10,3,0,0,0,1,2,3};uint8_t dst[3];
    assert(lz10(literal,sizeof literal,dst,sizeof dst));assert(dst[0]==1&&dst[1]==2&&dst[2]==3);
    assert(!lz10(literal,sizeof literal-1,dst,sizeof dst));uint8_t badback[]={0x10,3,0,0,0x80,0,0};
    assert(!lz10(badback,sizeof badback,dst,sizeof dst));uint8_t repeated[]={0x10,6,0,0,0x40,0xab,0x20,0x00};uint8_t dst2[6];
    assert(lz10(repeated,sizeof repeated,dst2,sizeof dst2));for(unsigned i=0;i<6;i++)assert(dst2[i]==0xab);
}
static void test_state(void){
    const uint32_t tag=0x41420304;ReaderState orig={.seq=55,.page=24,.bookmark=79,.night=true},s;uint8_t raw[32];state_encode(&orig,tag,raw);
    assert(state_decode(&s,tag,100,raw));assert(s.seq==55&&s.page==24&&s.bookmark==79&&s.night);
    raw[12]^=1;assert(!state_decode(&s,tag,100,raw));raw[12]^=1;assert(!state_decode(&s,tag+1,100,raw));assert(!state_decode(&s,tag,20,raw));
    char path[]="/tmp/ards-test-XXXXXX";assert(mkdtemp(path));s=orig;assert(state_save(path,tag,&s));assert(s.seq==56);
    s.page=30;assert(state_save(path,tag,&s));assert(s.seq==57);assert(state_load(path,tag,100,&s)&&s.seq==57&&s.page==30);
    char name[128];snprintf(name,sizeof name,"%s/reader.b",path);FILE*f=fopen(name,"wb");assert(f);fputc(1,f);fclose(f);
    assert(state_load(path,tag,100,&s)&&s.seq==56&&s.page==24);unlink(name);snprintf(name,sizeof name,"%s/reader.a",path);unlink(name);rmdir(path);
}
static void test_book(const char*idx,const char*pages,const char*nav,const char*labels,const char*numbers){
    Book b;assert(book_open(&b,idx,pages,nav,labels,numbers,1));
    uint32_t expected_ch=1,expected_rec=1,expected_page=0;
    for(uint32_t bk=1;bk<=b.books;bk++){
        BookInfo bi;assert(book_info(&b,bk,&bi));assert(bi.first_chapter==expected_ch&&bi.first_page==expected_page);
        assert(book_label(&b,bi.label,label));unsigned has=0;for(size_t x=0;x<LABEL_BYTES;x++)has|=label[x];assert(has);
        for(uint32_t ch=bi.first_chapter;ch<bi.first_chapter+bi.chapter_count;ch++){
            ChapterInfo ci;assert(chapter_info(&b,ch,&ci));assert(ci.book==bk&&ci.first_record==expected_rec&&ci.first_page==expected_page);
            assert(book_label(&b,ci.label,label));has=0;for(size_t x=0;x<LABEL_BYTES;x++)has|=label[x];assert(has);
            for(uint32_t r=ci.first_record;r<ci.first_record+ci.record_count;r++){
                RecordInfo ri;assert(record_info(&b,r,&ri));assert(ri.book==bk&&ri.chapter==ch&&ri.first_page==expected_page);
                for(uint32_t p=ri.first_page;p<ri.first_page+ri.page_count;p++){Page meta;assert(book_read(&b,p,out,comp,&meta));assert(meta.book==bk&&meta.chapter==ch&&meta.record==r);
                    unsigned ink=0,white=0;for(size_t n=0;n<PAGE_BYTES;n++){ink+=(out[n]&15)>0;ink+=(out[n]>>4)>0;white+=(out[n]&15)==0;white+=(out[n]>>4)==0;}
                    assert(ink>10&&white>100);expected_page++;
                }expected_rec++;
            }expected_ch++;
        }
    }
    assert(expected_ch==b.chapters+1&&expected_rec==b.records+1&&expected_page==b.count);
    unsigned checked=0;
    for(uint32_t bk=1;bk<=b.books;bk++){uint32_t max=source_max(&b,bk);
        for(uint32_t i=1;i<=max;i++){uint32_t ord=source_find(&b,bk,i);if(ord){RecordInfo ri;assert(record_info(&b,ord,&ri)&&ri.book==bk);checked++;}}
        assert(!source_find(&b,bk,max+1));
    }
    assert(checked==b.number_count);
    Page p;assert(!book_read(&b,b.count,out,comp,&p));
    printf("PASS native reader: %lu books, %lu chapters, %lu entries, %lu pages decoded\n",(unsigned long)b.books,(unsigned long)b.chapters,(unsigned long)b.records,(unsigned long)b.count);
    book_close(&b);
}
int main(int argc,char**argv){test_lz();test_state();if(argc==6)test_book(argv[1],argv[2],argv[3],argv[4],argv[5]);puts("PASS LZ10 and alternating bookmark fallback");return 0;}
