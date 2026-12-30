/* SPDX-License-Identifier: MIT
 * Independent ACMP/ACDI compact exact bitmap verifier.
 * Reads bounded little-endian atlas descriptors, flattened 4bpp glyph pixels,
 * and u24 component placements. Rejects overlap of nonzero ink components.
 */
#include <stdint.h>
#include <stddef.h>
#include <string.h>
#define PACKED 24576u
static inline uint16_t u16(const uint8_t *p){return (uint16_t)((unsigned)p[0] | ((unsigned)p[1]<<8));}
static inline uint32_t u32(const uint8_t *p){return (uint32_t)p[0]|((uint32_t)p[1]<<8)|((uint32_t)p[2]<<16)|((uint32_t)p[3]<<24);}
static inline uint32_t u24(const uint8_t *p){return (uint32_t)p[0]|((uint32_t)p[1]<<8)|((uint32_t)p[2]<<16);}
int validate_atlas(const uint8_t *a,size_t n){
    if(n<12||memcmp(a,"ACMP",4)||u32(a+4)!=1)return -1;
    uint32_t count=u32(a+8);
    if(!count||count>0xffffffu||count>(n-12)/12)return -2;
    size_t off=12+12ull*count;
    for(uint32_t id=0;id<count;id++){
        const uint8_t *d=a+12+12ull*id;
        size_t at=u32(d),len=u32(d+4);unsigned w=u16(d+8),h=u16(d+10);
        if(!w||w>256||!h||h>192||len!=(w*h+1)/2||at!=off||at>n||len>n-at)return -3;
        if(((w*h)&1u) && (a[at+len-1]&0xf0))return -4;
        off+=len;
    }
    return off==n?1:-5;
}
int reconstruct(const uint8_t *a,size_t an,const uint8_t *p,size_t pn,uint8_t *out,size_t on){
    if(an<12||pn<4||on!=PACKED)return -1;
    const uint32_t acount=u32(a+8);
    unsigned count=u16(p),flags=u16(p+2);
    if(flags||!count||count>(pn-4)/5)return -2;
    size_t need=4+5ull*count;
    if(pn!=need)return -3;
    memset(out,0,PACKED);
    for(unsigned j=0;j<count;j++){
        const uint8_t *c=p+4+5ull*j;
        uint32_t id=u24(c);unsigned x=c[3],y=c[4];
        if(id>=acount)return -5;
        const uint8_t *d=a+12+12ull*id;
        unsigned w=u16(d+8),h=u16(d+10);size_t off=u32(d),len=u32(d+4);
        if(!w||!h||x+w>256||y+h>192||off>an||len>an-off||len!=(w*h+1)/2)return -6;
        const uint8_t *src=a+off;
        for(unsigned yy=0;yy<h;yy++)for(unsigned xx=0;xx<w;xx++){
            size_t si=(size_t)yy*w+xx;
            unsigned v=(src[si/2]>>(4*(si&1)))&15u;
            if(v){
                size_t di=(size_t)(y+yy)*256+x+xx;
                unsigned shift=4*(di&1);
                if((out[di/2]>>shift)&15u)return -7;
                out[di/2]|=v<<shift;
            }
        }
    }
    return 1;
}
