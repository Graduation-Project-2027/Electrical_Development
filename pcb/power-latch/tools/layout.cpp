// Placement (simulated annealing) + 2-layer negotiated maze router for a board with NO plated holes.
// Through-hole pads exist on B only; vias are hand-soldered wires and may not sit under any body.
#include <bits/stdc++.h>
using namespace std; typedef double D;
struct R4{D x0,y0,x1,y1;};
struct Pad{bool via=false;string num,net;int layer;/*0 T,1 B,2 npth*/D x,y,w,h,drill;int n;};
struct Part{string ref;bool fixed;D x,y;int rot;vector<R4> crt;vector<Pad> pads;};
struct Zone{string net;int n;vector<pair<D,D>> p;};
D W,H; vector<Part> parts; vector<Zone> zones; vector<string> nets; map<string,int> nid;
int net(const string&s){ if(s=="-")return -1; auto it=nid.find(s); if(it!=nid.end())return it->second; nid[s]=nets.size(); nets.push_back(s); return nets.size()-1;}
bool bat(int n){ if(n<0)return false; const string&s=nets[n]; return s=="/BAT_L"||s=="/BAT_M"||s=="/SW_L"||s=="/SW_M";}
void rotp(int r,D x,D y,D&a,D&b){ // KiCad CCW on y-down screen
  if(r==0){a=x;b=y;}else if(r==90){a=y;b=-x;}else if(r==180){a=-x;b=-y;}else{a=-y;b=x;}}
