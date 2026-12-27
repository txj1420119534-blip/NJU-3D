// 2x temporal reconstruction. The four phases land on different output texels.
// Store unwarped radiance and ray depth. Interpolate history only across the
// same surface. A change in camera space is measured for each new 3D sample.
struct Tap{V color;float depth;};
vector<Tap> oldFrame;
void resolve(const vector<History>& low,const vector<Pixel>& buf,int w,int h,
             const Lens& before,float jx,float jy){
    const int W=w*2,H=h*2;
    const int sx=jx>0,sy=jy>0;
    vector<Tap> now(W*H);
    vector<uint8_t> out(W*H*3);
    bool valid=oldFrame.size()==now.size();
    #pragma omp parallel for
    for(int y=0;y<h;y++)for(int x=0;x<w;x++){
        int l=y*w+x;
        auto s=low[l];
        V delta=buf[l].pos-before.eye;
        float z=dot(delta,before.fwd);
        float k=before.focal*2/max(.0001f,z);
        float px=dot(delta,before.right)*k+w-.5f,py=-dot(delta,before.up)*k+h-.5f;
        float depth=len(delta);
        float speed=sqrtf(sq(px-2*x-sx)+sq(py-2*y-sy));
        int nx=x+1-2*sx,ny=y+1-2*sy;
        nx=max(0,min(w-1,nx));ny=max(0,min(h-1,ny));
        auto b=low[y*w+nx],c=low[ny*w+x],d=low[ny*w+nx];
        for(int j=0;j<2;j++)for(int i=0;i<2;i++){
            int a=i==sx?0:1,t=j==sy?0:1;
            V rt=a?(t?(s.rgb+b.rgb+c.rgb+d.rgb)*.25f:(s.rgb+b.rgb)*.5f):(t?(s.rgb+c.rgb)*.5f:s.rgb);
            int ix=2*x+i,iy=2*y+j,n=iy*W+ix;
            V col=rt;
            if(valid&&z>0&&px>1&&py>1&&px<W-2&&py<H-2){
                float u=px+i-sx,v=py+j-sy;
                int m=int(v)*W+int(u);
                const Tap *r=&oldFrame[m];
                float tolerance=.014f*depth+.012f;
                if(fabsf(r[0].depth-depth)<tolerance){
                    V hist=mix(mix(r[0].color,r[1].color,u-int(u)),mix(r[W].color,r[W+1].color,u-int(u)),v-int(v));
                    float change=fabsf(rt.y-hist.y);
                    float weight=(a||t?.872f:.54f)/(1+change*1.57f+speed*.012f);
                    col=mix(rt,hist,weight);
                }
            }
            now[n]={col,s.depth};
            col=col*(1-.575f*(sq(float(ix)/W-.5f)+sq(float(iy-H/2)/W)));
            out[3*n]=tone(col.x);out[3*n+1]=tone(col.y);out[3*n+2]=tone(col.z);
        }
    }
    oldFrame.swap(now);
    if(fwrite(out.data(),1,out.size(),stdout)!=out.size())throw std::runtime_error("pipe failed");
}
