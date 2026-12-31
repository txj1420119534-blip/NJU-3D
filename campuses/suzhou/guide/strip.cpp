// Conservative continuous clearance, independent of the browser broad phase.
// Input is (route, stride, x, y, eye Z), including stride 0 for every route.
// Each segment's test slab spans the entire endpoint height range. Clip each
// triangle to the slab in 3D first, then project to XY for capsule distance.
// All surfaces of the static mesh participate, including people and plants.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <limits>
#include <numeric>
#include <stdexcept>
#include <string>
#include <vector>

using std::vector;
constexpr double eye=1.63, base=.034, crown=.084, cap=.50;
constexpr double inf=std::numeric_limits<double>::infinity();
struct P {double x,y,z;};
struct XYZ {float x,y,z;};
struct Face {uint32_t a,b,c,d;};
struct Pose {float x,y,z,angle,scale;};
static_assert(sizeof(XYZ)==12&&sizeof(Face)==16&&sizeof(Pose)==20);

void check(bool ok,const char *msg){
    if(!ok)throw std::runtime_error(msg);
}
P operator+(P a,P b){return {a.x+b.x,a.y+b.y,a.z+b.z};}
P operator-(P a,P b){return {a.x-b.x,a.y-b.y,a.z-b.z};}
P operator*(P a,double s){return {a.x*s,a.y*s,a.z*s};}
double dot(P a,P b){return a.x*b.x+a.y*b.y;}
double cross(P a,P b){return a.x*b.y-a.y*b.x;}
double d2(P a,P b,P q){
    P v=b-a,p=q-a;
    double t=dot(v,v);
    if(t>0)t=std::clamp(dot(v,p)/t,0.,1.);
    P r=p-v*t;
    return dot(r,r);
}
// A triangle clipped to two parallel planes has at most 5 corners.
// Closed boundaries and zero-length projected edges are intentional.
struct Polygon {
    P p[8];
    int n=0;
    void cut(const Polygon& a,double height,int sign){
        n=0;
        for(int i=0;i<a.n;i++){
            P u=a.p[i],v=a.p[(i+1)%a.n];
            double s=sign*(u.z-height),t=sign*(v.z-height);
            if(s>=0)p[n++]=u;
            if((s>0&&t<0)||(s<0&&t>0))p[n++]=u+(v-u)*(s/(s-t));
        }
    }
    double distance2(P a,P b) const {
        double result=inf;
        bool left=false,right=false;
        // If a lies in the polygon and no boundary is crossed, the
        // distance is still zero. Collinear projections use the edges.
        for(int i=0;i<n;i++){
            P u=p[i],v=p[(i+1)%n];
            double h=cross(v-u,a-u),k=cross(v-u,b-u);
            left|=h>0;right|=h<0;
            if((h<0&&k>0)||(h>0&&k<0)){
                double s=cross(b-a,u-a),t=cross(b-a,v-a);
                if((s<0&&t>0)||(s>0&&t<0))return 0;
            }
            result=std::min({result,d2(a,b,u),d2(u,v,a),d2(u,v,b)});
        }
        if(left!=right)return 0;
        return result;
    }
};
struct Box{
    P lo{inf,inf,inf},hi{-inf,-inf,-inf};
    void add(P q){
        lo={std::min(q.x,lo.x),std::min(q.y,lo.y),std::min(q.z,lo.z)};
        hi={std::max(q.x,hi.x),std::max(q.y,hi.y),std::max(q.z,hi.z)};
    }
    void merge(const Box& b){add(b.lo);add(b.hi);}
    bool hits(const Box& b) const {
        return lo.x<=b.hi.x&&lo.y<=b.hi.y&&lo.z<=b.hi.z&&
               hi.x>=b.lo.x&&hi.y>=b.lo.y&&hi.z>=b.lo.z;
    }
};
struct Stride{
    int route,step;
    P a,b;
    Box box;
    double best=cap*cap;
    int proto=-1,instance=-1,face=-1;
    Stride(int id,int i,P u,P v):route(id),step(i),a(u),b(v){
        box.add(u);box.add(v);
        box.lo=box.lo-P{cap,cap,eye-base};box.hi=box.hi+P{cap,cap,crown};
    }
    void consider(const Polygon& raw,int k,int j,int f){
        Polygon lower,slab;
        lower.cut(raw,box.lo.z,1);
        slab.cut(lower,box.hi.z,-1);
        if(!slab.n)return;
        double d=slab.distance2(a,b);
        if(d<best){
            best=d;proto=k;instance=j;face=f;
        }
    }
};
struct Node {Box box;int begin,end,left=-1,right=-1;};
struct Tree{
    vector<Stride> rows;
    vector<int> ids;
    vector<Node> tree;
    int split(int first,int end){
        int t=int(tree.size());
        Box b;
        for(int i=first;i<end;i++)b.merge(rows[ids[i]].box);
        tree.push_back({b,first,end});
        if(end-first<=8)return t;
        P size=b.hi-b.lo;
        int mid=(first+end)/2;
        auto centre=[&](int i){
            P q=rows[i].a+rows[i].b;
            return size.x>size.y?q.x:q.y;
        };
        std::nth_element(ids.begin()+first,ids.begin()+mid,ids.begin()+end,
                         [&](int u,int v){return centre(u)<centre(v);});
        int l=split(first,mid),r=split(mid,end);
        tree[t].left=l;tree[t].right=r;
        return t;
    }
    void build(){
        check(!rows.empty(),"missing segments");
        ids.resize(rows.size());
        std::iota(ids.begin(),ids.end(),0);
        split(0,int(ids.size()));
    }
    bool near(const Box& box,int i=0) const {
        const auto& n=tree[i];
        if(!n.box.hits(box))return false;
        return n.left<0||near(box,n.left)||near(box,n.right);
    }
    void test(const Box& box,const Polygon& p,int k,int j,int f,int i=0){
        const auto& n=tree[i];
        if(!n.box.hits(box))return;
        if(n.left>=0){
            test(box,p,k,j,f,n.left);
            test(box,p,k,j,f,n.right);
            return;
        }
        for(int a=n.begin;a<n.end;a++){
            auto& row=rows[ids[a]];
            if(row.box.hits(box)&&row.best>0)row.consider(p,k,j,f);
        }
    }
    void triangle(P a,P b,P c,int k,int j,int f){
        Box box;
        box.add(a);box.add(b);box.add(c);
        test(box,Polygon{{a,b,c},3},k,j,f);
    }
};