R4 tr(const Part&p,const R4&r){D a,b,c,d;rotp(p.rot,r.x0,r.y0,a,b);rotp(p.rot,r.x1,r.y1,c,d);return{p.x+min(a,c),p.y+min(b,d),p.x+max(a,c),p.y+max(b,d)};}
Pad tp(const Part&p,const Pad&q){Pad o=q;D a,b;rotp(p.rot,q.x,q.y,a,b);o.x=p.x+a;o.y=p.y+b;if(p.rot%180)swap(o.w,o.h);return o;}
D clr(int a,int b){return bat(a)||bat(b)?1.0:0.5;}
mt19937_64 rng; D U(){return uniform_real_distribution<D>(0,1)(rng);}
D ov(const R4&a,const R4&b,D g){D x=min(a.x1,b.x1)-max(a.x0,b.x0)+g,y=min(a.y1,b.y1)-max(a.y0,b.y0)+g;return x>0&&y>0?min(x,y)*(1+.3*max(x,y)):0;}
R4 pr(const Pad&p){return{p.x-p.w/2,p.y-p.h/2,p.x+p.w/2,p.y+p.h/2};}
D rdist(const R4&a,const R4&b){D dx=max({a.x0-b.x1,b.x0-a.x1,0.0}),dy=max({a.y0-b.y1,b.y0-a.y1,0.0});return hypot(dx,dy);}
D INF=1e18,INFL=.3;
D WT=.5;
D zdist(const Zone&z,D x,D y);
struct Placer{ int N; vector<vector<R4>> C; vector<vector<Pad>> P; vector<vector<pair<int,int>>> np; vector<D> nc; vector<D> w;
 void upd(int i){C[i].clear();P[i].clear();for(auto&r:parts[i].crt)C[i].push_back(tr(parts[i],r));for(auto&q:parts[i].pads)P[i].push_back(tp(parts[i],q));}
 D pairc(int i,int j){ D s=0; for(auto&a:C[i])for(auto&b:C[j])s+=ov(a,b,INFL);
   if(rdist(C[i][0],C[j][0])<2||C[i].size()>1||C[j].size()>1) for(auto&a:P[i])for(auto&b:P[j]) if(a.n!=b.n&&a.layer==b.layer&&(bat(a.n)||bat(b.n))){D d=1.05-rdist(pr(a),pr(b)); if(d>0)s+=d;}
   return s;}
 D edge(int i){ if(parts[i].fixed)return 0; D s=0; for(auto&a:C[i]){s+=max(0.,.75-a.x0)+max(0.,a.x1-(W-.75))+max(0.,.75-a.y0)+max(0.,a.y1-(H-.75));} for(auto&q:P[i])if(q.layer==1)for(auto&z:zones)s+=max(0.,clr(q.n,z.n)+max(q.w,q.h)/2+.1-zdist(z,q.x,q.y)); return s*3;}
 D netc(int n){ // MST
   auto&v=np[n];int k=v.size();if(k<2)return 0;vector<D>d(k,INF);vector<char>u(k,0);D s=0;int c=0;u[0]=1;
   for(int t=1;t<k;t++){int b=-1;for(int i=0;i<k;i++)if(!u[i]){auto&p=P[v[c].first][v[c].second];auto&q=P[v[i].first][v[i].second];D e=max(0.,fabs(p.x-q.x)-.5)+max(0.,fabs(p.y-q.y)-.5)+(p.layer!=q.layer?1.5:0);d[i]=min(d[i],e);if(b<0||d[i]<d[b])b=i;}s+=d[b];u[b]=1;c=b;}
   return s*w[n];}
 D run(long it,bool warm=false){ N=parts.size();C.resize(N);P.resize(N);np.assign(nets.size(),{});w.assign(nets.size(),1);
  for(int i=0;i<N;i++){upd(i);for(int k=0;k<(int)P[i].size();k++)if(P[i][k].n>=0)np[P[i][k].n].push_back({i,k});}
  for(size_t n=0;n<nets.size();n++){if(nets[n]=="GND")w[n]=.25; if(nets[n]=="/G1"||nets[n]=="/G2")w[n]=1.5;if(bat(n))w[n]=1.4;}
  vector<int> mv;for(int i=0;i<N;i++)if(!parts[i].fixed)mv.push_back(i);
  nc.resize(nets.size());for(size_t n=0;n<nets.size();n++)nc[n]=netc(n);
  auto local=[&](int i,int ex){D s=edge(i);for(int j=0;j<N;j++)if(j!=i&&j!=ex)s+=pairc(i,j);return s;};
  for(long t=0;t<it;t++){ D f=(D)t/it; D T=warm?WT*pow(.03,f):8*pow(.0025,f); D lam=2+40*f*f; D span=warm?3.0*(1-f)+.5:max(.6,W*.6*pow(1-f,1.5)); if(warm)lam=42;
   int i=mv[rng()%mv.size()],j=-1; Part a=parts[i],b; D r=U();
   if(r<(warm?.05:.15)){j=mv[rng()%mv.size()];if(j==i)continue;b=parts[j];}
   D c0=local(i,-1)+(j>=0?local(j,i):0);
   set<int> ns;for(auto&q:P[i])if(q.n>=0)ns.insert(q.n);if(j>=0)for(auto&q:P[j])if(q.n>=0)ns.insert(q.n);
   D w0=0;for(int n:ns)w0+=nc[n];
   if(j>=0){swap(parts[i].x,parts[j].x);swap(parts[i].y,parts[j].y);if(U()<.5)swap(parts[i].rot,parts[j].rot);upd(j);}
   else{ if(r<.4)parts[i].rot=(rng()%4)*90; if(r>.3){parts[i].x+=(U()-.5)*span;parts[i].y+=(U()-.5)*span;} parts[i].x=round(min(max(parts[i].x,1.),W-1)*10)/10;parts[i].y=round(min(max(parts[i].y,1.),H-1)*10)/10;}
   upd(i); D c1=local(i,-1)+(j>=0?local(j,i):0); D w1=0;vector<pair<int,D>> nn;for(int n:ns){D v=netc(n);nn.push_back({n,v});w1+=v;}
   D de=lam*(c1-c0)+w1-w0; if(de<=0||U()<exp(-de/T)){for(auto&q:nn)nc[q.first]=q.second;}
   else{parts[i]=a;upd(i);if(j>=0){parts[j]=b;upd(j);}}
  }
  D s=0,o=0;for(D v:nc)s+=v;for(int i=0;i<N;i++){o+=edge(i);for(int j=0;j<i;j++)if(!parts[i].fixed||!parts[j].fixed)o+=pairc(i,j);}
  fprintf(stderr,"place wl=%.1f overlap=%.2f\n",s,o);return s+o*50;}
};
// ---------------- router
const D G=.25; int NX,NY; D TW=.6,VR=.9,VD=.9; 
struct Item{int n,layer;R4 r;D round;D hole;int part;};// hole>0 : drilled lead on top
D pd(const R4&r,D x,D y){D dx=max({r.x0-x,x-r.x1,0.}),dy=max({r.y0-y,y-r.y1,0.});return hypot(dx,dy);}
bool inpoly(const Zone&z,D x,D y){bool c=false;auto&p=z.p;for(size_t i=0,j=p.size()-1;i<p.size();j=i++)if((p[i].second>y)!=(p[j].second>y)&&x<(p[j].first-p[i].first)*(y-p[i].second)/(p[j].second-p[i].second)+p[i].first)c=!c;return c;}
D zdist(const Zone&z,D x,D y){if(inpoly(z,x,y))return 0;D b=INF;auto&p=z.p;for(size_t i=0,j=p.size()-1;i<p.size();j=i++){D ax=p[j].first,ay=p[j].second,bx=p[i].first,by=p[i].second,dx=bx-ax,dy=by-ay,t=max(0.,min(1.,((x-ax)*dx+(y-ay)*dy)/(dx*dx+dy*dy)));b=min(b,hypot(x-ax-t*dx,y-ay-t*dy));}return b;}
struct Router{ vector<Pad> pads;vector<R4> bodies;vector<array<D,4>> keep; int NC; 
 vector<vector<char>> okT,okV; vector<vector<float>> dist;// per net legality: okT[n][l*NC+c], okV[n][c]
 vector<vector<vector<int>>> term; // net->terminals->cells
 vector<vector<int>> path; vector<vector<int>> vias; // routed cells per net / via cells
 // occupancy: [cls][kind] kind0 track on layer, kind1 via
 vector<short> occ[2][2]; vector<float> hist;
 int id(int l,int x,int y){return l*NC+y*NX+x;}
 void build(){ NX=(int)(W/G)+1;NY=(int)(H/G)+1;NC=NX*NY;
  for(auto&p:parts){for(auto&q:p.pads)pads.push_back(tp(p,q));for(auto&c:p.crt)bodies.push_back(tr(p,c));}
  int M=nets.size();okT.assign(M,{});okV.assign(M,{});term.assign(M,{});path.assign(M,{});vias.assign(M,{});
  for(int n=0;n<M;n++){ okT[n].assign(2*NC,1);okV[n].assign(NC,1); const D e=.02;
   for(int y=0;y<NY;y++)for(int x=0;x<NX;x++){D X=x*G,Y=y*G;int c=y*NX+x; D ed=min({X,Y,W-X,H-Y});
     if(ed<1+TW/2){okT[n][c]=okT[n][NC+c]=0;} if(ed<1+VR)okV[n][c]=0;
     for(auto&b:bodies)if(pd(b,X,Y)<VR){okV[n][c]=0;break;}}
   auto stamp=[&](R4 r,D m,function<void(int,D)> f){for(int y=max(0,(int)((r.y0-m)/G));y<=min(NY-1,(int)((r.y1+m)/G)+1);y++)for(int x=max(0,(int)((r.x0-m)/G));x<=min(NX-1,(int)((r.x1+m)/G)+1);x++){D d=pd(r,x*G,y*G);if(d<m)f(y*NX+x,d);}};
   for(auto&q:pads){R4 r=pr(q);D c=clr(n,q.n);
     if(q.layer==2){stamp(r,3,[&](int k,D d){if(d<.3+TW/2){okT[n][k]=okT[n][NC+k]=0;}if(d<.5+VR)okV[n][k]=0;});continue;}
     if(q.layer==0){ if(q.n!=n)stamp(r,c+TW/2+e,[&](int k,D){okT[n][k]=0;}); stamp(r,(q.n==n?.5:c)+VR+e,[&](int k,D){okV[n][k]=0;}); }
     else{ if(q.n!=n)stamp(r,c+TW/2+e,[&](int k,D){okT[n][NC+k]=0;}); stamp(r,(q.n==n?.5:c)+VR+e,[&](int k,D){okV[n][k]=0;});
       R4 h{q.x,q.y,q.x,q.y};D hc=q.n==n?.5:c;if(!q.via)stamp(h,q.drill/2+hc+TW/2+e,[&](int k,D){okT[n][k]=0;});}}
   for(auto&z:zones)if(z.n!=n){D c=clr(n,z.n);for(int y=0;y<NY;y++)for(int x=0;x<NX;x++){D d=zdist(z,x*G,y*G);if(d<c+TW/2+e)okT[n][NC+y*NX+x]=0;if(d<c+VR+e)okV[n][y*NX+x]=0;}}
   // terminals; a pad lying in an own-net zone is part of that zone
   vector<vector<int>>&T=term[n];
   for(auto&z:zones)if(z.n==n){vector<int>v;for(int y=0;y<NY;y++)for(int x=0;x<NX;x++)if(inpoly(z,x*G,y*G)&&okT[n][NC+y*NX+x])v.push_back(NC+y*NX+x);T.push_back(v);}
   vector<int> hold;int ht=-1;
   for(auto&q:pads)if(q.n==n&&q.layer<2){ bool in=false;if(q.layer==1)for(auto&z:zones)if(z.n==n&&inpoly(z,q.x,q.y))in=true;if(in){if(q.via){for(int k:hold)T[0].push_back(k);hold.clear();}continue;}
     vector<int>legal,all;R4 r=pr(q);for(int y=max(0,(int)(r.y0/G));y<=min(NY-1,(int)(r.y1/G)+1);y++)for(int x=max(0,(int)(r.x0/G));x<=min(NX-1,(int)(r.x1/G)+1);x++){D X=x*G,Y=y*G;if(q.via&&hypot(X-q.x,Y-q.y)>.6)continue;if(q.layer==1&&!q.via){D rr=min(q.w,q.h)/2,ax=max(0.,fabs(X-q.x)-(q.w/2-rr)),ay=max(0.,fabs(Y-q.y)-(q.h/2-rr));if(hypot(ax,ay)>rr-.2)continue;}if(X<r.x0+.12||X>r.x1-.12||Y<r.y0+.12||Y>r.y1-.12)continue;int k=(q.layer)*NC+y*NX+x;all.push_back(k);if(okT[n][k])legal.push_back(k);}
     if(legal.empty()){legal=all;for(int k:all)okT[n][k]=1;} if(q.via&&q.layer==0){hold=legal;continue;} if(q.via){for(int k:hold)legal.push_back(k);hold.clear();} T.push_back(legal);}
  }
  for(int c=0;c<2;c++){occ[c][0].assign(2*NC,0);occ[c][1].assign(NC,0);} hist.assign(2*NC,0);
 }
 void mark(int n,int s){ // stamp net copper as centre-forbidden area for both classes
  for(int c=0;c<2;c++){D cl=(bat(n)||c)?1.:.5;
   auto st=[&](vector<short>&g,int off,const vector<pair<int,D>>&src){ // union stamp
     static thread_local vector<int> seen;static thread_local int tick=0;if((int)seen.size()<2*NC){seen.assign(2*NC,0);}tick++;
     for(auto&q:src){int x0=q.first%NX,y0=q.first/NX;int m=(int)(q.second/G)+1;D r2=(q.second-1e-9)*(q.second-1e-9)/(G*G);for(int y=max(0,y0-m);y<=min(NY-1,y0+m);y++)for(int x=max(0,x0-m);x<=min(NX-1,x0+m);x++)if((x-x0)*(x-x0)+(y-y0)*(y-y0)<r2){int k=y*NX+x;if(seen[k]!=tick){seen[k]=tick;g[off+k]+=s;}}}};
   vector<pair<int,D>> a[2],v; for(int k:path[n]){int l=k/NC;a[l].push_back({k%NC,cl+TW+.02});v.push_back({k%NC,cl+TW/2+VR+.02});}
   for(int k:vias[n]){for(int l=0;l<2;l++)a[l].push_back({k,cl+TW/2+VR+.02});v.push_back({k,max(cl+2*VR,0.)+.02});}
   st(occ[c][0],0,a[0]);st(occ[c][0],NC,a[1]);st(occ[c][1],0,v);}
 }
 D pres=1; bool hard=false; int left_=0; // hard: never enter occupied cells (used for GND, routed last)
 bool route(int n){ auto T=term[n];path[n].clear();vias[n].clear();if(T.size()<2)return true;int c=bat(n);
  vector<char> inT(2*NC,0);vector<int> comp; vector<char> done(T.size(),0);done[0]=1;comp=T[0];bool ok=true;
  vector<int> owner(2*NC,-1);for(size_t t=0;t<T.size();t++)for(int k:T[t])owner[k]=t;
  for(size_t left=T.size()-1;left>0;left--){ vector<float> d(2*NC,1e9f);vector<int> pv(2*NC,-1);
   priority_queue<pair<float,int>,vector<pair<float,int>>,greater<>> q;for(int k:comp){d[k]=0;q.push({0,k});}int goal=-1;
   while(!q.empty()){auto[dk,k]=q.top();q.pop();if(dk>d[k])continue;if(owner[k]>=0&&!done[owner[k]]){goal=k;break;}
    int l=k/NC,cc=k%NC,x=cc%NX,y=cc/NX;
    for(int dy=-1;dy<=1;dy++)for(int dx=-1;dx<=1;dx++){if(!dx&&!dy)continue;int X=x+dx,Y=y+dy;if(X<0||Y<0||X>=NX||Y>=NY)continue;int m=id(l,X,Y);if(!okT[n][m]||(hard&&occ[c][0][m]))continue;
      float cst=(dx&&dy?1.41421f:1.f)*(1+hist[m])*(1+pres*occ[c][0][m]);if(dk+cst<d[m]){d[m]=dk+cst;pv[m]=k;q.push({d[m],m});}}
    if(okV[n][cc]&&!(hard&&occ[c][1][cc])){int m=(1-l)*NC+cc;if(okT[n][m]&&!(hard&&occ[c][0][m])){float cst=40*(1+.2f*(hist[cc]+hist[NC+cc]))*(1+pres*occ[c][1][cc]);if(dk+cst<d[m]){d[m]=dk+cst;pv[m]=k;q.push({d[m],m});}}}
   }
   if(goal<0&&hard){ok=false;left_++;for(size_t t=0;t<T.size();t++)if(!done[t]){done[t]=1;comp=T[t];break;}continue;} // count islands
   if(goal<0){ok=false;break;}
   done[owner[goal]]=1;for(int k:T[owner[goal]])comp.push_back(k);
   for(int k=goal;k>=0;k=pv[k]){path[n].push_back(k);comp.push_back(k);int p=pv[k];if(p>=0&&p/NC!=k/NC)vias[n].push_back(k%NC);}
   segs[n].push_back({});for(int k=goal;k>=0;k=pv[k])segs[n].back().push_back(k);
  }
  return ok;}
 vector<vector<vector<int>>> segs;
 int conflicts(int n){int c=bat(n),s=0;for(int k:path[n])if(occ[c][0][k]>1||(occ[c][0][k]>0&&false))s++;for(int k:vias[n])if(occ[c][1][k]>1)s++;return s;}
 int conf2(int n){ // occupancy excluding self
  int c=bat(n),s=0;for(int k:path[n])if(occ[c][0][k]>1)s++;for(int k:vias[n])if(occ[c][1][k]>1)s+=3;return s;} // own stamp counts exactly 1
 int run(int iters,bool verbose){ int M=nets.size();segs.assign(M,{});vector<int> ord(M);iota(ord.begin(),ord.end(),0);
  sort(ord.begin(),ord.end(),[&](int a,int b){return term[a].size()<term[b].size();});int fail=0,best=1e9;bool joined=false;int it0=0,stop=iters;int gn=nid.count("GND")?nid["GND"]:-1;ord.erase(remove(ord.begin(),ord.end(),gn),ord.end());
  for(int it=0;it<stop;it++){ pres=.3*pow(1.25,min(it-it0,26));int rr=0;fail=0;int tot=0;
   for(int n:ord){ if(term[n].size()<2)continue; if(it>0&&it%15){if(conf2(n)==0)continue;}
     if(it>0)mark(n,-1);segs[n].clear();if(!route(n)){fail++;}mark(n,1);rr++;}
   for(int n:ord)if(term[n].size()>1){int k=conf2(n);tot+=k;if(k){int c=bat(n);for(int p:path[n])if(occ[c][0][p]>1)hist[p]+=.4;for(int v:vias[n])if(occ[c][1][v]>1){hist[v]+=1;hist[NC+v]+=1;}}}
   best=min(best,tot+1000*fail);if(verbose&&it%10==0)fprintf(stderr," it%d conf=%d fail=%d\n",it,tot,fail);
   if(tot==0&&fail==0){ if(gn<0||joined)return 0; hard=true;left_=0;segs[gn].clear();bool g=route(gn);hard=false;mark(gn,1);if(verbose)fprintf(stderr," signals done at it%d, GND islands left %d\n",it,g?0:left_);if(g)return 0; joined=true;ord.push_back(gn);mark(gn,-1);segs[gn].clear();route(gn);mark(gn,1);best=1e9;it0=it;stop=min(iters*2,it+iters);continue;} /* then negotiate GND together with the signals */ if(it==0&&fail)break; if((it-it0==50&&tot>70)||(it-it0==110&&tot>25))break;}
  if(fail&&verbose)for(int n:ord){auto g=segs[n].size()+1;if(term[n].size()>1&&g<term[n].size())fprintf(stderr,"  unroutable %s %zu/%zu\n",nets[n].c_str(),g,term[n].size());}
  return best;}
};
int main(int c,char**v){ string inf=v[1],outf=v[2];int seed=atoi(v[3]);long it=atol(v[4]);int ri=atoi(v[5]);if(c>6)TW=atof(v[6]);if(c>7)INFL=atof(v[7]);rng.seed(seed);
 ifstream f(inf);string t;while(f>>t){ if(t=="BOARD")f>>W>>H; else if(t=="PART"){Part p;int fx,nc,np;f>>p.ref>>fx>>p.x>>p.y>>p.rot>>nc;p.fixed=fx;p.crt.resize(nc);for(auto&r:p.crt)f>>r.x0>>r.y0>>r.x1>>r.y1;f>>np;p.pads.resize(np);for(auto&q:p.pads){f>>q.num>>q.net>>q.layer>>q.x>>q.y>>q.w>>q.h>>q.drill;q.n=net(q.net);q.via=p.ref[0]=='V';}if(!fx&&it>0){p.x=1+U()*(W-2);p.y=12+U()*(H-13);}parts.push_back(p);}
  else if(t=="ZONE"){Zone z;int n;f>>z.net>>n;z.n=net(z.net);z.p.resize(n);for(auto&q:z.p)f>>q.first>>q.second;zones.push_back(z);}}
 if(c>9)WT=atof(v[9]);if(it>0){Placer P;P.run(it);}else if(it<0){Placer P;P.run(-it,true);}
 auto r_=make_unique<Router>();r_->build();int res=r_->run(ri,true);
 auto T0=chrono::steady_clock::now();D budget=c>8?atof(v[8]):0;INFL=.45;Placer Q;Q.N=parts.size();Q.C.resize(Q.N);Q.P.resize(Q.N);for(int i=0;i<Q.N;i++)Q.upd(i);
 auto ovl=[&](int i){D s=Q.edge(i);for(int j=0;j<Q.N;j++)if(j!=i)s+=Q.pairc(i,j);return s;};
 while(res>0&&res<220&&chrono::duration<D>(chrono::steady_clock::now()-T0).count()<budget){
  vector<pair<D,D>> cf;for(size_t n=0;n<nets.size();n++)if(r_->conf2(n)){int cc=bat(n);for(int k:r_->path[n])if(r_->occ[cc][0][k]>1)cf.push_back({k%r_->NC%NX*G,k%r_->NC/NX*G});}
  if(cf.empty())for(auto&q:r_->pads)if(q.n>=0&&nets[q.n]=="GND"&&q.layer==0)cf.push_back({q.x,q.y}); // only GND left: make room near its pads
  if(cf.empty())break; auto save=parts;int moved=0;
  for(int t=0;t<400&&moved<2;t++){auto z=cf[rng()%cf.size()];int i=rng()%parts.size();if(parts[i].fixed||hypot(parts[i].x-z.first,parts[i].y-z.second)>6)continue;Part a=parts[i];D o0=ovl(i);
    parts[i].x+=round((U()-.5)*30)/10;parts[i].y+=round((U()-.5)*30)/10;if(U()<.15)parts[i].rot=(parts[i].rot+180)%360;Q.upd(i);if(ovl(i)>max(.02,o0)){parts[i]=a;Q.upd(i);}else moved++;}
  auto n_=make_unique<Router>();n_->build();int rs=n_->run(60,false);if(rs<=res){if(rs<res)fprintf(stderr," nudge %d\n",rs);res=rs;r_=move(n_);}else{parts=save;for(int i=0;i<Q.N;i++)Q.upd(i);}}
 Router&r=*r_;int nv=0;D len=0;for(auto&x:r.vias)nv+=x.size();for(auto&x:r.path)len+=x.size()*G;
 fprintf(stderr,"seed %d result=%d vias=%d len=%.0f\n",seed,res,nv,len);
 ofstream o(outf);o<<"RESULT "<<res<<" "<<nv<<" "<<len<<" "<<TW<<"\n";for(auto&p:parts)o<<"PART "<<p.ref<<" "<<p.x<<" "<<p.y<<" "<<p.rot<<"\n";
 for(size_t n=0;n<nets.size();n++){for(int k:r.vias[n])o<<"VIA "<<nets[n]<<" "<<(k%NX)*G<<" "<<(k/NX)*G<<"\n";
  for(auto&s:r.segs[n]){size_t a=0;for(size_t i=1;i<s.size();i++){bool end=i+1==s.size();int l=s[i]/r.NC,la=s[a]/r.NC;if(l!=la){a=i;continue;}
    auto XY=[&](int k){return pair<int,int>{k%r.NC%NX,k%r.NC/NX};};
    bool turn=end||s[i+1]/r.NC!=l;if(!turn){auto A=XY(s[i-1]),B=XY(s[i]),C=XY(s[i+1]);turn=(B.first-A.first!=C.first-B.first)||(B.second-A.second!=C.second-B.second);}
    if(turn){auto A=XY(s[a]),B=XY(s[i]);o<<"SEG "<<nets[n]<<" "<<l<<" "<<A.first*G<<" "<<A.second*G<<" "<<B.first*G<<" "<<B.second*G<<"\n";a=i;}}}}
}
