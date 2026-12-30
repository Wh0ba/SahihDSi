#include "state.h"
#include "book.h"
#include <string.h>
#include <stdio.h>

bool state_decode(ReaderState*s,uint32_t tag,uint32_t count,const uint8_t raw[32]){
    if(memcmp(raw,"QDSR",4)||rd32(raw+4)!=1||rd32(raw+8)!=tag||rd32(raw+28)!=fnv(2166136261u,raw,28))return false;
    uint32_t page=rd32(raw+16),mark=rd32(raw+20),night=rd32(raw+24);
    if(page>=count||(mark>=count&&mark!=UINT32_MAX)||night>1)return false;
    s->seq=rd32(raw+12);s->page=page;s->bookmark=mark;s->night=night;return true;
}
void state_encode(const ReaderState*s,uint32_t tag,uint8_t raw[32]){
    memcpy(raw,"QDSR",4);wr32(raw+4,1);wr32(raw+8,tag);wr32(raw+12,s->seq);wr32(raw+16,s->page);wr32(raw+20,s->bookmark);wr32(raw+24,s->night?1:0);wr32(raw+28,fnv(2166136261u,raw,28));
}
static bool slot(const char*dir,unsigned which,uint32_t tag,uint32_t count,ReaderState*s){
    char path[128];snprintf(path,sizeof path,"%s/reader.%c",dir,which?'b':'a');
    FILE*f=fopen(path,"rb");if(!f)return false;uint8_t raw[32];bool good=fread(raw,1,sizeof raw,f)==sizeof raw&&fgetc(f)==EOF&&state_decode(s,tag,count,raw);fclose(f);return good;
}
bool state_load(const char*dir,uint32_t tag,uint32_t count,ReaderState*s){
    ReaderState a,b;bool x=slot(dir,0,tag,count,&a),y=slot(dir,1,tag,count,&b);
    if(!x&&!y)return false;
    *s=!x?b:!y?a:((int32_t)(b.seq-a.seq)>0)?b:a;return true;
}
bool state_save(const char*dir,uint32_t tag,ReaderState*s){
    ReaderState next=*s;next.seq++;
    unsigned which=next.seq&1u;
    char path[128];snprintf(path,sizeof path,"%s/reader.%c",dir,which?'b':'a');
    uint8_t raw[32];state_encode(&next,tag,raw);FILE*f=fopen(path,"wb");if(!f)return false;
    bool good=fwrite(raw,1,sizeof raw,f)==sizeof raw; if(fflush(f))good=false; if(fclose(f))good=false;
    if(good)*s=next;
    return good;
}
