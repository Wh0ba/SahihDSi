/* SPDX-License-Identifier: MIT
 * Independent strict LZ10 decoder for host-side bitmap verification.
 * This implementation does not use the compressor or native decoder.
 */
#include <stdint.h>
#include <stddef.h>
#define OUTPUT_SIZE 24576
int verify_decode(const unsigned char *src,size_t n,unsigned char *dst,size_t cap) {
    size_t p=4,w=0;
    if(n<4 || (n&3) || cap!=OUTPUT_SIZE || src[0]!=0x10 ||
       ((unsigned)src[1] | ((unsigned)src[2]<<8) | ((unsigned)src[3]<<16))!=OUTPUT_SIZE)return 0;
    while(w<cap) {
        if(p>=n)return 0;
        unsigned f=src[p++];
        for(unsigned bit=0x80u;bit && w<cap;bit>>=1) {
            if(f&bit) {
                if(n-p<2)return 0;
                unsigned a=src[p++],b=src[p++];
                size_t len=(a>>4)+3,dist=((a&15)<<8)+b+1;
                if(dist>w || len>cap-w)return 0;
                while(len--) { dst[w]=dst[w-dist]; w++; }
            } else {
                if(p>=n)return 0;
                dst[w++]=src[p++];
            }
        }
    }
    if(n-p>3)return 0;
    while(p<n)if(src[p++])return 0;
    return 1;
}
