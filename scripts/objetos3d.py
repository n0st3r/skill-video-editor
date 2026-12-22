"""Objetos 3D procedurais do estilo Air-Back (SDF + ray marching na GPU, OpenGL 3.3).
Material físico, reflexo de estúdio, sombra suave, oclusão e vidro. Nada é baixado: tudo nasce do código.
python objetos3d.py Anton.ttf folha.jpg   -> folha com 3 instantes de cada objeto"""
import sys, math
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

SIZE, SS = 720, 2                       # lado do quadro final e superamostragem
CENA = dict(balao=1, claquete=2, raio=3, engrenagens=4, play=5, estrela=6, ampulheta=7)
VISTA = {1: 1.6, 2: 2.4, 3: 1.6, 4: 1.6, 5: 1.7, 6: 1.5, 7: 1.75}   # meia largura do quadro, em unidades da cena
BATE = .26                              # instante em que a claquete fecha, no tempo do shader

FRAG = r"""
#version 330
uniform int scene; uniform float T; uniform float view; uniform mat3 R; uniform vec2 res; uniform sampler2D tex;
out vec4 frag;
const float PI=3.14159265;
float smin(float a,float b,float k){float h=max(k-abs(a-b),0.)/k;return min(a,b)-h*h*k*.25;}
mat2 rot(float a){float c=cos(a),s=sin(a);return mat2(c,s,-s,c);}
float box2(vec2 p,vec2 b,float r){vec2 q=abs(p)-b+r;return length(max(q,0.))+min(max(q.x,q.y),0.)-r;}
float box3(vec3 p,vec3 b,float r){vec3 q=abs(p)-b+r;return length(max(q,0.))+min(max(q.x,max(q.y,q.z)),0.)-r;}
float cyl(vec3 p,float r,float h,float e){vec2 d=vec2(length(p.xz)-r+e,abs(p.y)-h+e);return min(max(d.x,d.y),0.)+length(max(d,0.))-e;}
float ext(float d,float z,float h,float r){vec2 w=vec2(d+r,abs(z)-h+r);return min(max(w.x,w.y),0.)+length(max(w,0.))-r;}
float tri(vec2 p,vec2 a,vec2 b,vec2 c){
  vec2 e0=b-a,e1=c-b,e2=a-c,v0=p-a,v1=p-b,v2=p-c;
  vec2 q0=v0-e0*clamp(dot(v0,e0)/dot(e0,e0),0.,1.),q1=v1-e1*clamp(dot(v1,e1)/dot(e1,e1),0.,1.),q2=v2-e2*clamp(dot(v2,e2)/dot(e2,e2),0.,1.);
  float s=sign(e0.x*e2.y-e0.y*e2.x);
  vec2 d=min(min(vec2(dot(q0,q0),s*(v0.x*e0.y-v0.y*e0.x)),vec2(dot(q1,q1),s*(v1.x*e1.y-v1.y*e1.x))),vec2(dot(q2,q2),s*(v2.x*e2.y-v2.y*e2.x)));
  return -sqrt(d.x)*sign(d.y);}
float bolt2(vec2 p){
  vec2 v[7]=vec2[7](vec2(-.05,1.2),vec2(-.7,-.12),vec2(-.1,-.12),vec2(-.35,-1.2),vec2(.7,.28),vec2(.1,.28),vec2(.5,1.2));
  float d=dot(p-v[0],p-v[0]),s=1.;
  for(int i=0,j=6;i<7;j=i,i++){vec2 e=v[j]-v[i],w=p-v[i];vec2 b=w-e*clamp(dot(w,e)/dot(e,e),0.,1.);d=min(d,dot(b,b));
    bvec3 c=bvec3(p.y>=v[i].y,p.y<v[j].y,e.x*w.y>e.y*w.x);if(all(c)||all(not(c)))s=-s;}
  return s*sqrt(d);}
float star2(vec2 p,float r,float rf){
  const vec2 k1=vec2(.809016994,-.587785252),k2=vec2(-.809016994,-.587785252);
  p.x=abs(p.x);p-=2.*max(dot(k1,p),0.)*k1;p-=2.*max(dot(k2,p),0.)*k2;p.x=abs(p.x);p.y-=r;
  vec2 ba=rf*vec2(-k1.y,k1.x)-vec2(0,1);float h=clamp(dot(p,ba)/dot(ba,ba),0.,r);
  return length(p-ba*h)*sign(p.y*ba.x-p.x*ba.y);}
float gear2(vec2 p,float n,float ang){
  float r=.06*n,l=length(p),s=2.*PI/n,a=atan(p.y,p.x)-ang;a=mod(a+s*.5,s)-s*.5;vec2 q=l*vec2(cos(a),sin(a));
  float w=mix(.108,.058,smoothstep(r-.07,r+.09,q.x));
  float d=smin(l-r+.065,max(abs(q.y)-w,abs(q.x-r+.02)-.1),.04);
  d=max(d,.085+.004*n-l);                                   // furo do eixo
  if(n>6.5){float m=n>10.?6.:5.,sa=2.*PI/m,b=atan(p.y,p.x)-ang;b=mod(b+sa*.5,sa)-sa*.5;vec2 h=l*vec2(cos(b),sin(b))-vec2(r*.56,0);d=max(d,.0135*n-length(h));}
  return d;}
float mesh(float n1,float n2,float th,float ph){return ph+PI-PI/n2+(ph-th)*n1/n2;}
float gearr(vec3 p,float n,float a){float d=ext(gear2(p.xy,n,a),p.z,.17,.035);float r=.06*n;
  return max(d,-ext(abs(length(p.xy)-r*.56)-r*.30,abs(p.z)-.20,.055,.02));}   // rebaixo nas faces
vec2 U(vec2 a,vec2 b){return a.x<b.x?a:b;}
float hgR(float y){return mix(.055,.56,smoothstep(.0,.62,abs(y)))*(1.-.12*smoothstep(.75,1.08,abs(y)));}

vec2 map(vec3 w){
  vec3 p=R*w;vec2 r=vec2(1e3,0);
  if(scene==1){
    vec2 q=p.xy-vec2(0,.12);float d=smin(box2(q,vec2(1.18,.78),.5),tri(p.xy,vec2(-.72,-.35),vec2(-.1,-.5),vec2(-.88,-1.12))-.05,.12);
    r=vec2(ext(d,p.z,.27,.2),1);
    for(int i=0;i<3;i++){float b=max(0.,sin(T*10.-float(i)*.9));r=U(r,vec2(length(p-vec3(float(i-1)*.52,.10+.17*b,.30))-.175,2));}
  }else if(scene==2){
    r=vec2(box3(p-vec3(0,-.34,0),vec3(1.2,.68,.075),.05),3);
    r=U(r,vec2(box3(p-vec3(0,.45,.0),vec3(1.2,.125,.10),.03),4));
    float k=clamp((T-.10)/.16,0.,1.);float a=.62*(1.-k*k)+.10*exp(-max(T-.26,0.)*14.)*abs(sin(max(T-.26,0.)*38.));
    vec3 q=p-vec3(-1.2,.585,0);q.xy=rot(-a)*q.xy;r=U(r,vec2(box3(q-vec3(1.2,.125,0),vec3(1.2,.125,.10),.03),5));
    vec3 c=p-vec3(-1.05,.58,0);r=U(r,vec2(cyl(c.xzy,.085,.15,.02),6));
  }else if(scene==3){
    float d=bolt2(p.xy);r=vec2(max((d*.75+abs(p.z)-.10)/1.25,abs(p.z)-.24)-.03,7);
  }else if(scene==4){
    float th=T*3.4;vec2 c1=vec2(-.36,-.22),c2=c1+1.215*vec2(cos(.75),sin(.75)),c3=c1+1.155*vec2(cos(-.42),sin(-.42));
    r=vec2(gearr(p-vec3(c1,0),12.,th),8);
    r=U(r,vec2(gearr(p-vec3(c2,0),8.,mesh(12.,8.,th,.75)),9));
    r=U(r,vec2(gearr(p-vec3(c3,0),7.,mesh(12.,7.,th,-.42)),10));
    vec3 q=p-vec3(c1,0);r=U(r,vec2(cyl(q.xzy,.115,.24,.03),6));q=p-vec3(c2,0);r=U(r,vec2(cyl(q.xzy,.10,.24,.03),6));q=p-vec3(c3,0);r=U(r,vec2(cyl(q.xzy,.095,.24,.03),6));
  }else if(scene==5){
    r=vec2(ext(box2(p.xy,vec2(.92,.66),.24),p.z,.22,.12),11);
    r=U(r,vec2(ext(tri(p.xy,vec2(-.22,.33),vec2(-.22,-.33),vec2(.36,0))-.04,p.z-.22,.09,.04),12));
    vec3 q=p;q.yz=rot(-.46)*q.yz;q.xy=rot(.30)*q.xy;float a=atan(q.z,q.x)+T*1.6,l=length(q.xz);
    float b=max(abs(l-1.38)-.012,abs(q.y)-.235);
    float s=2.*PI/44.,aa=(mod(a,s)-s*.5)*l;b=max(b,-max(abs(l-1.38)-.1,box2(vec2(aa,abs(q.y)-.187),vec2(.048,.026),.012)));
    r=U(r,vec2(b*.8,13));
  }else if(scene==6){
    float d=star2(p.xy,1.12,.47);r=vec2((d*.55+abs(p.z))/1.142-.045,14);
  }else{
    r=vec2(cyl(p-vec3(0,1.17,0),.78,.10,.04),15);r=U(r,vec2(cyl(p+vec3(0,1.17,0),.78,.10,.04),15));
    r=U(r,vec2(cyl(p-vec3(0,1.04,0),.66,.05,.02),6));r=U(r,vec2(cyl(p+vec3(0,1.04,0),.66,.05,.02),6));
    float a=atan(p.z,p.x);float s=2.*PI/3.;a=mod(a+s*.5+.5,s)-s*.5;vec3 q=vec3(length(p.xz)*cos(a),p.y,length(p.xz)*sin(a))-vec3(.68,0,0);
    r=U(r,vec2(max(abs(p.y)-1.15,length(q.xz)-.045-.022*exp(-pow(abs(p.y)*7.,2.))-.016*exp(-pow((abs(p.y)-.8)*12.,2.))),15));
    float f=clamp(T/2.1,0.,1.),l=length(p.xz),in_=(l-hgR(p.y)+.045)*.6;
    float top=max(in_,max(p.y-mix(.80,.40,f)-.22*l*0.+.16*(1.-smoothstep(0.,.4,l)),-p.y-.02));
    float bot=max(in_,max(p.y-(-1.+mix(.18,.52,f))+.55*l-.12,-p.y-1.05));
    r=U(r,vec2(min(min(top,bot*.85),max(l-.020-.004*sin(p.y*60.+T*50.),abs(p.y+.35)-.42)),16));
  }
  return r;}
float glass(vec3 w){vec3 p=R*w;return max((length(p.xz)-hgR(p.y))*.6,abs(p.y)-1.0);}
vec3 nrm(vec3 p){vec2 e=vec2(.0012,-.0012);return normalize(e.xyy*map(p+e.xyy).x+e.yyx*map(p+e.yyx).x+e.yxy*map(p+e.yxy).x+e.xxx*map(p+e.xxx).x);}
vec3 nrmG(vec3 p){vec2 e=vec2(.0012,-.0012);return normalize(e.xyy*glass(p+e.xyy)+e.yyx*glass(p+e.yyx)+e.yxy*glass(p+e.yxy)+e.xxx*glass(p+e.xxx));}
float hash(vec3 p){p=fract(p*.3183099+.1);p*=17.;return fract(p.x*p.y*p.z*(p.x+p.y+p.z));}
// estúdio: softboxes retangulares + horizonte, para reflexos nítidos em metal e plástico
float soft(vec3 d,vec3 n,vec3 u,vec2 s,float e){float k=dot(d,n);if(k<=0.)return 0.;vec3 v=cross(n,u);vec2 q=abs(vec2(dot(d,v),dot(d,u))/k)-s;return smoothstep(e,-e,max(q.x,q.y));}
vec3 env(vec3 d,float ro){
  float e=.06+ro*1.1;vec3 c=mix(vec3(.05,.055,.07),vec3(.30,.33,.38),smoothstep(-.6,1.,d.y));
  c+=vec3(3.4,3.2,2.9)*soft(d,normalize(vec3(.45,.85,.45)),normalize(vec3(-.4,.45,-.5)),vec2(.55,.38),e)/(1.+ro*1.5);
  c+=vec3(.7,1.3,2.4)*soft(d,normalize(vec3(-1.,.15,.25)),vec3(0,1,0),vec2(.28,1.1),e)/(1.+ro);
  c+=vec3(2.3,1.3,.6)*soft(d,normalize(vec3(1.,-.1,-.15)),vec3(0,1,0),vec2(.25,.9),e)/(1.+ro);
  c+=vec3(.5)*soft(d,normalize(vec3(0,.1,1.)),vec3(0,1,0),vec2(.9,.12),e);
  return c;}
struct M{vec3 al;float me;float ro;vec3 em;float cc;};
vec3 lin(vec3 c){return pow(c,vec3(2.2));}
M mat(float id,vec3 w){
  vec3 p=R*w;M m=M(vec3(.8),0.,.3,vec3(0),0.);
  if(id<1.5){m.al=lin(mix(vec3(.93,.95,1.),vec3(1.),.5));m.ro=.22;m.cc=1.;}
  else if(id<2.5){m.al=lin(vec3(1.,.74,.03));m.ro=.18;m.cc=1.;m.em=m.al*.12;}
  else if(id<3.5){m.al=vec3(.018,.02,.024);m.ro=.28;m.cc=.8;if(p.z>.06){vec4 t=texture(tex,vec2(p.x/2.4+.5,.5-(p.y+.34)/1.36));m.al=mix(m.al,vec3(.88),t.r);m.ro=mix(.28,.55,t.r);}}
  else if(id<5.5){float x=p.x,y=p.y;if(id>4.5){float k=clamp((T-.10)/.16,0.,1.);float a=.62*(1.-k*k);vec2 q=rot(-a)*(p.xy-vec2(-1.2,.585));x=q.x-1.2;y=-q.y;}
    float s=smoothstep(-.02,.02,abs(fract((x+y*.9)*1.55)-.5)-.25);m.al=mix(vec3(.02),vec3(.86),s);m.ro=.25;m.cc=.9;}
  else if(id<6.5){m.al=vec3(.72,.74,.78);m.me=1.;m.ro=.16;}
  else if(id<7.5){m.al=lin(vec3(1.,.74,.08));m.me=.9;m.ro=.17;float pu=.75+.25*sin(T*42.);m.em=vec3(1.,.42,.02)*.16*pu;m.cc=1.;}
  else if(id<8.5){m.al=vec3(.62,.66,.72);m.me=1.;m.ro=.24;}
  else if(id<9.5){m.al=vec3(1.,.60,.16);m.me=1.;m.ro=.20;}
  else if(id<10.5){m.al=vec3(.10,.32,.85);m.me=.85;m.ro=.24;m.cc=.6;}
  else if(id<11.5){m.al=lin(mix(vec3(.80,.02,.04),vec3(1.,.13,.10),smoothstep(-.7,.7,p.y)));m.ro=.16;m.cc=1.;m.em=vec3(.35,.01,.01)*.35;}
  else if(id<12.5){m.al=vec3(.92);m.ro=.2;m.cc=1.;m.em=vec3(.25);}
  else if(id<13.5){vec3 q=p;q.yz=rot(-.46)*q.yz;q.xy=rot(.30)*q.xy;float a=(atan(q.z,q.x)+T*1.6)/(2.*PI)*22.;float f=fract(a),i=mod(floor(a),4.);
    float k=smoothstep(.0,.02,min(f-.07,.93-f))*smoothstep(.0,.01,.135-abs(q.y));
    vec3 c=i<.5?vec3(1.,.55,.08):i<1.5?vec3(.1,.55,1.):i<2.5?vec3(1.,.12,.3):vec3(.1,.85,.55);c*=.45+.75*smoothstep(-.13,.13,q.y);
    m.al=vec3(.02);m.ro=.18;m.cc=1.;m.em=c*k*.85;}
  else if(id<14.5){m.al=vec3(1.,.66,.14);m.me=1.;m.ro=.15;m.em=vec3(.10,.05,.0);}
  else if(id<15.5){m.al=vec3(1.,.62,.26);m.me=1.;m.ro=.20;}
  else{float h=hash(floor(p*95.));m.al=lin(vec3(1.,.70,.20))*(.72+.5*h);m.ro=.75;m.em=vec3(1.,.42,.06)*(.10+.5*step(.985,h));}
  return m;}
float shadow(vec3 p,vec3 l){float r=1.,t=.03;for(int i=0;i<34;i++){float h=map(p+l*t).x;r=min(r,9.*h/t);t+=clamp(h,.025,.16);if(r<.004||t>2.6)break;}r=clamp(r,0.,1.);return r*r*(3.-2.*r);}
float ao(vec3 p,vec3 n){float o=0.,s=1.;for(int i=1;i<=5;i++){float h=.045*float(i);o+=(h-map(p+n*h).x)*s;s*=.72;}return clamp(1.-2.6*o,0.,1.);}
float ggx(vec3 n,vec3 v,vec3 l,float ro){vec3 h=normalize(v+l);float a=max(ro*ro,.012),d=max(dot(n,h),0.);d=d*d*(a*a-1.)+1.;float D=a*a/(PI*d*d),k=(ro+1.)*(ro+1.)/8.,nv=max(dot(n,v),.02),nl=max(dot(n,l),0.);
  return D/(4.*(nv*(1.-k)+k)*(nl*(1.-k)+k));}
const vec3 L1=vec3(.4216,.7027,.5730),L2=vec3(-.8729,.2182,.4364),L3=vec3(.7071,.1414,-.6928);
vec3 lit(vec3 p,vec3 n,vec3 v,M m,bool full){
  vec3 F0=mix(vec3(.04),m.al,m.me),c=vec3(0);float nv=max(dot(n,v),0.),o=full?ao(p,n):1.,s=full?shadow(p+n*.004,L1):1.;
  vec3 kd=m.al*(1.-m.me);
  vec3 L[3]=vec3[3](L1,L2,L3);vec3 C[3]=vec3[3](vec3(3.3,3.1,2.8)*s,vec3(.35,.65,1.2),vec3(1.7,1.1,.6));
  for(int i=0;i<3;i++){float nl=max(dot(n,L[i]),0.);vec3 h=normalize(v+L[i]);vec3 F=F0+(1.-F0)*pow(1.-max(dot(h,v),0.),5.);
    c+=(kd*(1.-F)/PI*1.5+F*min(ggx(n,v,L[i],m.ro),12.)*.55)*nl*C[i];}
  c+=kd*mix(vec3(.16,.15,.15),vec3(.50,.54,.60),n.y*.5+.5)*o;
  return c+m.em;}
vec3 fres(vec3 F0,float nv,float ro){return F0+(max(vec3(1.-ro),F0)-F0)*pow(1.-nv,5.);}
bool march(vec3 ro,vec3 rd,float a,float b,int n,out float t,out float id){t=a;for(int i=0;i<n;i++){vec2 h=map(ro+rd*t);if(h.x<.0008*t*.5){id=h.y;return true;}t+=h.x*.9;if(t>b)break;}return false;}
vec3 shade(vec3 p,vec3 rd,float id){
  vec3 n=nrm(p),v=-rd;M m=mat(id,p);
  if(id>7.5&&id<9.5){vec3 q=R*p;n=normalize(n+.018*(hash(vec3(floor(length(q.xy-vec2(-.36,-.22))*170.)))-.5));}   // aço escovado
  vec3 c=lit(p,n,v,m,true),F0=mix(vec3(.04),m.al,m.me);float nv=max(dot(n,v),0.);
  vec3 rf=reflect(rd,n),e;float t,i2;
  if(march(p+n*.012,rf,.01,2.6,44,t,i2)){vec3 q=p+n*.012+rf*t;e=lit(q,nrm(q),-rf,mat(i2,q),false);}else e=env(rf,m.ro);
  float o=ao(p,n);vec3 F=fres(F0,nv,m.ro);c+=e*F*mix(.45,1.,o);
  if(m.cc>0.){float f=.04+.96*pow(1.-nv,5.);c+=env(rf,.03)*f*m.cc*.55*mix(.4,1.,o);}         // verniz
  return c;}
void main(){
  vec2 uv=(gl_FragCoord.xy/res*2.-1.)*vec2(1,-1);uv.y=-uv.y;
  vec3 ro=vec3(0,0,6),rd=normalize(vec3(uv*view,-6.));float t,id;vec3 col=vec3(0);float a=0.;
  bool hit=march(ro,rd,3.9,8.2,130,t,id);if(hit){col=shade(ro+rd*t,rd,id);a=1.;}
  if(scene==7){                                             // vidro: reflexo + leve absorção sobre o interior
    float g=3.9;bool ok=false;float lim=hit?t:8.2;for(int i=0;i<110;i++){float h=glass(ro+rd*g);if(h<.0012){ok=true;break;}g+=h*.9;if(g>lim)break;}
    if(ok&&g<lim){vec3 p=ro+rd*g,n=nrmG(p),rf=reflect(rd,n);float nv=max(dot(n,-rd),0.),f=.05+.95*pow(1.-nv,3.5);
      vec3 s=env(rf,.02)*f*1.15+min(ggx(n,-rd,L1,.10),14.)*.06*vec3(1.);vec3 tint=vec3(.86,.95,1.);
      float ga=clamp(.10+f*.75,0.,1.);col=col*tint*(1.-f*.7)+s+vec3(.05,.065,.08)*(1.-a);a=max(a,max(ga,clamp(max(s.r,max(s.g,s.b)),0.,1.)));}
  }
  col*=.92;col=(col*(2.51*col+.03))/(col*(2.43*col+.59)+.14);col=pow(clamp(col,0.,1.),vec3(1./2.2));
  frag=vec4(min(col,vec3(a)),a);}
"""


