// Horizontal, depth-averaged D2Q9 flow. Momentum is injected gently along +Z.
// Paired bounce-back at all solid links; streamwise periodic boundary outside
// the framing region. Pressure residual approximates a free-surface response.
// Whitewater, capillary waves and optical caustics are separate shading layers.
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <array>
#include <algorithm>
#include <vector>
#include <cassert>
#include <cstring>
using namespace std;
constexpr int W=224,H=448,N=W*H;
constexpr int X[]={0,1,0,-1,0,1,-1,-1,1},Z[]={0,0,1,0,-1,1,1,-1,-1},opp[]={0,3,4,1,2,7,8,5,6};
constexpr float wt[]={4.f/9,1.f/9,1.f/9,1.f/9,1.f/9,1.f/36,1.f/36,1.f/36,1.f/36};
struct Cell{float p[9];};
struct Move{int i,source[9];};
struct Field{float x,z,p,shear;};
Cell a[N],b[N]; Field field[N];
unsigned char block[N];vector<Move> points;
inline int shift(int i,int x,int z){return (N+i+x+W*z)%N;}
void prepare(){
 auto input=fopen("assets/islands.bin","rb");assert(input);
 auto read=fread(block,1,N,input);assert(read==N);fclose(input);
 for(int i=0;i<N;i++){
   if(block[i])continue;
   Move node{i};
   for(int q=0;q<9;q++){
     int j=shift(i,-X[q],-Z[q]);
     node.source[q]=block[j]?i*9+opp[q]:j*9+q;
     a[i].p[q]=wt[q];
   }
   points.push_back(node);
 }
}
void save(FILE* out,Cell* f,int step){
 // Remove the overall pressure head; keep the local upstream buildup at stones.
 double row[H]={},weight[H]={};
 for(const auto& point:points){
    const int i=point.i; float x=0,z=0,p=0;
    for(int q=0;q<9;q++){const float n=f[i].p[q];p+=n;x+=n*X[q];z+=n*Z[q];}
    field[i]={x/p,z/p,p,0};
    row[i/W]+=p;weight[i/W]++;
 }
 double mean[H];
 for(int z=0;z<H;z++){
   double s=0,count=0;
   for(int j=-13;j<=13;j++){
      int r=(H+z+j)%H;s+=row[r]*(14-abs(j));count+=weight[r]*(14-abs(j));
   }
   mean[z]=s/count;
 }
 for(const auto& point:points){
    const int i=point.i;
    const auto L=field[i-1],R=field[i+1],U=field[shift(i,0,-1)],D=field[shift(i,0,1)];
    field[i].shear=abs((R.z-L.z)-(D.x-U.x));
    field[i].p-=mean[i/W];
 }
 unsigned char image[N];
 for(int j=0;j<H;j+=2)for(int k=0;k<W;k+=2){
   int i=j*W+k;
   float x=0,z=0,p=0,v=0,count=0;
   for(int h:{i,i+1,i+W,i+W+1})if(!block[h]){
     x+=field[h].x;z+=field[h].z;p+=field[h].p;v+=field[h].shear;count++;
   }
   int id=(j/2)*(W/2)*4+2*k;
   auto pack=[](float x){return (unsigned char)clamp(int(128+127*x+.5f),0,255);};
   count=max(1.f,count);
   image[id]=pack(x*5/count);image[id+1]=pack(z*5/count);
   image[id+2]=pack(p*38/count);image[id+3]=(unsigned char)min(255.f,v*2900.f/count);
 }
 if(fwrite(image,1,N,out)!=N)exit(3);
}
int main(int argc,char**argv){
 prepare();
 constexpr int warmup=12000,cycles=240*120,stride=60;
 const float tau=argc>1?atof(argv[1]):.545;
 const float target=argc>2?atof(argv[2]):.047;
 const float omega=1.f/tau;
 float force=.000019f;
 Cell *src=a,*dst=b;
 FILE* out=fopen("assets/flow.part","wb");assert(out);
 FILE* stats=fopen("sources/flow.csv","w");assert(stats);
 fprintf(stats,"step,seconds,mean_stream_mps,max_mps,rho_min,rho_max,mass_relative,force\n");
 for(int n=0;n<=warmup+cycles;n++){
   const bool measure=n%stride==0;
   double sum=0,m=0;float top=0,lo=2,hi=0;
   for(const auto &node:points){
      float f[9];const int i=node.i;
      for(int q=0;q<9;q++){int j=node.source[q];f[q]=src[j/9].p[j%9];}
      float east=f[1]+f[5]+f[8],west=f[3]+f[6]+f[7];
      float rho=(east+west)+(f[0]+f[2]+f[4]);
      float inv=1.f/rho,ux=(east-west)*inv,uz=((f[2]+f[5]+f[6])-(f[4]+f[7]+f[8]))*inv+tau*force;
      float c=1.f-1.5f*(ux*ux+uz*uz);
      for(int q=0;q<9;q++){
        const float vel=3*(X[q]*ux+Z[q]*uz);
        dst[i].p[q]=f[q]+omega*(rho*wt[q]*(c+vel*(1+.5f*vel))-f[q]);
      }
      if(measure){sum+=uz;m+=rho;lo=min(lo,rho);hi=max(hi,rho);top=max(top,ux*ux+uz*uz);}
   }
   swap(src,dst);
   if(measure){
     sum/=points.size();m/=points.size();
     fprintf(stats,"%d,%.3f,%.6f,%.5f,%.5f,%.5f,%.7f,%.8f\n",n,(n-warmup)/240.,sum*6,sqrt(top)*6,lo,hi,m,force);
     if(n%2400==0){printf("%d / %d, avg %.4f m/s max %.4f, mass %.6f\n",n,warmup+cycles,sum*6,sqrt(top)*6,m);fflush(stdout);fflush(stats);}
     if(!(lo>.75&&hi<1.25&&m>.987&&m<1.013&&top<.14)){fprintf(stderr,"Divergence prevented at %d.\n",n);return 2;}
     const float want=target*(1.f+.043f*sin(n*.0011f)+.028f*cos(n*.0039f));
     force=clamp(force*.93f+.07f*.000022f+float(want-sum)*.00025f,.000001f,.00015f);
     if(n>=warmup)save(out,src,n);
   }
 }
 fclose(stats);fclose(out);
 rename("assets/flow.part","assets/flow.bin");
}
