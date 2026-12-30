/* SPDX-License-Identifier: MIT
   Bounded greedy Nintendo LZ10 compressor for fixed-size bitmap pages.
   Backreferences may overlap; original size encoded in the standard 24-bit field. */
#include <stdint.h>
#include <stddef.h>
#include <string.h>
#define MAX_N 24576
#define HS 16384
static unsigned hash3(const uint8_t *p) {
    return ((unsigned)p[0]*257u + (unsigned)p[1]*911u + (unsigned)p[2]*37u) & (HS-1);
}
size_t lz10(const uint8_t *in, size_t n, uint8_t *out, size_t cap) {
    if (!n || n > MAX_N || cap < n + (n+7)/8 + 8) return 0;
    int head[HS], prev[MAX_N];
    memset(head, -1, sizeof head);
    out[0]=0x10; out[1]=n; out[2]=n>>8; out[3]=n>>16;
    size_t pos=0,o=4;
    while(pos<n) {
        size_t fp=o++; unsigned flags=0;
        for(int bit=7;bit>=0&&pos<n;bit--) {
            int best=0, dist=0;
            if(pos+2<n) {
                int cand=head[hash3(in+pos)], tries=0, max=n-pos<18?(int)(n-pos):18;
                while(cand>=0 && pos-(size_t)cand<=4096 && tries++<96) {
                    int l=0;
                    while(l<max && in[cand+l]==in[pos+l]) l++;
                    if(l>best) {best=l;dist=(int)(pos-cand);if(best==max)break;}
                    cand=prev[cand];
                }
            }
            int emit=1;
            if(best>=3) {
                flags |= 1u<<bit;
                unsigned d=(unsigned)(dist-1);
                out[o++]=(uint8_t)(((best-3)<<4)|(d>>8)); out[o++]=(uint8_t)d;
                emit=best;
            } else out[o++]=in[pos];
            for(int k=0;k<emit;k++,pos++) {
                if(pos+2<n) {
                    unsigned h=hash3(in+pos);
                    prev[pos]=head[h]; head[h]=(int)pos;
                }
            }
        }
        out[fp]=(uint8_t)flags;
    }
    while(o&3)out[o++]=0;
    return o;
}
