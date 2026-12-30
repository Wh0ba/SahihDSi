/* Original lossless connected-ink component extraction for a 256x192 4bpp
 * shaped Arabic raster. No font/text mutation. Each component is placed at
 * its original absolute pixel coordinates; disjoint nonzero pixels merge by max.
 * Host generator only. Portable C99; native decoder uses the compact ACMP format.
 */
#include <stdint.h>
#include <stddef.h>
#include <string.h>
#define W 256
#define H 192
#define N (W*H)
static inline unsigned pix(const uint8_t *s,unsigned i){return (s[i>>1]>>(4*(i&1)))&15;}
static inline void put(uint8_t *s,unsigned i,unsigned v){unsigned l=4*(i&1);s[i>>1]=(s[i>>1]&~(15u<<l))|(v<<l);}
static inline void put16(uint8_t*s,unsigned v){s[0]=(uint8_t)v;s[1]=(uint8_t)(v>>8);}
size_t component_extract(const uint8_t *raw,uint8_t *out,size_t cap){
 static uint8_t visited[N], reconstructed[N/2];
 static uint16_t queue[N];
 memset(visited,0,N);memset(reconstructed,0,N/2);
 size_t pos=0;
 for(unsigned at=0;at<N;at++){
  if(visited[at]||!pix(raw,at))continue;
  visited[at]=1;queue[0]=(uint16_t)at;unsigned head=0,tail=1;
  unsigned xmin=at%W,xmax=xmin,ymin=at/W,ymax=ymin;
  while(head<tail){
   unsigned p=queue[head++], x=p%W,y=p/W;
   if(x<xmin)xmin=x;if(x>xmax)xmax=x;if(y<ymin)ymin=y;if(y>ymax)ymax=y;
   unsigned x0=x?x-1:x,x1=x+1<W?x+1:x,y0=y?y-1:y,y1=y+1<H?y+1:y;
   for(unsigned yy=y0;yy<=y1;yy++){
    for(unsigned xx=x0;xx<=x1;xx++){
     unsigned q=yy*W+xx;
     if(!visited[q]&&pix(raw,q)){visited[q]=1;queue[tail++]=(uint16_t)q;}
    }
   }
  }
  unsigned w=xmax-xmin+1,h=ymax-ymin+1,n=(w*h+1)/2;
  if(pos+8+n>cap)return 0;
  out[pos]=(uint8_t)xmin;out[pos+1]=(uint8_t)ymin;
  put16(out+pos+2,w);put16(out+pos+4,h);put16(out+pos+6,n);
  uint8_t *b=out+pos+8;memset(b,0,n);
  for(unsigned k=0;k<tail;k++){
   unsigned p=queue[k], q=(p/W-ymin)*w+(p%W-xmin),v=pix(raw,p);
   put(b,q,v);
   if(pix(reconstructed,p)!=0)return 0;
   put(reconstructed,p,v);
  }
  pos+=8+n;
 }
 if(memcmp(raw,reconstructed,N/2))return 0;
 return pos;
}
