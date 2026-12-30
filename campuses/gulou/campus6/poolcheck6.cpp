// Test the transported reflected-lamp lobe independently from the scene.
// An unlit curb, opaque bollard, stair edge, dry adjacent material and
// an unrelated screen-space neighbour must not receive a borrowed sample.
#include "cinema6.hpp"
#include "lightpool6.hpp"
using namespace Negative6;
void check(int axis,int fence){
    constexpr int w=61,h=53,n=w*h;
    LightPool6::Film pool(w,h);
    vector<Pixel> p(n);
    const int x0=31,y0=26;
    const V base={.061f,.095f,.13f},emit={1.65f,.851f,.37f};
    auto side=[&](int x,int y){return (axis?y-y0:x-x0);};
    for(int y=0;y<h;y++)for(int x=0;x<w;x++){
        int i=x+w*y;
        int s=side(x,y);
        bool cut=s==0;
        V normal={0,0,1},point={.012f*x,.012f*y,0};
        unsigned id=145;
        if(fence==1&&cut)id=0;
        if(fence==2&&s>=0)id=146;
        if(fence==3&&cut)normal=unit({.495f,.23f,.81f});
        if(fence==4&&s>=0)point.z+=.061f;
        pool.hits[i].receiver=id;
        p[i]={point,normal,base,7.f};
    }
    int hit=x0+w*y0-(axis?w:1);
    pool.hits[hit].energy=emit;
    p[hit].c=base+emit;
    pool.scatter(p,-1);
    int count=0;
    double changed=0;
    V sum{};
    for(int y=0;y<h;y++)for(int x=0;x<w;x++){
        int i=x+y*w;
        V add=p[i].c-base;
        sum=sum+add;
        if(add.x< -1.e-6f||add.y< -1.e-6f||add.z< -1.e-6f)
            throw std::runtime_error("Negative light");
        if(max6(add)>1.e-6f){
            count++;
            if(side(x,y)>=0)changed+=max6(add);
        }
    }
    V delta=sum-emit;
    if(dot(delta,delta)>1.e-8f||count<30||max6(p[hit].c-base)>.53f)
        throw std::runtime_error("Sample energy or area");
    if((fence!=0&&changed>0)||(fence==0&&changed<=.1))
        throw std::runtime_error("Broken surface guard");
    printf("axis %d fence %d neighbours %d across %.7f error %.8f\n",
           axis,fence,count-1,changed,sqrtf(dot(delta,delta)));
}
int main(){
    for(int a:{0,1})for(int j=0;j<5;j++)check(a,j);
}
