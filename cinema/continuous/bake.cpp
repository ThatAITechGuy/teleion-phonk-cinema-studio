// Vertex sky visibility for a static GLTF body. Local BVH and cosine-weighted
// quadrature. No ground plane here: the live road handles contact separately.
#include <algorithm>
#include <atomic>
#include <cmath>
#include <cstdio>
#include <vector>
#include <thread>
using std::min; using std::max;
struct P{
 float x,y,z;
 float& operator[](int n){return (&x)[n];}
 P operator+(P b)const{return {x+b.x,y+b.y,z+b.z};}
 P operator-(P b)const{return {x-b.x,y-b.y,z-b.z};}
 P operator*(float f)const{return {x*f,y*f,z*f};}
 P cross(P b)const{return {y*b.z-z*b.y,z*b.x-x*b.z,x*b.y-y*b.x};}
 float dot(P b)const{return x*b.x+y*b.y+z*b.z;}
 P norm()const{return *this*(1.f/sqrtf(max(1e-12f,dot(*this))));}
};
struct T{P a,b,c,m;};
struct Node{P low,high;int start,end,left,right,ax;};
std::vector<T> tri;
std::vector<Node> nodes;
int build(int a,int b){
 int i=nodes.size(); nodes.emplace_back();
 Node n{{1e6,1e6,1e6},{-1e6,-1e6,-1e6},a,b,-1,-1,0};
 for(int j=a;j<b;j++){
  T t=tri[j]; for(P p:{t.a,t.b+t.a,t.c+t.a}){
    for(int k=0;k<3;k++){n.low[k]=min(n.low[k],p[k]);n.high[k]=max(n.high[k],p[k]);}
  }
 }
 if(b-a>7){
  P d=n.high-n.low;
  for(int k=1;k<3;k++)if(d[k]>d[n.ax])n.ax=k;
  int mid=(a+b)/2;
  std::nth_element(tri.begin()+a,tri.begin()+mid,tri.begin()+b,[&](T l,T r){return l.m[n.ax]<r.m[n.ax];});
  n.left=build(a,mid);n.right=build(mid,b);
 }
 nodes[i]=n;return i;
}
void trace(int i,P o,P d,P inv,float& hit){
 const Node& n=nodes[i];
 P lo=n.low-o,hi=n.high-o;
 float near=0,far=hit;
 for(int k=0;k<3;k++){
  float a=lo[k]*inv[k],b=hi[k]*inv[k];near=max(near,min(a,b));far=min(far,max(a,b));
 }
 if(near>far+1e-6f)return;
 if(n.left>=0){
  bool pos=d[n.ax]>0;
  trace(pos?n.left:n.right,o,d,inv,hit);
  if(hit>.002f)trace(pos?n.right:n.left,o,d,inv,hit);
 }else for(int j=n.start;j<n.end;j++){
  const T& t=tri[j];P h=d.cross(t.c),s=o-t.a;
  float det=t.b.dot(h);
  if(fabsf(det)<1.e-10f)continue;
  float u=s.dot(h)/det;
  if(u<0||u>1)continue;
  P q=s.cross(t.b);
  float v=d.dot(q)/det;
  if(v<0||u+v>1)continue;
  float r=t.c.dot(q)/det;
  if(r>.00006f&&r<hit)hit=r;
 }
}
int main(){
 int nv,nt;
 if(fread(&nv,4,1,stdin)!=1||fread(&nt,4,1,stdin)!=1)return 1;
 std::vector<P> pos(nv),nor(nv);
 std::vector<unsigned char> ao(nv);
 if(fread(pos.data(),12,nv,stdin)!=nv||fread(nor.data(),12,nv,stdin)!=nv)return 1;
 for(int i=0;i<nt;i++){
  unsigned int ids[3];if(fread(ids,4,3,stdin)!=3)return 2;
  P a=pos.at(ids[0]),b=pos.at(ids[1]),c=pos.at(ids[2]);
  tri.push_back({a,b-a,c-a,(a+b+c)*.33333333f});
 }
 build(0,nt);
 std::atomic<int> start{0};
 auto pass=[&](){
  while(true){
   int a=start.fetch_add(64);if(a>=nv)return;
   for(int i=a;i<min(nv,a+64);i++){
    P n=nor[i].norm(),p=pos[i]+n*.00068f;
    P side=n.cross(fabsf(n.x)>.92f?P{0,1,0}:P{1,0,0}).norm(),up=side.cross(n);
    float w=0;
    const int N=48;
    for(int j=0;j<N;j++){
      float z=(j+.5f)/N,phi=j*2.39996323f;
      P d=(side*cosf(phi)+up*sinf(phi))*sqrtf(z)+n*sqrtf(1-z);
      float hit=.54f;
      trace(0,p,d,{1.f/d.x,1.f/d.y,1.f/d.z},hit);
      w+=1-powf(1-hit/.54f,2);
    }
    ao[i]=(unsigned char)(255*min(1.f,max(0.f,w/N)));
   }
  }
 };
 std::thread t1(pass),t2(pass),t3(pass);pass();t1.join();t2.join();t3.join();
 fwrite(ao.data(),1,nv,stdout);
}
