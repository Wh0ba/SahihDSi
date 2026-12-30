/* Offline Arabic corpus reader, original interface. */
#include <nds.h>
#include <filesystem.h>
#include <fat.h>
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <stdbool.h>
#include <string.h>
#include <sys/stat.h>
#include <errno.h>
#include "book.h"
#include "state.h"
#include "ui_font.h"
#include "arabic_ui.h"
#include "app.h"
#include "app_generated.h"

#define W 256
#define H 192
#define RGB(r,g,b) ((uint16_t)(0x8000u|((r)&31u)|(((g)&31u)<<5)|(((b)&31u)<<10)))
#define ARRAY_LEN(a) (sizeof(a)/sizeof((a)[0]))
typedef struct {const uint8_t *p,*width;unsigned maxw,height;} Font;
static const Font fonts[]={{small_pix,small_width,SMALL_MAXW,SMALL_HEIGHT},{body_pix,body_width,BODY_MAXW,BODY_HEIGHT},{strong_pix,strong_width,STRONG_MAXW,STRONG_HEIGHT},{headline_pix,headline_width,HEADLINE_MAXW,HEADLINE_HEIGHT}};
enum {F_SMALL,F_BODY,F_BOLD,F_LARGE};
typedef enum {READ, BOOKS, CHAPTERS, RECORDS, JUMP, MORE, ABOUT} Screen;
enum {AR_NEXT, AR_PREV, AR_BOOKS, AR_CHAPS, AR_SAVE, AR_MARK, AR_MORE, AR_HISN, AR_RECORDS, AR_TOPICS, AR_SAHIH, AR_WAQF};
static uint16_t topbuf[W*H],botbuf[W*H];
static uint8_t packed[PAGE_BYTES],comp[COMP_MAX],labelbuf[LABEL_BYTES];
static u16 *vram_top,*vram_bot;
static Book book;
static Page current_meta;
static RecordInfo current_record;
static ChapterInfo current_chapter;
static ReaderState rs={.bookmark=UINT32_MAX};
static uint32_t current=UINT32_MAX;
static bool page_good=false,autoplay_dirty=false,storage=false,bottom_dirty=true;
static char save_dir[64],hint[64]="";
static unsigned save_delay=0,hint_time=0;
static Screen screen=READ,back_to=READ;
static uint32_t selected=0,group=0,list_start=1,list_count=0,jump_no=1;
static unsigned more_row=0;
static uint32_t active_book=1,active_chapter=1,jump_max=1;
static bool source_jump=false;
static uint16_t paper,ink,panel,border,teal,subtext,highlight,accent,teal_hi;
static uint16_t blend(uint16_t a,uint16_t b,unsigned alpha){
    if(!alpha)return a;
    if(alpha>=15)return b;
    unsigned red=((a&31)*(15-alpha)+(b&31)*alpha+7)/15;
    unsigned green=(((a>>5)&31)*(15-alpha)+((b>>5)&31)*alpha+7)/15;
    unsigned blue=(((a>>10)&31)*(15-alpha)+((b>>10)&31)*alpha+7)/15;
    return RGB(red,green,blue);
}
static void palette(void){
    if(rs.night){paper=RGB(2,5,6);ink=RGB(29,28,22);panel=RGB(5,9,10);border=RGB(10,14,13);
        teal=RGB(4,12,11);subtext=RGB(19,22,20);highlight=RGB(8,17,15);accent=RGB(29,24,12);teal_hi=RGB(8,16,14);}
    else{paper=RGB(31,30,27);ink=RGB(3,7,6);panel=RGB(29,29,25);border=RGB(23,25,20);
        teal=RGB(3,11,10);subtext=RGB(10,15,12);highlight=RGB(25,28,22);accent=RGB(31,26,15);teal_hi=RGB(5,15,13);}
}
static void rect(uint16_t*buf,int x,int y,int w,int h,uint16_t c){
    if(x<0){w+=x;x=0;}if(y<0){h+=y;y=0;}if(x+w>W)w=W-x;if(y+h>H)h=H-y;
    if(w<=0||h<=0)return;
    for(int j=y;j<y+h;j++)for(int i=x;i<x+w;i++)buf[j*W+i]=c;
}
static void box(int x,int y,int w,int h,uint16_t color){
    rect(botbuf,x,y,w,h,border);rect(botbuf,x+1,y+1,w-2,h-2,color);
}
static void glyph(uint16_t*buf,int x,int y,const uint8_t *p,unsigned w,unsigned h,unsigned stride,uint16_t col){
    for(unsigned j=0;j<h;j++){int by=y+(int)j;if(by<0||by>=H)continue;
        for(unsigned i=0;i<w;i++){int bx=x+(int)i;if(bx<0||bx>=W)continue;unsigned a=p[j*stride+i];if(a)buf[by*W+bx]=blend(buf[by*W+bx],col,a);}
    }
}
static int measure(unsigned f,const char*s){
    const Font*font=&fonts[f];int w=0;for(;*s;s++){unsigned c=(unsigned char)*s;if(c<32||c>126)c='?';w+=font->width[c-32];}return w;
}
static void txt(uint16_t*buf,unsigned f,int x,int y,const char*s,uint16_t col){
    const Font*font=&fonts[f];
    for(;*s;s++){unsigned c=(unsigned char)*s;if(c<32||c>126)c='?';c-=32;glyph(buf,x,y,font->p+c*font->maxw*font->height,font->maxw,font->height,font->maxw,col);x+=font->width[c];if(x>=W)return;}
}
static void center(unsigned f,int cx,int y,const char*s,uint16_t col){
    txt(botbuf,f,cx-measure(f,s)/2,y,s,col);
}
static void ar(unsigned id,int cx,int cy,uint16_t col){
    if(id>=ARRAY_LEN(arabic_glyph))return;
    const ArabicGlyph *g=&arabic_glyph[id];
    glyph(botbuf,cx-(int)g->w/2,cy-(int)g->h/2,arabic_pix+g->off,g->w,g->h,g->w,col);
}
static void blit(uint16_t*src,uint16_t*dst){DC_FlushRange(src,PAGE_PIXELS*sizeof(uint16_t));dmaCopy(src,dst,PAGE_PIXELS*sizeof(uint16_t));}
static void label_draw(uint32_t label,int x,int y,uint16_t color){
    if(!book_label(&book,label,labelbuf))return;
    for(unsigned j=0;j<LABEL_H;j++)for(unsigned i=0;i<LABEL_W;i++){
        int bx=x+(int)i,by=y+(int)j;
        if(bx<0||bx>=W||by<0||by>=H)continue;
        unsigned off=j*LABEL_W+i,alpha=(labelbuf[off/2]>>(4*(off&1)))&15;
        if(alpha)botbuf[by*W+bx]=blend(botbuf[by*W+bx],color,alpha);
    }
}
static void top_render(void){
    if(page_good){uint16_t ramp[16];for(unsigned i=0;i<16;i++)ramp[i]=blend(paper,ink,i);
        for(unsigned i=0;i<PAGE_BYTES;i++){uint8_t p=packed[i];topbuf[2*i]=ramp[p&15];topbuf[2*i+1]=ramp[p>>4];}
    }else{rect(topbuf,0,0,W,H,paper);txt(topbuf,F_LARGE,16,71,APP_TITLE,ink);txt(topbuf,F_BODY,16,100,"Opening offline text ...",subtext);}
    swiWaitForVBlank();blit(topbuf,vram_top);
}
static void top_error(const char*line){
    rect(topbuf,0,0,W,H,paper);txt(topbuf,F_LARGE,16,60,APP_TITLE,ink);txt(topbuf,F_BOLD,16,91,"Unable to open text.",ink);txt(topbuf,F_SMALL,16,112,line,subtext);
    swiWaitForVBlank();blit(topbuf,vram_top);
}
static void sethint(const char*s){snprintf(hint,sizeof hint,"%s",s);hint_time=150;bottom_dirty=true;}
static void schedule_save(void){autoplay_dirty=true;save_delay=120;}
static bool valid_dir(const char*path){
    struct stat st;if(stat(path,&st)==0)return S_ISDIR(st.st_mode);
    if(errno!=ENOENT||mkdir(path,0777)!=0)return false;
    return stat(path,&st)==0&&S_ISDIR(st.st_mode);
}
static void init_storage(void){
    if(!fatInitDefault())return;
    const char*roots[]={"sd:/","fat:/"};
    for(unsigned i=0;i<ARRAY_LEN(roots);i++){char parent[48];
        snprintf(parent,sizeof parent,"%sdata",roots[i]);if(!valid_dir(parent))continue;
        snprintf(save_dir,sizeof save_dir,"%sdata/" APP_SAVE_FOLDER,roots[i]);if(!valid_dir(save_dir))continue;
        storage=true;break;
    }
    if(storage)state_load(save_dir,book.tag,book.count,&rs);
}
static void save_now(bool report){
    if(!autoplay_dirty&&!report)return;
    if(!storage){if(report)sethint("Saved for this session (no SD)");autoplay_dirty=false;return;}
    if(state_save(save_dir,book.tag,&rs)){autoplay_dirty=false;if(report)sethint("Reading position saved to SD");}
    else{autoplay_dirty=false;sethint("SD save unavailable");}
}
static void setpage(uint32_t p){
    if(p>=book.count)return;
    if(current==p&&page_good){screen=READ;bottom_dirty=true;return;}
    Page meta;RecordInfo ri;ChapterInfo ci;
    if(book_read(&book,p,packed,comp,&meta)&&record_info(&book,meta.record,&ri)&&chapter_info(&book,meta.chapter,&ci)&&
        p>=ri.first_page&&p-ri.first_page<ri.page_count&&ri.book==meta.book&&ri.chapter==meta.chapter&&ci.book==meta.book){
        current_meta=meta;current_record=ri;current_chapter=ci;rs.page=current=p;page_good=true;screen=READ;top_render();schedule_save();bottom_dirty=true;
    }else{page_good=false;top_error("Check ROM / SD and reopen.");sethint("Page read failed");bottom_dirty=true;}
}
static void turn(bool next){
    if(next){if(rs.page+1<book.count)setpage(rs.page+1);else sethint("End of collection");}
    else{if(rs.page)setpage(rs.page-1);else sethint("Beginning of collection");}
}
static void toggle_night(void){rs.night=!rs.night;palette();if(page_good)top_render();schedule_save();bottom_dirty=true;}
static void mark(void){if(!page_good)return;rs.bookmark=rs.page;autoplay_dirty=true;save_now(true);bottom_dirty=true;}
static void go_mark(void){if(rs.bookmark!=UINT32_MAX)setpage(rs.bookmark);else sethint("No bookmark. Tap Save first.");}
static void set_list(Screen sc,uint32_t first,uint32_t count,uint32_t choice,Screen from){
    if(!count)return;
    screen=sc;back_to=from;list_start=first;list_count=count;
    selected=(choice>=first&&choice-first<count)?choice-first:0;group=selected/4*4;bottom_dirty=true;
}
static void choose_books(void){
    set_list(BOOKS,1,book.books,current_meta.book,READ);
}
static void choose_chapters(uint32_t which,Screen from){
    BookInfo bi;if(!book_info(&book,which,&bi)){sethint("Book unavailable");return;}
    active_book=which;
    set_list(CHAPTERS,bi.first_chapter,bi.chapter_count,current_meta.chapter,from);
}
static void choose_records(uint32_t which,Screen from){
    ChapterInfo ci;if(!chapter_info(&book,which,&ci)){sethint("Chapter unavailable");return;}
    active_chapter=which;
    set_list(RECORDS,ci.first_record,ci.record_count,current_meta.record,from);
}
static void browse_primary(void){if(book.books>1)choose_books();else choose_chapters(current_meta.book,READ);}
static void browse_secondary(void){if(book.books>1)choose_chapters(current_meta.book,READ);else choose_records(current_meta.chapter,READ);}
static void choose_more(void){more_row=0;screen=MORE;bottom_dirty=true;}
static void open_record(uint32_t id){RecordInfo r;if(record_info(&book,id,&r))setpage(r.first_page);else sethint("Record unavailable");}
static void choice(void){
    uint32_t id=list_start+selected;
    if(screen==BOOKS)choose_chapters(id,BOOKS);
    else if(screen==CHAPTERS){ChapterInfo c;if(chapter_info(&book,id,&c))setpage(c.first_page);else sethint("Chapter unavailable");}
    else if(screen==RECORDS)open_record(id);
}
static void menu_back(void){
    if(screen==BOOKS){screen=READ;bottom_dirty=true;}
    else if(screen==CHAPTERS&&back_to==BOOKS)choose_books();
    else if(screen==RECORDS&&back_to==CHAPTERS)choose_chapters(active_book,READ);
    else if(screen==RECORDS&&back_to==MORE)choose_more();
    else{screen=READ;bottom_dirty=true;}
}
static const uint16_t WHITE=RGB(31,31,29);
static void header(const char*label,const char*right){rect(botbuf,0,0,256,24,teal);txt(botbuf,F_BOLD,9,4,label,WHITE);if(right)txt(botbuf,F_SMALL,247-measure(F_SMALL,right),6,right,accent);}
static void button(int x,int y,int w,int h,unsigned arabic,const char*eng,bool enabled){
    box(x,y,w,h,enabled?panel:paper);uint16_t c=enabled?ink:subtext;
    if(arabic<ARRAY_LEN(arabic_glyph)){ar(arabic,x+w/2,y+h/2-5,c);center(F_SMALL,x+w/2,y+h-13,eng,subtext);}
    else center(F_BOLD,x+w/2,y+(h-(int)fonts[F_BOLD].height)/2,eng,c);
}
static void bottom_read(void){
    char t[64],u[32];
    snprintf(t,sizeof t,"Screen %lu/%lu",(unsigned long)rs.page+1,(unsigned long)book.count);header(APP_SHORT,t);
    box(5,28,246,45,panel);
    if(page_good){
        snprintf(u,sizeof u,"%lu",(unsigned long)current_meta.chapter);txt(botbuf,F_BOLD,12,35,u,ink);
        label_draw(current_chapter.label,45,28,ink);
        snprintf(u,sizeof u,"Part %lu/%lu",(unsigned long)(rs.page-current_record.first_page+1),(unsigned long)current_record.page_count);
        txt(botbuf,F_SMALL,242-measure(F_SMALL,u),56,u,subtext);
        snprintf(t,sizeof t,"Entry %lu/%lu",(unsigned long)current_meta.record,(unsigned long)book.records);
        txt(botbuf,F_SMALL,12,56,t,subtext);
    }
    rect(botbuf,6,76,244,2,border);int prog=(int)(((uint64_t)(rs.page+1)*244u)/book.count);if(prog<1)prog=1;rect(botbuf,6,76,prog,2,teal_hi);
    button(5,82,121,30,AR_NEXT,"< Next (L)",rs.page+1<book.count);
    button(130,82,121,30,AR_PREV,"Prev (R) >",rs.page!=0);
    button(5,115,121,30,book.books>1?AR_BOOKS:AR_TOPICS,book.books>1?"Books (X)":"Topics (X)",true);
    button(130,115,121,30,book.books>1?AR_CHAPS:AR_RECORDS,book.books>1?"Chapters (Y)":"Entries (Y)",true);
    button(5,148,80,30,AR_SAVE,"Save (A)",page_good);
    button(88,148,80,30,AR_MARK,"Mark (B)",rs.bookmark!=UINT32_MAX);
    button(171,148,80,30,AR_MORE,"More",true);
    center(F_SMALL,128,179,*hint?hint:storage?"SD resume enabled | SELECT: night":"Offline | SD save unavailable",subtext);
}
static void bottom_browse(void){
    char t[40],u[40];snprintf(t,sizeof t,"%lu/%lu",(unsigned long)selected+1,(unsigned long)list_count);
    header(screen==BOOKS?"SELECT BOOK":screen==CHAPTERS?"SELECT CHAPTER":"SELECT ENTRY",t);
    for(unsigned i=0;i<4;i++){
        uint32_t n=group+i;if(n>=list_count)break;int y=27+33*i;
        uint32_t id=list_start+n;box(5,y,246,31,n==selected?highlight:panel);
        if(n==selected)rect(botbuf,5,y,3,31,teal_hi);
        snprintf(t,sizeof t,"%lu",(unsigned long)id);txt(botbuf,F_BOLD,11,y+8,t,ink);
        if(screen==BOOKS){BookInfo bi;if(book_info(&book,id,&bi))label_draw(bi.label,45,y+1,ink);}
        else if(screen==CHAPTERS){ChapterInfo ci;if(chapter_info(&book,id,&ci))label_draw(ci.label,45,y+1,ink);}
        else{RecordInfo ri;if(record_info(&book,id,&ri)){snprintf(u,sizeof u,"Entry %lu   %lu screens",(unsigned long)id,(unsigned long)ri.page_count);txt(botbuf,F_BODY,65,y+8,u,ink);}}
    }
    button(5,160,72,28,999,"< 4",group+4<list_count);
    button(82,160,92,28,999,"Back (B)",true);
    button(179,160,72,28,999,"4 >",group>=4);
}
static const char*const jump_keys[]={"1","2","3","4","5","6","7","8","9","CLR","0","DEL"};
static void bottom_jump(void){
    char t[40];header(source_jump?"SOURCE NO. (THIS BOOK)":"JUMP TO ENTRY","A: GO");box(5,28,246,25,panel);
    snprintf(t,sizeof t,"%lu / %lu",(unsigned long)jump_no,(unsigned long)jump_max);
    if(*hint)center(F_BODY,128,33,hint,subtext);else center(F_LARGE,128,29,t,ink);
    for(unsigned i=0;i<12;i++)button(5+83*(i%3),57+23*(i/3),80,21,999,jump_keys[i],true);
    button(5,156,121,31,999,"Back (B)",true);button(130,156,121,31,999,"Go (A)",jump_no>=1&&jump_no<=jump_max);
}
static void bottom_more(void){
    header("READING OPTIONS","B: Back");
    const char*names[]={rs.night?"Switch to day mode":"Switch to night mode","Browse entries in chapter","Jump by entry number","About / source credits","Find source number","Return to reading"};
    for(unsigned i=0;i<ARRAY_LEN(names);i++)button(5,27+27*i,246,25,999,names[i],true);
    rect(botbuf,5,27+27*more_row,3,25,teal_hi);
}
static void bottom_about(void){
    char t[64];header("ABOUT","B: Back");
    txt(botbuf,F_BOLD,10,30,APP_TITLE,ink);
    ar(APP_IS_HISN?AR_HISN:AR_SAHIH,211,38,ink);
    snprintf(t,sizeof t,"%lu source entries, %lu chapters",(unsigned long)book.records,(unsigned long)book.chapters);txt(botbuf,F_BODY,10,46,t,ink);
    txt(botbuf,F_SMALL,10,67,APP_CREDIT_1,ink);
    txt(botbuf,F_SMALL,10,79,APP_CREDIT_2,ink);
    txt(botbuf,F_SMALL,10,91,APP_CREDIT_3,ink);
    txt(botbuf,F_SMALL,10,103,APP_CREDIT_4,ink);
    if(APP_IS_HISN)ar(AR_WAQF,128,117,ink);
    else txt(botbuf,F_SMALL,10,113,"Source grades only where stated.",subtext);
    txt(botbuf,F_SMALL,10,128,"Entry numbers are app ordinals.",subtext);
    txt(botbuf,F_SMALL,10,140,"See source references in reading.",subtext);
    txt(botbuf,F_SMALL,10,152,"Full credits in ROM/source.",subtext);
    button(5,166,246,24,999,"Back (B)",true);
}
static void render_bottom(void){
    rect(botbuf,0,0,W,H,paper);
    switch(screen){case READ:bottom_read();break;case BOOKS:case CHAPTERS:case RECORDS:bottom_browse();break;case JUMP:bottom_jump();break;case MORE:bottom_more();break;case ABOUT:bottom_about();break;}
    swiWaitForVBlank();blit(botbuf,vram_bot);bottom_dirty=false;
}
static void move_selection(int offset){
    int64_t n=(int64_t)selected+offset;if(n<0)n=0;if(n>=list_count)n=list_count-1;
    selected=(uint32_t)n;group=selected/4*4;bottom_dirty=true;
}
static void jump_move(int offset){hint[0]=0;int64_t n=(int64_t)jump_no+offset;if(n<1)n=1;if(n>jump_max)n=jump_max;jump_no=(uint32_t)n;bottom_dirty=true;}
static void jump_go(void){if(jump_no<1||jump_no>jump_max)return;uint32_t id=source_jump?source_find(&book,current_meta.book,jump_no):jump_no; if(id)open_record(id);else sethint("No exact source number");}
static void reading_touch(int x,int y){
    if(y>=82&&y<112)turn(x<128);
    else if(y>=115&&y<145){if(x<128)browse_primary();else browse_secondary();}
    else if(y>=148&&y<178){if(x<86)mark();else if(x<170)go_mark();else choose_more();}
}
static void browse_touch(int x,int y){
    if(y>=27&&y<159){uint32_t n=group+(y-27)/33;if(n<list_count){selected=n;choice();}}
    else if(y>=160){if(x<78)move_selection(4);else if(x>=178)move_selection(-4);else menu_back();}
}
static void more_choice(unsigned n){
    switch(n){
    case 0:toggle_night();screen=READ;break;
    case 1:choose_records(current_meta.chapter,MORE);break;
    case 2:jump_no=0;jump_max=book.records;source_jump=false;hint[0]=0;screen=JUMP;bottom_dirty=true;break;
    case 3:screen=ABOUT;bottom_dirty=true;break;
    case 4:jump_max=source_max(&book,current_meta.book);jump_no=0;source_jump=true;hint[0]=0;screen=JUMP;bottom_dirty=true;break;
    case 5:screen=READ;bottom_dirty=true;break;
    }
}
static void jump_touch(int x,int y){
    if(y>=57&&y<149&&x>=5&&x<251){
        hint[0]=0;unsigned n=(y-57)/23*3+(x-5)/83;
        if(n<9){uint32_t d=n+1;if(d<=jump_max&&jump_no<=(jump_max-d)/10&&jump_no*10+d<=jump_max)jump_no=jump_no*10+d;}
        else if(n==9)jump_no=0;
        else if(n==10&&jump_no<=jump_max/10)jump_no*=10;
        else if(n==11)jump_no/=10;
        bottom_dirty=true;
    }else if(y>=156){if(x<128){screen=MORE;bottom_dirty=true;}else jump_go();}
}
static void keys_handle(uint32_t down,uint32_t repeat){
    if(down&KEY_TOUCH){touchPosition touch;touchRead(&touch);int x=touch.px,y=touch.py;
        switch(screen){case READ:reading_touch(x,y);break;case BOOKS:case CHAPTERS:case RECORDS:browse_touch(x,y);break;case JUMP:jump_touch(x,y);break;case MORE:if(y>=27&&y<189)more_choice((y-27)/27);break;case ABOUT:if(y>=165){screen=MORE;bottom_dirty=true;}break;}
        return;
    }
    if(screen==READ){
        if(repeat&(KEY_L|KEY_LEFT))turn(true);
        else if(repeat&(KEY_R|KEY_RIGHT))turn(false);
        else if(down&KEY_A)mark();
        else if(down&KEY_B)go_mark();
        else if(down&KEY_X)browse_primary();
        else if(down&KEY_Y)browse_secondary();
        else if(down&KEY_SELECT)toggle_night();
        else if(down&KEY_START)choose_more();
    }else if(screen==BOOKS||screen==CHAPTERS||screen==RECORDS){
        if(down&KEY_B)menu_back();
        else if(down&KEY_A)choice();
        else if(down&KEY_Y&&screen==CHAPTERS)choose_records(list_start+selected,CHAPTERS);
        else if(repeat&KEY_UP)move_selection(-1);
        else if(repeat&KEY_DOWN)move_selection(1);
        else if(repeat&(KEY_L|KEY_LEFT))move_selection(4);
        else if(repeat&(KEY_R|KEY_RIGHT))move_selection(-4);
        else if(down&KEY_SELECT){selected=list_count-1;group=selected/4*4;bottom_dirty=true;}
        else if(down&KEY_START){selected=0;group=0;bottom_dirty=true;}
    }else if(screen==JUMP){
        if(down&KEY_A)jump_go();
        else if(down&KEY_B){screen=MORE;bottom_dirty=true;}
        else if(down&KEY_SELECT){jump_no=jump_max;hint[0]=0;bottom_dirty=true;}
        else if(down&KEY_Y){jump_no=0;hint[0]=0;bottom_dirty=true;}
        else if(repeat&KEY_UP)jump_move(1);
        else if(repeat&KEY_DOWN)jump_move(-1);
        else if(repeat&KEY_L)jump_move(100);
        else if(repeat&KEY_R)jump_move(-100);
        else if(repeat&KEY_LEFT)jump_move(10);
        else if(repeat&KEY_RIGHT)jump_move(-10);
    }else if(screen==MORE){
        if(down&(KEY_B|KEY_START)){screen=READ;bottom_dirty=true;}
        else if(down&KEY_A)more_choice(more_row);
        else if(repeat&KEY_UP){more_row=(more_row+5)%6;bottom_dirty=true;}
        else if(repeat&KEY_DOWN){more_row=(more_row+1)%6;bottom_dirty=true;}
    }else if(screen==ABOUT&&(down&KEY_B)){screen=MORE;bottom_dirty=true;}
}
int main(void){
    videoSetMode(MODE_5_2D);videoSetModeSub(MODE_5_2D);
    vramSetBankA(VRAM_A_MAIN_BG);vramSetBankC(VRAM_C_SUB_BG);
    int a=bgInit(3,BgType_Bmp16,BgSize_B16_256x256,0,0),b=bgInitSub(3,BgType_Bmp16,BgSize_B16_256x256,0,0);
    lcdMainOnTop();vram_top=bgGetGfxPtr(a);vram_bot=bgGetGfxPtr(b);setBrightness(3,0);
    palette();top_render();rect(botbuf,0,0,W,H,paper);header(APP_SHORT,NULL);center(F_BODY,128,78,"Opening offline text ...",ink);blit(botbuf,vram_bot);
    if(!nitroFSInit(NULL)||!book_open(&book,"nitro:/index.bin","nitro:/pages.bin","nitro:/nav.bin","nitro:/labels.bin","nitro:/numbers.bin",APP_TAG)||book.count!=APP_EXPECT_PAGES||book.records!=APP_EXPECT_RECORDS){
        top_error("Launch the original complete NDS.");rect(botbuf,0,0,W,H,paper);header(APP_SHORT,NULL);txt(botbuf,F_BODY,14,55,"Embedded text unavailable.",ink);txt(botbuf,F_SMALL,14,77,"Use TWiLight Menu++ or melonDS.",subtext);txt(botbuf,F_SMALL,14,102,"START: exit",subtext);blit(botbuf,vram_bot);
        for(;;){swiWaitForVBlank();scanKeys();if(keysDown()&KEY_START)return 1;}
    }
    init_storage();palette();keysSetRepeat(24,10);setpage(rs.page);
    for(;;){swiWaitForVBlank();scanKeys();uint32_t d=keysDown(),r=keysDownRepeat();if(d||r)keys_handle(d,r);
        if(hint_time&&!--hint_time){hint[0]=0;bottom_dirty=true;}
        if(autoplay_dirty&&save_delay&&!--save_delay)save_now(false);
        if(bottom_dirty)render_bottom();
    }
}
