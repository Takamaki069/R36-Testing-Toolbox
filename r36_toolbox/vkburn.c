#define VK_NO_PROTOTYPES
#include <vulkan/vulkan.h>
#include <dlfcn.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <signal.h>
#include <time.h>
#include <sys/prctl.h>
#include "spv.h"
#define N 65536
#define DIE(m) do{puts("error " m);return 1;}while(0)
#define CK(x) if((x)!=VK_SUCCESS) DIE("Vulkan call failed: " #x)
static PFN_vkGetInstanceProcAddr gp; static VkInstance in;
#define F(n) PFN_##n n=(PFN_##n)gp(in,#n)
int main(int c,char**v){
  prctl(PR_SET_PDEATHSIG,SIGKILL); setvbuf(stdout,0,_IOLBF,0);
  void*l=dlopen("libvulkan.so.1",RTLD_NOW); if(!l) DIE("libvulkan.so.1 not found");
  gp=(PFN_vkGetInstanceProcAddr)dlsym(l,"vkGetInstanceProcAddr");
  { F(vkCreateInstance); VkApplicationInfo a={VK_STRUCTURE_TYPE_APPLICATION_INFO,.apiVersion=VK_API_VERSION_1_0};
    VkInstanceCreateInfo ci={VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO,.pApplicationInfo=&a}; CK(vkCreateInstance(&ci,0,&in)); }
  F(vkEnumeratePhysicalDevices); F(vkGetPhysicalDeviceProperties); F(vkGetPhysicalDeviceQueueFamilyProperties);
  F(vkGetPhysicalDeviceMemoryProperties); F(vkCreateDevice); F(vkGetDeviceQueue); F(vkCreateBuffer);
  F(vkGetBufferMemoryRequirements); F(vkAllocateMemory); F(vkBindBufferMemory); F(vkMapMemory);
  F(vkCreateShaderModule); F(vkCreateDescriptorSetLayout); F(vkCreatePipelineLayout); F(vkCreateComputePipelines);
  F(vkCreateDescriptorPool); F(vkAllocateDescriptorSets); F(vkUpdateDescriptorSets); F(vkCreateCommandPool);
  F(vkAllocateCommandBuffers); F(vkBeginCommandBuffer); F(vkCmdBindPipeline); F(vkCmdBindDescriptorSets);
  F(vkCmdDispatch); F(vkCmdPipelineBarrier); F(vkEndCommandBuffer); F(vkCreateFence); F(vkQueueSubmit);
  F(vkWaitForFences); F(vkResetFences);
  VkPhysicalDevice pd[8]; uint32_t n=8; vkEnumeratePhysicalDevices(in,&n,pd);
  VkPhysicalDeviceProperties pr; uint32_t i;
  for(i=0;i<n;i++){ vkGetPhysicalDeviceProperties(pd[i],&pr);
    if(pr.deviceType!=VK_PHYSICAL_DEVICE_TYPE_CPU || getenv("ALLOW_CPU")) break; }
  if(i==n) DIE("no hardware Vulkan GPU");
  VkPhysicalDevice p=pd[i];
  VkQueueFamilyProperties q[8]; uint32_t nq=8,qi=0; vkGetPhysicalDeviceQueueFamilyProperties(p,&nq,q);
  while(qi<nq && !(q[qi].queueFlags&VK_QUEUE_COMPUTE_BIT)) qi++;
  float pri=1; VkDeviceQueueCreateInfo qc={VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO,0,0,qi,1,&pri};
  VkDeviceCreateInfo dc={VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO,.queueCreateInfoCount=1,.pQueueCreateInfos=&qc};
  VkDevice d; CK(vkCreateDevice(p,&dc,0,&d)); VkQueue qu; vkGetDeviceQueue(d,qi,0,&qu);
  VkBufferCreateInfo bc={VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO,.size=N*4,.usage=VK_BUFFER_USAGE_STORAGE_BUFFER_BIT};
  VkBuffer b; CK(vkCreateBuffer(d,&bc,0,&b)); VkMemoryRequirements mr; vkGetBufferMemoryRequirements(d,b,&mr);
  VkPhysicalDeviceMemoryProperties mp; vkGetPhysicalDeviceMemoryProperties(p,&mp);
  int mt=-1, need=VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT|VK_MEMORY_PROPERTY_HOST_COHERENT_BIT;
  for(uint32_t k=0;k<mp.memoryTypeCount;k++) if((mr.memoryTypeBits>>k&1) && (mp.memoryTypes[k].propertyFlags&need)==need){
    if(mt<0 || mp.memoryTypes[k].propertyFlags&VK_MEMORY_PROPERTY_HOST_CACHED_BIT) mt=k; }
  VkMemoryAllocateInfo ma={VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO,0,mr.size,mt};
  VkDeviceMemory m; CK(vkAllocateMemory(d,&ma,0,&m)); CK(vkBindBufferMemory(d,b,m,0));
  uint32_t *out; CK(vkMapMemory(d,m,0,N*4,0,(void**)&out));
  VkShaderModuleCreateInfo sc={VK_STRUCTURE_TYPE_SHADER_MODULE_CREATE_INFO,0,0,sizeof spv,spv};
  VkShaderModule sm; CK(vkCreateShaderModule(d,&sc,0,&sm));
  VkDescriptorSetLayoutBinding bd={0,VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,1,VK_SHADER_STAGE_COMPUTE_BIT};
  VkDescriptorSetLayoutCreateInfo lc={VK_STRUCTURE_TYPE_DESCRIPTOR_SET_LAYOUT_CREATE_INFO,0,0,1,&bd};
  VkDescriptorSetLayout sl; CK(vkCreateDescriptorSetLayout(d,&lc,0,&sl));
  VkPipelineLayoutCreateInfo pl={VK_STRUCTURE_TYPE_PIPELINE_LAYOUT_CREATE_INFO,0,0,1,&sl};
  VkPipelineLayout y; CK(vkCreatePipelineLayout(d,&pl,0,&y));
  VkComputePipelineCreateInfo cp={VK_STRUCTURE_TYPE_COMPUTE_PIPELINE_CREATE_INFO,
    .stage={VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_CREATE_INFO,0,0,VK_SHADER_STAGE_COMPUTE_BIT,sm,"main"},.layout=y};
  VkPipeline pp; CK(vkCreateComputePipelines(d,0,1,&cp,0,&pp));
  VkDescriptorPoolSize ps={VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,1};
  VkDescriptorPoolCreateInfo po={VK_STRUCTURE_TYPE_DESCRIPTOR_POOL_CREATE_INFO,0,0,1,1,&ps};
  VkDescriptorPool dp; CK(vkCreateDescriptorPool(d,&po,0,&dp));
  VkDescriptorSetAllocateInfo da={VK_STRUCTURE_TYPE_DESCRIPTOR_SET_ALLOCATE_INFO,0,dp,1,&sl};
  VkDescriptorSet ds; CK(vkAllocateDescriptorSets(d,&da,&ds));
  VkDescriptorBufferInfo bi={b,0,N*4};
  VkWriteDescriptorSet w={VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET,0,ds,0,0,1,VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,0,&bi};
  vkUpdateDescriptorSets(d,1,&w,0,0);
  VkCommandPoolCreateInfo cc={VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO,0,0,qi};
  VkCommandPool pool; CK(vkCreateCommandPool(d,&cc,0,&pool));
  VkCommandBufferAllocateInfo ca={VK_STRUCTURE_TYPE_COMMAND_BUFFER_ALLOCATE_INFO,0,pool,VK_COMMAND_BUFFER_LEVEL_PRIMARY,1};
  VkCommandBuffer cb; CK(vkAllocateCommandBuffers(d,&ca,&cb));
  VkCommandBufferBeginInfo bg={VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO}; CK(vkBeginCommandBuffer(cb,&bg));
  vkCmdBindPipeline(cb,VK_PIPELINE_BIND_POINT_COMPUTE,pp);
  vkCmdBindDescriptorSets(cb,VK_PIPELINE_BIND_POINT_COMPUTE,y,0,1,&ds,0,0);
  VkMemoryBarrier sb={VK_STRUCTURE_TYPE_MEMORY_BARRIER,0,VK_ACCESS_SHADER_WRITE_BIT,
    VK_ACCESS_SHADER_READ_BIT|VK_ACCESS_SHADER_WRITE_BIT};
  /* 6 passes per submit; each adds into the buffer, so every pass is checked */
  for(int k=0;k<6;k++){
    vkCmdDispatch(cb,N/64,1,1);
    vkCmdPipelineBarrier(cb,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT,0,1,&sb,0,0,0,0);
  }
  VkMemoryBarrier mb={VK_STRUCTURE_TYPE_MEMORY_BARRIER,0,VK_ACCESS_SHADER_WRITE_BIT,VK_ACCESS_HOST_READ_BIT};
  vkCmdPipelineBarrier(cb,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT,VK_PIPELINE_STAGE_HOST_BIT,0,1,&mb,0,0,0,0);
  CK(vkEndCommandBuffer(cb));
  VkFenceCreateInfo fc={VK_STRUCTURE_TYPE_FENCE_CREATE_INFO}; VkFence f; CK(vkCreateFence(d,&fc,0,&f));
  VkSubmitInfo si={VK_STRUCTURE_TYPE_SUBMIT_INFO,.commandBufferCount=1,.pCommandBuffers=&cb};
  unsigned long long ref=c>1?strtoull(v[1],0,10):0, runs=0, errs=0; time_t last=0;
  if(c>1) printf("device %s\n",pr.deviceName);
  for(;;){
    memset(out,0,N*4); CK(vkQueueSubmit(qu,1,&si,f));
    CK(vkWaitForFences(d,1,&f,1,10000000000ULL)); CK(vkResetFences(d,1,&f));
    unsigned long long h=1469598103934665603ULL;
    static uint32_t copy[N]; memcpy(copy,out,sizeof copy);
    for(int k=0;k<N;k++) h=(h^copy[k])*1099511628211ULL;
    if(c<2){ printf("%llu\n",h); return 0; }
    runs++; if(h!=ref) errs++;
    if(time(0)!=last){ last=time(0); printf("%llu %llu\n",runs,errs); }
  }
}
