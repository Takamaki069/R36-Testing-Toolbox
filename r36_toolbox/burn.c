#include <arm_neon.h>
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <unistd.h>
#include <sys/prctl.h>
#include <signal.h>
#define N 32768
static float data[N]; static uint64_t ref, rounds, errors;
static uint64_t kernel(void){
  float32x4_t a[12], m=vdupq_n_f32(0.5f);
  for(int k=0;k<12;k++) a[k]=vdupq_n_f32(k*0.1f);
  for(int r=0;r<64;r++) for(int i=0;i+48<=N;i+=48){
    #pragma unroll
    for(int k=0;k<12;k++) a[k]=vfmaq_f32(vld1q_f32(data+i+4*k),a[k],m);
  }
  uint64_t h=1469598103934665603ULL; uint32_t o[48];
  for(int k=0;k<12;k++) vst1q_u32(o+4*k,vreinterpretq_u32_f32(a[k]));
  for(int k=0;k<48;k++) h=(h^o[k])*1099511628211ULL;
  return h;
}
static void *work(void *x){ for(;;){ if(kernel()!=ref) __atomic_add_fetch(&errors,1,0); __atomic_add_fetch(&rounds,1,0);} return x; }
int main(int c,char**v){
  prctl(PR_SET_PDEATHSIG,SIGKILL);
  for(int i=0;i<N;i++) data[i]=(float)((i*7919u)%10007)/10007.0f;
  if(c<2){ printf("%llu\n",(unsigned long long)kernel()); return 0; }
  ref=strtoull(v[1],0,10);
  long n=sysconf(_SC_NPROCESSORS_ONLN); pthread_t t;
  for(long i=0;i<n;i++) pthread_create(&t,0,work,0);
  for(;;){ sleep(1); printf("%llu %llu\n",(unsigned long long)__atomic_load_n(&rounds,0),(unsigned long long)__atomic_load_n(&errors,0)); fflush(stdout); }
}