def lousa(fonte, texto="VÍDEO"):
    """textura da claquete: título e campos"""
    im = Image.new("L", (1200, 680), 0); d = ImageDraw.Draw(im); f = lambda z: ImageFont.truetype(fonte, z); z = 170
    while f(z).getlength(texto) > 1080 and z > 40: z -= 6
    d.text((60, 28 + (170 - z) * .7), texto, font=f(z), fill=255)
    for y in (275, 470): d.rectangle((50, y, 1150, y + 7), fill=230)
    for x in (410, 780): d.rectangle((x, 275, x + 7, 640), fill=230)
    for x, a, b, c in ((70, "CENA", "01", "ROTEIRO"), (440, "TAKE", "01", "LUZ"), (810, "FPS", "30", "AÇÃO")):
        d.text((x, 296), a, font=f(56), fill=170); d.text((x + 150, 288), b, font=f(130), fill=255); d.text((x, 510), c, font=f(86), fill=255)
    return im


def rot(ax, ay, az):
    c, s = math.cos, math.sin
    X = np.array([[1, 0, 0], [0, c(ax), -s(ax)], [0, s(ax), c(ax)]]); Y = np.array([[c(ay), 0, s(ay)], [0, 1, 0], [-s(ay), 0, c(ay)]])
    Z = np.array([[c(az), -s(az), 0], [s(az), c(az), 0], [0, 0, 1]]); return Z @ X @ Y


