"""Explosão volumétrica 3D (fluido com vorticidade e luz por transmitância).

  python explosao.py saida.npy [semente] [mini|grande|poeira] [quadros]

Precisa de numba e scipy. Uma explosão "mini" de 60 quadros leva poucos minutos.
Compor com o efeito "explosao" do efeitos.py.
"""
import sys,os,time,numpy as np,cv2
from numba import njit,prange,set_num_threads
from scipy.fft import rfftn,irfftn
if len(sys.argv)<2:sys.exit(__doc__)
SAIDA=sys.argv[1];sem=int(sys.argv[2]) if len(sys.argv)>2 else 1;tipo=sys.argv[3] if len(sys.argv)>3 else "mini";NQ=int(sys.argv[4]) if len(sys.argv)>4 else 60
TH=min(4,max(1,(os.cpu_count() or 4)//2));set_num_threads(TH)
D,HH,WW=(96,144,128) if tipo!="grande" else (96,160,176)      # z (fundo), y (altura, 0 = topo), x
rng=np.random.default_rng(sem);f4=np.float32
@njit(parallel=True,fastmath=True)
def adv(f,u,v,w,dt,o):
  D,H,W=f.shape
  for k in prange(D):
    for j in range(H):
      for i in range(W):
        x=i-u[k,j,i]*dt;y=j-v[k,j,i]*dt;z=k-w[k,j,i]*dt
        x=min(max(x,0.),W-1.001);y=min(max(y,0.),H-1.001);z=min(max(z,0.),D-1.001);a=int(x);b=int(y);c=int(z);p=x-a;q=y-b;r=z-c
        o[k,j,i]=((f[c,b,a]*(1-p)+f[c,b,a+1]*p)*(1-q)+(f[c,b+1,a]*(1-p)+f[c,b+1,a+1]*p)*q)*(1-r)+((f[c+1,b,a]*(1-p)+f[c+1,b,a+1]*p)*(1-q)+(f[c+1,b+1,a]*(1-p)+f[c+1,b+1,a+1]*p)*q)*r
  return o
@njit(parallel=True,fastmath=True)
def forcas(u,v,w,t,s,nx,ny,nz,dt,bu,vo,tu):
  D,H,W=u.shape;cx=np.zeros((D,H,W),np.float32);cy=np.zeros((D,H,W),np.float32);cz=np.zeros((D,H,W),np.float32);m=np.zeros((D,H,W),np.float32)
  for k in prange(1,D-1):
    for j in range(1,H-1):
      for i in range(1,W-1):
        a=(w[k,j+1,i]-w[k,j-1,i]-v[k+1,j,i]+v[k-1,j,i])*.5;b=(u[k+1,j,i]-u[k-1,j,i]-w[k,j,i+1]+w[k,j,i-1])*.5;c=(v[k,j,i+1]-v[k,j,i-1]-u[k,j+1,i]+u[k,j-1,i])*.5
        cx[k,j,i]=a;cy[k,j,i]=b;cz[k,j,i]=c;m[k,j,i]=np.sqrt(a*a+b*b+c*c)
  for k in prange(1,D-1):
    for j in range(1,H-1):
      for i in range(1,W-1):
        gx=m[k,j,i+1]-m[k,j,i-1];gy=m[k,j+1,i]-m[k,j-1,i];gz=m[k+1,j,i]-m[k-1,j,i];g=1./(np.sqrt(gx*gx+gy*gy+gz*gz)+1e-5);gx*=g;gy*=g;gz*=g
        q=min(1.,t[k,j,i]+.6*s[k,j,i]);u[k,j,i]+=dt*(vo*(gy*cz[k,j,i]-gz*cy[k,j,i])+tu*q*nx[k,j,i]);v[k,j,i]+=dt*(vo*(gz*cx[k,j,i]-gx*cz[k,j,i])+tu*q*ny[k,j,i]-bu*t[k,j,i]+.05*s[k,j,i]);w[k,j,i]+=dt*(vo*(gx*cy[k,j,i]-gy*cx[k,j,i])+tu*q*nz[k,j,i])
@njit(parallel=True,fastmath=True)
def diverg(u,v,w,d):
  D,H,W=u.shape
  for k in prange(1,D-1):
    for j in range(1,H-1):
      for i in range(1,W-1):d[k,j,i]=(u[k,j,i+1]-u[k,j,i-1]+v[k,j+1,i]-v[k,j-1,i]+w[k+1,j,i]-w[k-1,j,i])*.5
@njit(parallel=True,fastmath=True)
def subgrad(u,v,w,p):
  D,H,W=u.shape
  for k in prange(1,D-1):
    for j in range(1,H-1):
      for i in range(1,W-1):u[k,j,i]-=(p[k,j,i+1]-p[k,j,i-1])*.5;v[k,j,i]-=(p[k,j+1,i]-p[k,j-1,i])*.5;w[k,j,i]-=(p[k+1,j,i]-p[k-1,j,i])*.5
@njit(parallel=True,fastmath=True)
def luz(s,t,sx,sz,ab):
  """transmitância até o sol: varre de cima para baixo com deslocamento lateral (sol atrás à direita)"""
  D,H,W=s.shape;L=np.ones((D,H,W),np.float32)
  for k in prange(D):
    for j in range(1,H):
      for i in range(W):
        x=i+sx;z=k+sz;a=int(np.floor(x));p=x-a;c=int(np.floor(z));r=z-c;v=0.;pe=0.
        for dc,wz in((0,1-r),(1,r)):
          for da,wx in((0,1-p),(1,p)):
            aa=a+da;cc=c+dc;q=wx*wz;pe+=q
            v+=q*(L[cc,j-1,aa]*np.exp(-ab*s[cc,j-1,aa]) if 0<=aa<W and 0<=cc<D else 1.)
        L[k,j,i]=v/pe
  return L
@njit(parallel=True,fastmath=True)
def marcha(s,t,L,ab,E):
  """acumula da frente (z=0) para o fundo: opacidade, luz do sol espalhada e emissão"""
  D,H,W=s.shape;A=np.zeros((H,W,4),np.float32)
  for j in prange(H):
    for i in range(W):
      T=1.;sc=0.;e0=0.;e1=0.
      for k in range(D):
        o=1-np.exp(-ab*s[k,j,i]);q=t[k,j,i]
        if q>.02:
          h=min(q,1.5);e0+=T*h*h*.11*E;e1+=T*h*h*h*.10*E
        sc+=T*o*L[k,j,i];T*=1-o
        if T<.01:break
      A[j,i,0]=1-T;A[j,i,1]=sc;A[j,i,2]=e0;A[j,i,3]=e1
  return A
kz=np.fft.fftfreq(D)*2*np.pi;ky=np.fft.fftfreq(HH*2)*2*np.pi;kx=np.fft.rfftfreq(WW)*2*np.pi
K=(2*np.cos(kz)-2)[:,None,None]+(2*np.cos(ky)-2)[None,:,None]+(2*np.cos(kx)-2)[None,None];K[0,0,0]=1;K=K.astype(f4)
def pressao(d):  # espelha em y: chão sólido embaixo
  e=np.concatenate([d,d[:,::-1]],1);q=rfftn(e,workers=TH);q/=K;q[0,0,0]=0;return irfftn(q,s=e.shape,workers=TH)[:,:HH].astype(f4)
def ruido(es,amp):
  o=np.zeros((D,HH,WW),f4)
  for e,a in zip(es,amp):
    g=rng.standard_normal((D//e+3,HH//e+3,WW//e+3)).astype(f4);b=np.stack([cv2.resize(x,(WW,HH),interpolation=cv2.INTER_CUBIC) for x in g]);b=cv2.resize(b.reshape(b.shape[0],-1),(HH*WW,D),interpolation=cv2.INTER_LINEAR) if HH*WW<32000 else np.stack([b[int(z)]*(1-(z-int(z)))+b[int(z)+1]*(z-int(z)) for z in np.linspace(0,b.shape[0]-1.01,D)]);o+=a*b.reshape(D,HH,WW)
  return o
z_,y_,x_=np.mgrid[0:D,0:HH,0:WW].astype(f4)
u,v,w,t,s=[np.zeros((D,HH,WW),f4) for _ in range(5)];o=[np.zeros((D,HH,WW),f4) for _ in range(5)]
R={"mini":15,"grande":31,"poeira":17}[tipo];RESF=.42 if tipo=="grande" else 1.;cy=HH-R*.55;n0=ruido((14,7),(1.,.6));P=[]
for _ in range(9):q=rng.uniform(0,6.283);e=rng.uniform(.2,.9)*R*(1.2 if tipo!="grande" else 1.6);P.append((WW/2+e*np.cos(q)*(1.3 if tipo=="grande" else 1),cy-rng.uniform(0,.7)*R,D/2+e*np.sin(q)*.7,R*rng.uniform(.45,.8)))
N1=[ruido((18,9,5),(1,.8,.5)) for _ in range(3)];T0=time.time();OUT=[]
for i in range(NQ):
  for sub in range(2):
    dt=.5
    if i<(3 if tipo!="grande" else 5):
      for a,b,c,r in P:
        d=np.sqrt((x_-a)**2+(y_-b)**2+(z_-c)**2)/r;g=np.exp(-d**2*1.6)*np.clip(1+.55*n0,.1,2);q=1.45 if tipo!="poeira" else .5
        np.maximum(t,g*q*(1-.10*i),out=t);s=np.minimum(1.4,s+g*(.10 if tipo!="poeira" else .34));f=g*(3.3 if tipo!="poeira" else 2.2)*(1 if i<2 else .4)
        ex=(x_-WW/2)/(R+4);ey=(y_-(HH-2))/(R+4);ez=(z_-D/2)/(R+4);l=np.sqrt(ex*ex+ey*ey+ez*ez)+.25;u+=f*ex/l*1.15;v+=f*ey/l*(1.35 if tipo!="poeira" else .55);w+=f*ez/l
    if i%4==0 and sub==0:N1=[N1[1],N1[2],ruido((16,8,4),(1,.8,.55))]
    e=np.exp(-i/12);forcas(u,v,w,t,s,N1[0],N1[1],N1[2],dt,.62 if tipo!="poeira" else .16,.42+.35*e,.34+.75*e)
    d=np.zeros_like(u);diverg(u,v,w,d);d-=np.clip(t-.35,0,1)*(.05+.55*np.exp(-i/3.5));p=pressao(d);subgrad(u,v,w,p);v[:,-1]=np.minimum(v[:,-1],0);v[:,-2:]*=.3
    for f in(u,v,w):f*=.985 if i<8 else .97;np.clip(f,-14,14,out=f)
    a=[adv(q,u,v,w,dt,oo) for q,oo in zip((u,v,w,t,s),o)];o=[u,v,w,t,s];u,v,w,t,s=a
    dc=RESF*dt*(.050+.045*min(1,i/10))*(1+.9*np.clip(1-t,0,1));s+=np.minimum(t,dc)*(1.7 if RESF==1 else 2.6)*np.exp(-((t-.42)/.33)**2);t=np.clip(t-dc,0,None);s=np.clip(s*(.988 if i<NQ*.5 else .955),0,1.6)
  L=luz(s,t,.55,.35,.30);A=marcha(s,t,L,.34,1.);OUT.append(A.astype(np.float16))
  if i==0:print("1º quadro",round(time.time()-T0,1),"s",flush=True)
OUT=np.array(OUT);np.save(SAIDA,OUT);print(SAIDA,OUT.shape,round(time.time()-T0),"s")