template<class T> vector<T> buffer(std::ifstream& f,int n){
    check(n>0&&n<=10000000,"array length");
    vector<T> v(n);
    f.read(reinterpret_cast<char*>(v.data()),sizeof(T)*n);
    check(bool(f),"truncated mesh");
    return v;
}
void scan(Tree& tree,const char* bin,const char* layout){
    std::ifstream file(bin,std::ios::binary),spec(layout);
    std::string key;int nm,np;
    check((spec>>key>>nm>>np)&&key=="SJ01"&&nm>0&&np>0,"layout");
    for(int i=0;i<nm;i++){
        int color,kind;double rough;
        check(bool(spec>>key>>color>>rough>>kind),"material");
    }
    int64_t total=0,nearby=0,instances=0;
    for(int k=0;k<np;k++){
        int nv,nf,ni,lod;std::streamoff offset;
        check((spec>>key>>offset>>nv>>nf>>ni>>lod)&&offset>=0,"prototype");
        file.seekg(offset);
        auto v=buffer<XYZ>(file,nv);
        auto faces=buffer<Face>(file,nf);
        file.seekg(sizeof(uint32_t)*nf,std::ios::cur);
        auto poses=buffer<Pose>(file,ni);
        Box local;
        for(auto a:v){
            check(std::isfinite(a.x)&&std::isfinite(a.y)&&std::isfinite(a.z),"vertex");
            local.add({a.x,a.y,a.z});
        }
        int triangles=0;
        for(auto f:faces){
            check(std::max({f.a,f.b,f.c,f.d})<v.size(),"vertex index");
            triangles+=1+(f.c!=f.d);
        }
        vector<P> world(v.size());
        for(int j=0;j<ni;j++){
            const Pose t=poses[j];
            check(t.scale>0&&std::isfinite(double(t.x)+t.y+t.z+t.scale+t.angle),"instance");
            double c=std::cos(double(t.angle))*t.scale,s=std::sin(double(t.angle))*t.scale;
            auto point=[&](double x,double y,double z){
                return P{t.x+c*x-s*y,t.y+s*x+c*y,t.z+t.scale*z};
            };
            Box box;
            for(double x:{local.lo.x,local.hi.x})for(double y:{local.lo.y,local.hi.y})
                for(double z:{local.lo.z,local.hi.z})box.add(point(x,y,z));
            total+=triangles;instances++;
            if(!tree.near(box))continue;
            nearby+=triangles;
            for(int i=0;i<nv;i++)world[i]=point(v[i].x,v[i].y,v[i].z);
            for(int i=0;i<nf;i++){
                auto f=faces[i];
                tree.triangle(world[f.a],world[f.b],world[f.c],k,j,i);
                if(f.c!=f.d)tree.triangle(world[f.a],world[f.c],world[f.d],k,j,i);
            }
        }
    }
    check(!(spec>>key)&&spec.eof(),"extra prototypes");
    std::cerr<<"segments "<<tree.rows.size()<<" prototypes "<<np<<" instances "<<instances
             <<" triangles "<<total<<" after_instance_cull "<<nearby<<'\n';
}
int main(int argc,char** argv){
    try{
        check(argc==3,"strip mesh.bin layout.txt <samples.txt >distance.txt");
        std::ios::sync_with_stdio(false);
        std::cin.tie(nullptr);
        Tree tree;
        int id,index,last=-1,at=-1;
        P p{},a{};
        while(std::cin>>id){
            check((std::cin>>index>>p.x>>p.y>>p.z)&&id>0&&
                  std::isfinite(p.x+p.y+p.z),"point");
            if(id!=last){
                check(id>last&&index==0&&(last<0||at>=1),"journey header");
            }else{
                check(index==at+1&&dot(p-a,p-a)<=.104002*.104002&&
                      std::abs(p.z-a.z)<=.02801,"stride");
                tree.rows.emplace_back(id,index,a,p);
            }
            a=p;last=id;at=index;
        }
        check(std::cin.eof()&&at>=1,"incomplete route");
        tree.build();
        scan(tree,argv[1],argv[2]);
        std::cout<<std::setprecision(16);
        for(const auto& s:tree.rows){
            std::cout<<s.route<<' '<<s.step<<' '<<std::sqrt(s.best)<<' '
                     <<s.proto<<' '<<s.instance<<' '<<s.face<<'\n';
        }
        std::cout.flush();
        check(bool(std::cout),"output error");
    }catch(const std::exception& e){
        std::cerr<<e.what()<<'\n';return 1;
    }
    return 0;
}