def pose(k, t, dur, bate):
    """orientação do objeto: gira ao entrar, balança enquanto fica e vira ao sair"""
    e = (1 - min(1, t / .45)) ** 3; q = max(0, (t - dur + .2) / .2); w = math.sin
    if k == 1: m = rot(.10 + .05 * w(t * 4), -.42 + 1.6 * e + .16 * w(t * 3), .06 * w(t * 5))
    elif k == 2: m = rot(.16 - .10 * math.exp(-max(0, t - bate) * 9) * (t > bate), -.46 + 1.3 * e + .22 * min(t, 2), .07)
    elif k == 3: m = rot(.08, -.55 + 2.6 * e + .35 * w(t * 2.2), -.10)
    elif k == 4: m = rot(-.22, -.50 + 1.2 * e + .25 * w(t * 1.4), 0)
    elif k == 5: m = rot(.12 + .04 * w(t * 4), -.48 + 1.8 * e + .30 * w(t * 1.3), .03)
    elif k == 6: m = rot(.10, -.6 + 3.0 * e + 2.2 * t, .12)
    else: m = rot(.20, .3 + .7 * t, .12 + math.pi * e + .05 * w(t * 3))
    return m @ rot(0, .8 * q, 0)


class Render:
    def __init__(s, fonte):
        try: import moderngl
        except ImportError: raise SystemExit("o estilo air-back precisa de: pip install moderngl")
        s.gl = moderngl; s.fonte = fonte; s.texto = None
        try: s.c = moderngl.create_standalone_context(require=330)
        except Exception as e: raise SystemExit(f"o estilo air-back precisa de vídeo com OpenGL 3.3: {e}")
        n = SIZE * SS; s.p = s.c.program(vertex_shader="#version 330\nin vec2 v;void main(){gl_Position=vec4(v,0,1);}", fragment_shader=FRAG)
        s.v = s.c.vertex_array(s.p, [(s.c.buffer(np.array([-1, -1, 1, -1, -1, 1, 1, 1], "f4").tobytes()), "2f", "v")]); s.f = s.c.simple_framebuffer((n, n), 4)

    def __call__(s, nome, t, dur, bate=BATE, texto="VÍDEO"):
        """quadro RGBA pré-multiplicado (SIZE x SIZE) do objeto no instante t"""
        if texto != s.texto:
            q = lousa(s.fonte, texto); s.t = s.c.texture(q.size, 1, q.tobytes(), alignment=1); s.t.build_mipmaps(); s.t.use(0); s.texto = texto
        n = SIZE * SS; k = CENA[nome]; P = s.p; T = max(0., t - bate + BATE) if k == 2 else t
        for a, b in (("scene", k), ("T", T), ("view", VISTA[k]), ("res", (n, n))): P[a].value = b
        P["R"].write(pose(k, t, dur, bate).astype("f4").tobytes())       # linha lida como coluna = transposta = inversa
        s.f.use(); s.f.clear(); B = 4                                     # em blocos: um desenho longo pode travar a GPU
        for i in range(B):
            for j in range(B): s.f.scissor = (i * n // B, j * n // B, n // B, n // B); s.v.render(s.gl.TRIANGLE_STRIP); s.c.finish()
        s.f.scissor = None; a = np.frombuffer(s.f.read(components=4, alignment=1), np.uint8).reshape(n, n, 4)[::-1]
        return cv2.resize(a, (SIZE, SIZE), interpolation=cv2.INTER_AREA)


if __name__ == "__main__":
    r = Render(sys.argv[1]); L = []
    for nome in CENA:
        q = [r(nome, u, 1.4).astype(np.float32) for u in (.18, .6, 1.1)]
        L.append(np.hstack([x[..., :3] + (1 - x[..., 3:] / 255) * np.array([118, 122, 126]) for x in q]))
    Image.fromarray(np.vstack(L).astype(np.uint8)).resize((SIZE * 3 // 2, SIZE * len(L) // 2), Image.LANCZOS).save(sys.argv[2], quality=90)
