"""Quatro estilos de edição prontos: vitrine, dossie, painel, soft.
python estilos.py still  pasta estilo roteiro.json saida.jpg [t1,t2,...]   (segundos de saída; sem lista = meio e fim de cada cena)
python estilos.py render pasta estilo roteiro.json saida.mp4 [processos]
Lê cfr.mp4, words.json, audio.wav (ou a16.wav) e, se houver, track.json. Formato do roteiro: referencias/estilos.md"""
import sys,json,os,re,math,subprocess as sp,wave,unicodedata,random
from functools import lru_cache
import numpy as np,cv2
from PIL import Image,ImageDraw,ImageFont
W,H,FPS=1080,1920,30
AQUI=os.path.dirname(os.path.abspath(__file__))
TEMA=dict(
 vitrine=dict(bg="#F4F4F6",tx="#17181A",fraco="#A9ABB0",ac="#1673C7",ok="#1E9E5A",card="#FFFFFF",escuro="#000000"),
 dossie =dict(bg="#05080B",tx="#DAD8C8",fraco="#6C716F",ac="#DE1F2B",ok="#DAD8C8",card="#1A2024",escuro="#A50B13"),
 soft   =dict(bg="#F4F3F1",tx="#141414",fraco="#A5A29D",ac="#F0551F",ok="#F0551F",card="#FFFFFF",escuro="#111111"),
 painel =dict(bg="#E7EEF0",tx="#0B1013",fraco="#7D8589",ac="#D9714F",ok="#D9714F",card="#0B1013",escuro="#0B1013"))
# ---------- base ----------
cl=lambda x,a=0.,b=1.:a if x<a else b if x>b else x
def P(t,a,d):return cl((t-a)/d) if d else float(t>=a)
sai=lambda p:1-(1-p)**3
def mola(p):return 1+2.2*(p-1)**3+1.2*(p-1)**2 if p<1 else 1.
def io(p):return p*p*(3-2*p)
def hexa(c):c=c.lstrip("#");return tuple(int(c[i:i+2],16) for i in (0,2,4))
norm=lambda s:re.sub(r"[^a-z0-9$%]","",unicodedata.normalize("NFD",s.lower()).encode("ascii","ignore").decode())
def rr(w,h,r):
  """máscara de retângulo arredondado (0..1)"""
  r=min(r,w/2,h/2);x=np.abs(np.arange(w)+.5-w/2)-w/2+r;y=np.abs(np.arange(h)+.5-h/2)-h/2+r
  d=np.hypot(np.maximum(x,0)[None],np.maximum(y,0)[:,None])+np.minimum(np.maximum(x[None],y[:,None]),0)-r
  return np.clip(.5-d,0,1).astype(np.float32)
def rgba(cor,m):
  o=np.zeros((*m.shape,4),np.uint8);o[...,:3]=np.array(hexa(cor))*m[...,None];o[...,3]=m*255;return o
@lru_cache(300)
def caixa(w,h,r,cor,sombra=0,borda=None,bw=0):
  p=int(sombra*2.2)+2;m=np.zeros((h+2*p,w+2*p),np.float32);m[p:p+h,p:p+w]=rr(w,h,r);o=np.zeros((*m.shape,4),np.float32)
  if sombra:
    s=cv2.GaussianBlur(np.roll(m,int(sombra*.45),0),(0,0),sombra*.7)*.2;o[...,3]=s*255
  if borda:
    o=o*(1-m[...,None])+np.dstack([np.full_like(m,c) for c in (*hexa(borda),255)])*m[...,None];i=np.zeros_like(m);i[p+bw:p+h-bw,p+bw:p+w-bw]=rr(w-2*bw,h-2*bw,max(1,r-bw));m=i
  o=o*(1-m[...,None])+np.dstack([np.full_like(m,c) for c in (*hexa(cor),255)])*m[...,None];return o.astype(np.uint8)
def por(cv,im,cx,cy,s=1.,a=1.,rot=0.,sx=1.,bx=0.,by=0.):
  """cola RGBA pré-multiplicado com centro em cx,cy; bx/by = desfoque de movimento"""
  if a<=.004 or s<=.01 or abs(sx)<.01:return
  if bx>.4 or by>.4:
    q=int(3*max(bx,by))+2;im=cv2.copyMakeBorder(im,q if by>.4 else 1,q if by>.4 else 1,q if bx>.4 else 1,q if bx>.4 else 1,cv2.BORDER_CONSTANT);im=cv2.GaussianBlur(im,(0,0),sigmaX=max(bx,.01),sigmaY=max(by,.01))
  if s<.55:im=cv2.resize(im,None,fx=s,fy=s,interpolation=cv2.INTER_AREA);s=1.
  h,w=im.shape[:2];c,n=math.cos(rot)*s,math.sin(rot)*s;M=np.array([[c*sx,-n,0],[n*sx,c,0]],np.float32)
  q=np.array([[0,0],[w,0],[0,h],[w,h]],np.float32)-[w/2,h/2];q=q@M[:,:2].T+[cx,cy];x0,y0=np.floor(q.min(0)).astype(int)-1;x1,y1=np.ceil(q.max(0)).astype(int)+1
  x0,y0,x1,y1=max(x0,0),max(y0,0),min(x1,cv.shape[1]),min(y1,cv.shape[0])
  if x1<=x0 or y1<=y0:return
  M[:,2]=np.array([cx-x0,cy-y0])-M[:,:2]@np.array([w/2,h/2]);k=cv2.warpAffine(im,M,(int(x1-x0),int(y1-y0)),flags=cv2.INTER_LINEAR).astype(np.float32)
  z=cv[y0:y1,x0:x1];z[:]=np.clip(z*(1-k[...,3:]*(a/255))+k[...,:3]*a,0,255)
FONTES=None
@lru_cache(200)
def fonte(nome,tam,peso):
  f=ImageFont.truetype(f"{FONTES}/{dict(sans='InterTight',ital='InterTight-Italic',serif='InstrumentSerif-Italic',mono='JetBrainsMono',pixel='Silkscreen')[nome]}.ttf",tam)
  if nome in("sans","ital","mono"):f.set_variation_by_axes([peso])
  return f
@lru_cache(1200)
def tx(s,tam,peso=700,cor="#000000",f="sans",tr=-.02):
  """texto RGBA; devolve (imagem, largura, y da linha de base)"""
  F=fonte(f,tam,peso);X=[];x=0
  for i,c in enumerate(s):X.append(x);x+=(F.getlength(s[i:i+2])-F.getlength(s[i+1]) if i+1<len(s) else F.getlength(c))+tr*tam
  p=int(tam*.3)+2;L=max(1,math.ceil(x));m=Image.new("L",(L+2*p,int(tam*1.5)+2*p));d=ImageDraw.Draw(m);b=p+int(tam*1.05)
  for c,q in zip(s,X):
    k=Image.new("L",m.size) if f in("serif","ital") else None
    if k:ImageDraw.Draw(k).text((p+q,b),c,255,F,anchor="ls");m=Image.fromarray(np.maximum(np.asarray(m),np.asarray(k)))
    else:d.text((p+q,b),c,255,F,anchor="ls")
  return rgba(cor,np.asarray(m,np.float32)/255),L,b
larg=lambda s,tam,peso=700,f="sans",tr=-.02:tx(s,tam,peso,"#000000",f,tr)[1]
def esc(cv,s,x,y,tam,peso=700,cor="#000000",f="sans",al="l",tr=-.02,a=1.,z=1.,rot=0.,bx=0.,by=0.):
  """escreve com linha de base em y"""
  if not s or a<=.004:return 0
  im,L,b=tx(s,int(tam),peso,cor,f,tr);cx=x+(L/2 if al=="l" else -L/2 if al=="r" else 0);por(cv,im,cx,y+(im.shape[0]/2-b)*z,z,a,rot,1,bx,by);return L
def cabe(s,tam,maxw,peso=700,f="sans",tr=-.02):
  L=larg(s,tam,peso,f,tr);return tam if L<=maxw else int(tam*maxw/L)
def ret(cv,x0,y0,x1,y1,cor,a=1.):
  x0,y0,x1,y1=[int(round(v)) for v in (x0,y0,x1,y1)];z=cv[max(y0,0):max(y1,0),max(x0,0):max(x1,0)];z[:]=z*(1-a)+np.array(hexa(cor))*a
def arte(e,w,h,t=0.):
  """imagem, vídeo ('arq.mp4@12.5') ou textura procedural ('#cor1,#cor2') preenchendo w x h (RGB)"""
  if e and not e.startswith("#"):
    p,_,o=e.partition("@");p=p if os.path.isabs(p) else os.path.join(RAIZ,p)
    if not os.path.exists(p):raise SystemExit("mídia não encontrada: "+p)
    if p.lower().endswith((".mp4",".mov",".mkv",".webm")):return cobre(quadro(p,float(o or 0)+t),w,h)
    return cobre(imagem(p),w,h)
  return textura(e or "#0E4E7A,#4FA3D1",w,h)
@lru_cache(40)
def imagem(p):
  i=Image.open(p).convert("RGBA");f=Image.new("RGBA",i.size,"white");f.alpha_composite(i);return np.asarray(f.convert("RGB"))
@lru_cache(40)
def textura(e,w,h):
  a,b=[np.array(hexa(c),np.float32) for c in (e.split(",")*2)[:2]];r=np.random.default_rng(7);n=np.zeros((h,w),np.float32)
  for k,g in ((3,.5),(7,.3),(17,.2)):n+=cv2.resize(r.random((k,k)).astype(np.float32),(w,h),interpolation=cv2.INTER_CUBIC)*g
  v=np.clip(1-np.abs(np.sin(n*16))*7,0,1)**2*.4;m=np.clip((n-.25)*1.1,0,1)[...,None];return np.clip(a*(1-m*.7)+b*m*.7+v[...,None]*(b*.6+70),0,255).astype(np.uint8)
def cobre(im,w,h,cx=.5,cy=.5,z=1.):
  a,b=im.shape[:2];e=max(w/b,h/a)*z;cw,ch=w/e,h/e;x=cl(cx*b-cw/2,0,b-cw);y=cl(cy*a-ch/2,0,a-ch)
  return cv2.warpAffine(im,np.array([[e,0,-x*e],[0,e,-y*e]],np.float32),(w,h),flags=cv2.INTER_AREA if e<.6 else cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
CAP={}
def quadro(p,t):
  c=CAP.get(p)
  if c is None:v=cv2.VideoCapture(p);c=CAP[p]=dict(v=v,f=v.get(5) or 30,n=max(1,int(v.get(7))),i=-1,q=None)
  k=min(int(max(t,0)*c["f"]+1e-3),c["n"]-1)
  if k!=c["i"]:
    if not c["i"]<k<c["i"]+25:c["v"].set(1,k);c["i"]=k-1
    while c["i"]<k:
      ok,q=c["v"].read();c["i"]+=1
      if not ok:break
      c["q"]=q
    c["q"]=c["q"].copy();c["i"]=k
  return cv2.cvtColor(c["q"],cv2.COLOR_BGR2RGB)
def cola(cv,im,x,y,r=0,a=1.):
  """cola RGB com cantos arredondados, canto superior esquerdo em x,y"""
  h,w=im.shape[:2];x,y=int(round(x)),int(round(y));x0,y0,x1,y1=max(x,0),max(y,0),min(x+w,W),min(y+h,cv.shape[0])
  if x1<=x0 or y1<=y0:return
  k=im[y0-y:y1-y,x0-x:x1-x];z=cv[y0:y1,x0:x1]
  if r or a<1:m=(masc(w,h,r) if r else np.ones((h,w),np.float32))[y0-y:y1-y,x0-x:x1-x,None]*a;z[:]=z*(1-m)+k*m
  else:z[:]=k
masc=lru_cache(60)(rr)
def linha(cv,pts,cor,esp,a=1.):
  q=np.round(np.array(pts,np.float32)*16).astype(np.int32)
  if a>=1:cv2.polylines(cv,[q],False,hexa(cor),int(esp),cv2.LINE_AA,4)
  elif a>0:k=cv.copy();cv2.polylines(k,[q],False,hexa(cor),int(esp),cv2.LINE_AA,4);cv2.addWeighted(k,a,cv,1-a,0,cv)
def disco(cv,x,y,r,cor,brilho=0.):
  if r<1:return
  if brilho:
    q=int(r*1.5);por(cv,halo(q,cor),x,y,1,brilho)
  cv2.circle(cv,(int(x*16),int(y*16)),int(r*16),hexa(cor),-1,cv2.LINE_AA,4)
@lru_cache(60)
def halo(q,cor):
  y,x=np.mgrid[-q:q,-q:q]/q;return rgba(cor,(np.clip(1-np.hypot(x,y),0,1)**1.6).astype(np.float32))
def num(v,d=0,pre="",suf=""):
  s=f"{v:,.{d}f}".replace(",","_").replace(".",",").replace("_",".");return pre+s+suf
# ---------- roteiro e tempo ----------
SONS=[]
class Cena:
  def __init__(s,d,n):
    s.d=d;s.n=n;s.a0=d["ini"];s.ini=saida_t(d["ini"]);s.fim=saida_t(d["fim"]);s.dur=s.fim-s.ini;s.lay=d.get("layout","arte");s.alt=H if s.lay!="dividido" else {"vitrine":790}.get(EST,960)
  def __getitem__(s,k):return s.d.get(k)
  def em(s,v,pad=0.):
    """âncora: segundo do vídeo original, palavra falada na cena, ou None"""
    if v is None:return pad
    if isinstance(v,(int,float)):return saida_t(v)-s.ini
    alvo=[norm(x) for x in v.split()]
    for i,(p,a,b) in enumerate(PAL):
      if a>=s.a0-.15 and a<s.d["fim"] and [norm(q[0]) for q in PAL[i:i+len(alvo)]]==alvo:return max(0,saida_t(a)-s.ini)
    raise SystemExit(f"cena {s.n+1}: '{v}' não foi falado entre {s.a0} e {s.d['fim']} s; use o segundo em número")
  def pals(s,texto,t0=.05,passo=.14):
    """palavras do texto com o instante em que são faladas; as não faladas seguem a anterior"""
    o=[];i0=0;L=[(norm(w),a) for w,a,b in PAL if s.a0-.15<=a<s.d["fim"]]
    for w in (texto or "").split():
      k=next((i for i in range(i0,len(L)) if L[i][0]==norm(w)),None)
      if k is not None:t0=max(0,saida_t(L[k][1])-s.ini);i0=k+1
      o.append((w,t0));t0+=passo
    return o
  def som(s,t,k):
    if (s.ini+t,k) not in SONS:SONS.append((s.ini+t,k))
def saida_t(t):
  o=0.
  for a,b in SEG:
    if t<a:return o
    if t<=b:return o+t-a
    o+=b-a
  return o
def origem_t(t):
  for i,(a,b) in enumerate(SEG):
    if t<b-a or i==len(SEG)-1:return min(a+t,b),i
    t-=b-a
LIG=set("a o e é um uma de da do que com por pra para no na em eu ele me esse esta os as".split())
def grupos(mx):
  G=[];g=[]
  def q(fr):
    m=[(0,[])]+[None]*len(fr)
    for b in range(1,len(fr)+1):
      for a in range(max(0,b-6),b):
        c=len(" ".join(x[0] for x in fr[a:b]));v=m[a][0]+1+max(0,c-mx)**2*.6+(4 if b-a==1 and c<8 else 0)+(3 if b<len(fr) and norm(fr[b-1][0]) in LIG else 0)
        if m[b] is None or v<m[b][0]:m[b]=(v,m[a][1]+[fr[a:b]])
    return m[-1][1]
  for i,x in enumerate(PALO):
    g.append(x);n=PALO[i+1] if i+1<len(PALO) else None
    if not n or n[1]-x[2]>.4 or re.search(r"[.!?]$",x[0]):G+=q(g);g=[]
  return G
def rosto(t,w,h,alvo=.4,z=1.):
  s,i=origem_t(t);f=quadro(f"{DIR}/cfr.mp4",s);k=min(int(s*FPS),len(FX)-1) if FX is not None else 0
  a,b=f.shape[:2];z=z*(1+.05*(i%2));cx,cy=(FX[k]/[b,a]) if FX is not None else (.5,.42);e=max(w/b,h/a)*z;return cobre(f,w,h,cx,cy+(.5-alvo)*h/e/a,z)
# ---------- componentes: vitrine ----------
def titulo(cv,c,t,y=300,cor=None,al="l"):
  E=TEMA[EST];x=70 if al=="l" else W/2
  if c["titulo"]:
    p=sai(P(t,.05,.35));esc(cv,c["titulo"],x,y,cabe(c["titulo"],84,W-140,750,tr=-.035),750,cor or E["tx"],al=al,tr=-.035,a=p,by=(1-p)*16)
    p=sai(P(t,.2,.35));esc(cv,c["sub"] or "",x,y+58,34,450,E["fraco"] if cor else "#6E7075",al=al,a=p,by=(1-p)*8)
def rodape(cv,c,t,y=1392):
  if c["fonte"]:esc(cv,"Fonte: "+c["fonte"],W/2,y,25,450,"#85888E",al="m",a=P(t,.5,.3))
def selo(cv,e,cx,cy,tam,s=1.,a=1.,rot=0.,sombra=18):
  """ícone quadrado: imagem, textura ou {'texto','cor','tinta'}"""
  e=e if isinstance(e,dict) else dict(img=e);r=int(tam*.23)
  im=caixa(tam,tam,r,e.get("cor","#FFFFFF"),sombra).copy();p=(im.shape[0]-tam)//2
  if e.get("img"):
    k=arte(e["img"],tam,tam);m=masc(tam,tam,r)[...,None];z=im[p:p+tam,p:p+tam].astype(np.float32);z[...,:3]=z[...,:3]*(1-m)+k*m;im[p:p+tam,p:p+tam]=z
  por(cv,im,cx,cy,s,a,rot)
  if e.get("texto"):
    f=cabe(e["texto"],int(tam*.5),tam*.8);q,L,b=tx(e["texto"],f,800,e.get("tinta","#17181A"));por(cv,q,cx,cy+(q.shape[0]/2-b+f*.36)*s,s,a,rot)
def v_marcas(cv,c,t):
  y=c.alt*.40 if c.lay=="dividido" else 760;tb=c.em(c["bate"],.35);tj=c.em(c["junta"],1e9);c.som(tb,"grave")
  if tj<1e8:c.som(tj,"pop")
  g=mola(P(t,tj,.45)) if t>tj else 0;ida=sai(P(t,tb-.16,.16));vol=mola(P(t,tb,.5));d=(270-(270-118)*ida*(1-vol))*(1-g)+100*g;tam=230
  if g>0:por(cv,caixa(430,240,64,"#FFFFFF",26),W/2,y,1,g)
  q=P(t,tb,.55)
  if 0<q<1:
    cv2.circle(cv,(W//2,int(y)),int(30+300*sai(q)),tuple(int(200+44*q) for _ in range(3)),3,cv2.LINE_AA);r=random.Random(3)
    for _ in range(26):
      an,v=r.uniform(0,6.28),r.uniform(90,330)*sai(q);cv2.circle(cv,(int(W/2+math.cos(an)*v),int(y+math.sin(an)*v*.8)),max(1,int(r.uniform(3,8)*(1-q))),(60,60,64),-1,cv2.LINE_AA)
  for k,(e,l) in enumerate(((c["a"],-1),(c["b"],1))):
    en=mola(P(t,0,.35));sl=1-.35*g;fl=math.sin(t*2+k)*5*(1-g);selo(cv,e.get("icone",e),W/2+l*d,y+fl,tam,en*sl,1,l*(.09*(1-g)*(1-ida*(1-vol))-.12*ida*(1-vol)))
    tn=c.em(e.get("em"),tb+.3+.2*k);p=sai(P(t,tn,.25))*(1-g);esc(cv,e.get("nome"),W/2+l*d,y+190,42,700,TEMA[EST]["tx"],al="m",a=p,by=(1-p)*9)
def v_ranking(cv,c,t):
  titulo(cv,c,t);L=c["linhas"];hero=c["sobe"];te=c.em(c["em"],.6);dur=c["dura"] or 1.1;alvo=dict((n[0],n[1]) for n in L)[hero];de=c["de"] if c["de"] is not None else min(n[1] for n in L)-3
  f=lambda q:de+(alvo-de)*io(P(q,te,dur));v=f(t);ou=sorted([n for n in L if n[0]!=hero],key=lambda n:-n[1]);passo=min(146,900//len(L));y0=470;c.som(te,"sobe");c.som(te+dur,"clique")
  def cruza(x):
    lo,hi=te,te+dur
    for _ in range(18):m=(lo+hi)/2;lo,hi=(m,hi) if f(m)<x else (lo,m)
    return lo if x<=alvo else 1e9
  rk=len(ou)
  for i,n in enumerate(ou):
    tc=cruza(n[1]);d=io(P(t,tc-.1,.22));rk-=d;y=y0+(i+d)*passo;p=mola(P(t,.12+i*.05,.35));linha_v(cv,n,W/2+34+(1-p)*90,y,passo-20,n[1],p,False,c);c.som(tc,"tique") if tc<1e8 else 0
  for i in range(len(L)):esc(cv,str(i+1),86,y0+i*passo+14,38,650,"#9DA0A6",al="m",a=P(t,.1+i*.05,.3))
  n=[x for x in L if x[0]==hero][0];p=mola(P(t,.3,.35));linha_v(cv,n,W/2+34,y0+rk*passo,passo-20,v,p,P(t,te-.1,.2) if t<te+dur+9 else 0,c);rodape(cv,c,t)
def linha_v(cv,n,cx,y,h,v,p,at,c):
  E=TEMA[EST];w=860;s=1+.035*(at or 0)
  por(cv,caixa(w,h,30,"#FFFFFF",26 if at else 14,E["ok"] if at else None,5 if at else 0),cx,y,s,p);vivo=at is not False or len(n)>2
  selo(cv,n[2] if len(n)>2 else dict(texto=n[0][0],cor="#ECEDF0",tinta="#9A9DA3"),cx-w/2*s+75,y,int(h*.68),s,p,sombra=0)
  co=E["tx"] if vivo else "#7C7F85";esc(cv,n[0],cx-w/2*s+145,y+16,46,650,co,a=p);esc(cv,num(v,c["casas"] or 0,c["pre"] or "",c["suf"] or ""),cx+w/2*s-45,y+18,52,750,co,al="r",a=p)
def v_barras(cv,c,t):
  titulo(cv,c,t);B=c["itens"];mx=c["max"] or max(b["valor"] for b in B)*1.12;y=520;w=W-140;alt=min(210,760//len(B)-90);fx=[]
  for k in range(4):
    x=70+w*k/3.;linha(cv,[(x,y-60),(x,y+len(B)*(alt+95)-30)],"#DADCE0",2,P(t,.1,.3))
  for i,b in enumerate(B):
    a=c.em(b.get("em"),.3+i*.6);p=sai(P(t,a,.8));Y=y+i*(alt+95);c.som(a,"sobe");q=sai(P(t,a-.15,.25));esc(cv,b["nome"],72,Y-18,40,700,TEMA[EST]["tx"],a=q,by=(1-q)*8);L=max(26,int(w*b["valor"]/mx*p));fx.append(L)
    if p>0:
      z=int(alt);por(cv,caixa(L,z,28,"#FFFFFF",20),70+L/2,Y+z/2);cola(cv,arte(b.get("arte"),w,z)[:,:L],70,Y,26)
      s=num(b["valor"]*p,c["casas"] or 0,c["pre"] or "",c["suf"] or "");f=int(alt*.58);D=larg(s,f,800)
      dentro=L>D+70;esc(cv,s,100 if dentro else 70+L+26,Y+z/2+f*.36,f,800,"#FFFFFF" if dentro else TEMA[EST]["tx"],a=P(t,a,.15))
  if c["dif"]:
    a=c.em(c["dif"].get("em"),c.dur*.6);p=mola(P(t,a,.35));c.som(a,"pop");im,L,b=tx(c["dif"]["texto"],64,800,"#FFFFFF");por(cv,caixa(L+90,130,40,TEMA[EST]["ac"],24),W-90-(L+90)/2,y+len(B)*(alt+95)+30,p,p,-.05);por(cv,im,W-90-(L+90)/2,y+len(B)*(alt+95)+30+(im.shape[0]/2-b+23),p,p,-.05)
  rodape(cv,c,t)
def numero_txt(c,t):
  a=c.em(c["em"],0);p=sai(P(t,a,c["dura"] or .7));v=(c["de"] or 0)+(c["valor"]-(c["de"] or 0))*p;return num(v,c["casas"] or 0,c["pre"] or "",c["suf"] or "")
def v_numero(cv,c,t):
  s=numero_txt(c,t);fim=num(c["valor"],c["casas"] or 0,c["pre"] or "",c["suf"] or "");f=cabe(fim,480,W-150,800,tr=-.05);y=c.alt*.47;c.som(c.em(c["em"],0)+.6,"grave");q=P(t,c.em(c["em"],0)+.55,.7)
  if 0<q<1:cv2.circle(cv,(W//2,int(y)),int(250+380*sai(q)),tuple([int(90*(1-q))]*3),3,cv2.LINE_AA)
  esc(cv,s,W/2,y+f*.36,f,800,"#FFFFFF",al="m",tr=-.05,z=.9+.1*mola(P(t,0,.35))+.02*t);p=sai(P(t,.5,.3));esc(cv,c["sub"] or "",W/2,y+f*.36+110,44,550,"#B9BBC0",al="m",a=p,by=(1-p)*8)
def v_lista(cv,c,t):
  titulo(cv,c,t);I=c["itens"];h=130*len(I)+60;y=440;p=mola(P(t,.1,.4));por(cv,caixa(W-140,h,48,"#FFFFFF",30),W/2,y+h/2+(1-p)*60,1,min(1,p));E=TEMA[EST]
  for i,e in enumerate(I):
    e=e if isinstance(e,dict) else dict(texto=e);a=c.em(e.get("em"),.5+i*.45);k=mola(P(t,a,.25));Y=y+30+65+130*i+(1-p)*60;q=P(t,.2+i*.05,.25);c.som(a,"clique");cv2.circle(cv,(150,int(Y)),28,(206,208,212),4,cv2.LINE_AA) if q>.5 else 0
    if k>0:disco(cv,150,Y,31*k,E["ac"]);linha(cv,[(137,Y+1),(147,Y+11),(164,Y-10)],"#FFFFFF",6) if k>.7 else 0
    L=esc(cv,e["texto"],215,Y+17,cabe(e["texto"],48,W-140-190,620),620,E["tx"],a=q*(1 if k>0 else .45))
    if e.get("risca") and k>0:linha(cv,[(215,Y+2),(215+L*sai(P(t,a,.25)),Y+2)],"#8A8D93",4)
def v_placar(cv,c,t):
  I=c["itens"];ga=sum(1 for e in I if e["lado"]=="a" and t>=c.em(e.get("em"),0)+.2);gb=sum(1 for e in I if e["lado"]=="b" and t>=c.em(e.get("em"),0)+.2);E=TEMA[EST]
  for x,g,m,al in ((170,ga,c["a"],-1),(W-170,gb,c["b"],1)):selo(cv,m.get("icone",m),x,300,120);esc(cv,m["nome"],x,408,34,700,E["tx"],al="m");esc(cv,str(g),x-al*195,362,170,800,E["tx"],al="m")
  esc(cv,"×",W/2,335,90,500,"#A9ABB0",al="m");w,h=(W-140-24)//2,190
  for i,e in enumerate(I):
    a=c.em(e.get("em"),.4+i*.35);p=P(t,a,.35);x,y=70+w/2+(i%2)*(w+24),560+(i//2)*(h+22);c.som(a,"clique");v=io(p);sx=abs(math.cos(v*math.pi));por(cv,caixa(w,h,40,"#FFFFFF",18),x,y,1,P(t,.05*i,.25),0,max(.02,sx) if p<.5 else .02) if p<.5 else 0
    if p>=.5:
      im=caixa(w,h,40,"#FFFFFF",18).copy();o=(im.shape[0]-h)//2;m=masc(w,h,40)[...,None];im[o:o+h,o:o+w,:3]=arte((c["a"] if e["lado"]=="a" else c["b"]).get("arte"),w,h)*m
      k=im[...,:3].copy();esc(k,e["nome"],o+34,o+70,44,750,"#FFFFFF");esc(k,e.get("sub",""),o+34,o+108,28,450,"#FFFFFF",a=.8);esc(k,e.get("valor",""),o+34,o+160,40,700,"#FFFFFF");im=np.dstack([k,im[...,3]]);por(cv,im,x,y,1,1,0,max(.02,sx))
  rodape(cv,c,t)
def v_midia(cv,c,t):
  tt=bool(c["titulo"]);titulo(cv,c,t);w=W-120;h=int(w*(c["prop"] or .5625));y=(430 if tt else 330) if c.lay!="dividido" else max(40,(c.alt-h)//2);p=sai(P(t,0,.4));por(cv,caixa(w,h,44,"#FFFFFF",30),W/2,y+h/2+(1-p)*50,1,p);cola(cv,arte(c["midia"],w,h,t),60,y+(1-p)*50,44,p)
  if c["rotulo"]:q=mola(P(t,.35,.3));im,L,b=tx(c["rotulo"],34,650,"#FFFFFF");por(cv,caixa(L+56,66,33,"#17181A"),60+34+(L+56)/2,y+62,q,q);por(cv,im,60+34+(L+56)/2,y+62+im.shape[0]/2-b+12,q,q)
  if c["etapas"]:
    E=c["etapas"];Y=y+h+130;linha(cv,[(90,Y),(W-90,Y)],"#C9CBD0",4);k=0
    for i,e in enumerate(E):
      if t>=c.em(e.get("em"),i*c.dur/len(E)):k=i;a=c.em(e.get("em"),i*c.dur/len(E))
      cv2.circle(cv,(int(90+(W-180)*i/max(1,len(E)-1)),Y),7,(160,163,169),-1,cv2.LINE_AA)
    x=90+(W-180)*(max(0,k-1)+io(P(t,a,.35))*(k>0))/max(1,len(E)-1);disco(cv,x,Y,20,TEMA[EST]["ac"]);esc(cv,E[k]["texto"],70,Y-45,56,750,TEMA[EST]["tx"])
  rodape(cv,c,t)
def cursor(cv,x,y,clique=0.,nome="você"):
  s=1-.15*clique;q=np.array([(0,0),(0,58),(15,45),(25,68),(36,63),(26,41),(45,41)],np.float32)*s+[x,y];q=np.round(q*16).astype(np.int32);cv2.fillPoly(cv,[q],(20,20,22),cv2.LINE_AA,4);cv2.polylines(cv,[q],True,(255,255,255),4,cv2.LINE_AA,4)
  im,L,b=tx(nome,28,650,"#FFFFFF");por(cv,caixa(L+36,46,23,"#17181A"),x+75+L/2,y+78);por(cv,im,x+75+L/2,y+78+im.shape[0]/2-b+10)
def v_janela(cv,c,t):
  """cartão de interface com botão que é clicado"""
  dv=c.lay=="dividido";w,h=W-200,560 if dv else 760;y=c.alt/2 if dv else 760;p=mola(P(t,0,.4));a=c.em(c["clica"],c.dur*.6);k=P(t,a,.12)*(1-P(t,a+.12,.15));c.som(a,"clique");E=TEMA[EST];por(cv,caixa(w,h,52,"#FFFFFF",32),W/2,y+(1-p)*60,1,min(1,p))
  if p<.6:return
  mh=h-270;cola(cv,arte(c["midia"],w-60,mh,t),130,y-h/2+30,30);esc(cv,c["titulo"],140,y+h/2-155,cabe(c["titulo"],50,w-80),750,E["tx"]);im,L,b=tx(c["botao"],44,700,"#FFFFFF");bw=w-80
  por(cv,caixa(bw,96,48,E["ac"]),W/2,y+h/2-70,1-.05*k);por(cv,im,W/2,y+h/2-70+im.shape[0]/2-b+15,1-.05*k);m=io(P(t,a-.7,.6));cursor(cv,W-150+(W/2+90-W+150)*m,y+h/2+150-222*m,k)
def v_pergunta(cv,c,t):
  titulo(cv,c,t,190 if c.lay=="dividido" else 420);x,y=60,(300 if c.lay=="dividido" else 560);E=TEMA[EST]
  for i,o in enumerate(c["opcoes"]):
    L=larg(o,38,650)+70
    if x+L>W-60:x=60;y+=104
    p=mola(P(t,.25+i*.12,.3));por(cv,caixa(int(L),84,42,"#FFFFFF",14),x+L/2,y,p,min(1,p));esc(cv,o,x+L/2,y+13,38,650,E["tx"],al="m",a=min(1,p));x+=L+20
  y+=130;s=c["campo"] or "Comente aqui";a=c.em(c["em"],1.);n=int(len(s)*P(t,a,.045*len(s)));c.som(a,"teclas");por(cv,caixa(W-120,104,52,"#FFFFFF",16,E["tx"],4),W/2,y);L=esc(cv,s[:n],115,y+14,40,550,E["tx"]);ret(cv,122+L,y-24,126+L,y+24,E["tx"]) if int(t*2)%2==0 or n<len(s) else 0;disco(cv,W-112,y,36,E["tx"]);linha(cv,[(W-112,y+16),(W-112,y-14)],"#FFFFFF",6);linha(cv,[(W-125,y-2),(W-112,y-16),(W-99,y-2)],"#FFFFFF",6)
# ---------- estilo soft: simples e limpo ----------
ICO=dict(
 comentar='<path d="M12 3.5c5 0 9 3.4 9 7.9s-4 7.9-9 7.9c-1 0-2-.1-2.900-.4L4.500 21l1-3.800C3.900 15.700 3 13.700 3 11.400 3 6.900 7 3.500 12 3.500z" fill="C"/>',
 curtir='<path d="M12 20.500S3.200 15.300 3.200 9.200A4.700 4.700 0 0 1 12 6.900a4.700 4.700 0 0 1 8.800 2.300c0 6.100-8.800 11.300-8.800 11.300z" fill="C"/>',
 seguir='<circle cx="10" cy="8" r="4" fill="C"/><path d="M2.500 20c0-4 3.300-6.500 7.500-6.500s7.500 2.500 7.500 6.500z" fill="C"/><path d="M19 7v6M16 10h6" stroke="C" stroke-width="2.200" stroke-linecap="round"/>',
 estrela='<path d="M12 2.800l2.800 5.900 6.400.8-4.700 4.500 1.200 6.400L12 17.300l-5.700 3.100 1.200-6.400L2.800 9.500l6.400-.8z" fill="C"/>',
 certo='<path d="M5 12.500l4.500 4.500L19 7.500" fill="none" stroke="C" stroke-width="2.800" stroke-linecap="round" stroke-linejoin="round"/>',
 cadeado='<rect x="5" y="10.500" width="14" height="10" rx="2.500" fill="C"/><path d="M8 11V8a4 4 0 0 1 8 0v3" fill="none" stroke="C" stroke-width="2.200"/>',
 enviar='<path d="M12 19V5.500M6 11l6-6 6 6" fill="none" stroke="C" stroke-width="2.600" stroke-linecap="round" stroke-linejoin="round"/>',
 mensagem='<path d="M21 3L10.500 13.500M21 3l-6.500 18-4-7.500L3 9.500z" fill="none" stroke="C" stroke-width="2.200" stroke-linejoin="round"/>',
 pasta='<path d="M3 6.500A2 2 0 0 1 5 4.500h4.500l2 2.500H19a2 2 0 0 1 2 2V17a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z" fill="C"/>',
 tocar='<path d="M8 5.500v13l10.500-6.500z" fill="C"/>',
 brilho='<path d="M12 2.500l1.800 6.700 6.700 2.800-6.700 2.300L12 21.500l-1.800-7.200L3.500 12l6.700-2.800z" fill="C"/>')
@lru_cache(80)
def ico(n,tam,cor):
  """ícone nomeado (ICO) ou imagem da pasta do roteiro, RGBA pré-multiplicado"""
  if n in ICO:
    import resvg_py,io as _io
    s=f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="{tam}" height="{tam}">{ICO[n].replace(chr(34)+"C"+chr(34),chr(34)+cor+chr(34))}</svg>'
    i=Image.open(_io.BytesIO(bytes(resvg_py.svg_to_bytes(svg_string=s)))).convert("RGBA")
  else:
    p=n if os.path.isabs(n) else os.path.join(RAIZ,n)
    if not os.path.exists(p):raise SystemExit(f"ícone '{n}' não existe. Opções: {', '.join(ICO)} ou um PNG")
    i=Image.open(p).convert("RGBA").resize((tam,tam),Image.LANCZOS)
  k=np.asarray(i,np.float32);return np.dstack([k[...,:3]*k[...,3:]/255,k[...,3]]).astype(np.uint8)
def bola(cv,n,x,y,r,p=1.,cor=None,tinta="#FFFFFF"):
  """círculo colorido com ícone"""
  if p<=0:return
  por(cv,caixa(2*r,2*r,r,cor or TEMA[EST]["ac"],10),x,y,p,min(1,p));por(cv,ico(n,int(r*1.05),tinta),x,y,p,min(1,p))
@lru_cache(2)
def fundo_soft(cor):
  b=np.empty((H,W,3),np.uint8);b[:]=hexa(cor);q=np.array(hexa(cor))*.955
  for y in range(18,H,36):
    for x in range(18,W,36):b[y-1:y+1,x-1:x+1]=q
  return b
CURVA=np.clip(255*(lambda x:x+.10*(x-.5)*(1-(2*x-1)**2)*2)(np.arange(256)/255),0,255).astype(np.uint8)
def enquadra(t,a,b,w,h,alvo,z):
  """escala e canto do recorte que mantém o rosto na altura pedida"""
  s,i=origem_t(t);k=min(int(s*FPS),len(FX)-1) if FX is not None else 0
  # aproximação lenta dentro de cada trecho, alternando o corte: quase imperceptível
  z*=(1.03 if i%2 else 1.)+.006*min(8,s-SEG[i][0]);cx,cy=(FX[k]/[b,a]) if FX is not None else (.5,.42);e=max(w/b,h/a)*z;cy+=(.5-alvo)*h/e/a
  cw,ch=w/e,h/e;return s,e,cl(cx*b-cw/2,0,b-cw),cl(cy*a-ch/2,0,a-ch)
def rosto_soft(t,w,h,alvo=.4,z=1.):
  f=quadro(f"{DIR}/cfr.mp4",origem_t(t)[0]);a,b=f.shape[:2];s,e,x,y=enquadra(t,a,b,w,h,alvo,z);o=cv2.warpAffine(f,np.array([[e,0,-x*e],[0,e,-y*e]],np.float32),(w,h),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
  if e>1.2:o=cv2.addWeighted(o,1.35,cv2.GaussianBlur(o,(0,0),2.2),-.35,0)
  return cv2.LUT(o,CURVA)
def bolha(cv,c,t,x=770,y=1235,r=196):
  p=mola(P(t,.12,.32))
  if p<=.05:return
  q=max(8,int(2*r*p));por(cv,caixa(q,q,q//2,"#FFFFFF",22),x,y);cola(cv,rosto_soft(c.ini+t,q,q,.46,1.3),x-q/2,y-q/2,q/2)
def cab(cv,c,t,y=236):
  """cabeçalho pequeno: ícone + título"""
  if not c["titulo"]:return
  p=sai(P(t,.06,.25));x=100
  if c["icone"]:por(cv,ico(c["icone"],54,TEMA[EST]["ac"]),x+27,y-16,p,p);x+=74
  esc(cv,c["titulo"],x,y,50,620,TEMA[EST]["tx"],tr=-.035,a=p)
def s_carrossel(cv,c,t):
  """fila de cartões que anda; 'foco' ganha contorno quando a palavra é dita"""
  I=c["itens"];w,h=300,534;g=34;y=250;n=len(I);d=c.dur;f=c["foco"] if c["foco"] is not None else n-1;tf=c.em(c["em"],d*.6);u=0.
  for k in range(1,f+1):u+=io(P(t,.35+(tf-.35)*(k-1)/max(1,f),min(.42,(tf-.35)/max(1,f))))
  for i,e in enumerate(I):
    p=sai(P(t,.03+i*.05,.3));x=W/2-w/2+(i-u)*(w+g)+(1-p)*260
    if x>W+20 or x+w<-20:continue
    on=P(t,tf,.12) if i==f else 0
    por(cv,caixa(w,h,30,"#FFFFFF",16),x+w/2,y+h/2)
    if on:por(cv,caixa(w+16,h+16,38,TEMA[EST]["ac"]),x+w/2,y+h/2,1,on)
    cola(cv,arte(e["midia"],w,h,t),x,y,30)
    if e.get("texto"):por(cv,caixa(int(larg(e["texto"],28,620))+40,50,25,"#FFFFFF",8),x+w/2,y+h-46);esc(cv,e["texto"],x+w/2,y+h-37,28,620,TEMA[EST]["tx"],al="m")
  if f:c.som(tf,"clique")
def s_linha(cv,c,t):
  """prévia com linha do tempo; as etiquetas acendem na palavra ou em sequência"""
  I=c["itens"];w=W-200;h=400;y=280;cab(cv,c,t);por(cv,caixa(w,h,36,"#111111",20),W/2,y+h/2);cola(cv,arte(c["midia"],w,h,t),100,y,36)
  Y=y+h+26;a=[c.em(e.get("em"),.3+i*(c.dur-.9)/len(I)) for i,e in enumerate(I)];hp=230;por(cv,caixa(w,hp,30,"#FFFFFF",16),W/2,Y+hp/2);x0,x1=132,W-132
  for k in range(3):ret(cv,x0,Y+32+k*62,x1,Y+76+k*62,"#F1F0EE")
  X=[x0]*3
  for i,e in enumerate(I):
    k=i%3;L=int(larg(e["texto"],27,620))+38;p=mola(P(t,a[i],.2))
    if p>0:por(cv,caixa(L,44,11,TEMA[EST]["ac"] if i%2==0 else TEMA[EST]["tx"]),X[k]+L/2,Y+54+k*62,1,min(1,p),0,max(.1,p));esc(cv,e["texto"],X[k]+19,Y+63+k*62,27,620,"#FFFFFF",a=P(t,a[i]+.06,.1))
    if p>0 and i%2==0:c.som(a[i],"tique")
    X[k]+=L+10
  q=x0+(x1-x0)*cl(t/c.dur);ret(cv,q-2,Y+16,q+2,Y+hp-16,TEMA[EST]["ac"])
def s_alternar(cv,c,t):
  """seletor de duas opções; a prévia acompanha a escolha"""
  A,B=c["opcoes"];tb=c.em(B.get("em"),c.dur*.55);k=io(P(t,tb-.04,.24));E=TEMA[EST];c.som(tb,"clique");w,h=620,820 if c["bolha"] is False else 640
  y=350;w=int(h*.72);bx=W-240;p=sai(P(t,.05,.25));por(cv,caixa(bx,112,56,"#FFFFFF",14),W/2,236,1,p);m=bx/2;por(cv,caixa(int(m-16),88,44,E["ac"]),W/2-m/2+m*k,236,1,p)
  for i,o in enumerate((A,B)):
    on=1-abs(k-i);X=W/2-m/2+m*i;esc(cv,o["texto"],X,251,40,620,E["tx"],al="m",a=p*(1-on));esc(cv,o["texto"],X,251,40,620,"#FFFFFF",al="m",a=p*on)
  for i,o in enumerate((A,B)):
    X=W/2+(i-k)*(w+90)
    if -w<X<W+w:
      por(cv,caixa(w,h,40,"#FFFFFF",22),X,y+h/2);im=rosto_soft(c.ini+t,w,h,.42,1.05) if o["midia"]=="rosto" else arte(o["midia"],w,h,t if i==0 else max(0,t-tb));cola(cv,im,X-w/2,y,40)
def s_lista(cv,c,t):
  """cartões brancos que recebem o visto quando a palavra é dita"""
  cab(cv,c,t);E=TEMA[EST]
  for i,e in enumerate(c["itens"]):
    a=c.em(e.get("em"),.3+i*.6);p=sai(P(t,.08+i*.07,.28));q=mola(P(t,a,.24));y=370+i*158+(1-p)*40;por(cv,caixa(W-200,132,34,"#FFFFFF",14),W/2,y,1,p);por(cv,caixa(64,64,32,"#EDECEA"),172,y,1,p)
    if q>0:bola(cv,e.get("icone","certo"),172,y,32,q,E["tx"] if e.get("alerta") else E["ac"]);c.som(a,"tique")
    esc(cv,e["texto"],232,y+(4 if e.get("sub") else 14),cabe(e["texto"],42,W-380,620),620,E["tx"],tr=-.03,a=p*(.35+.65*min(1,q)))
    if e.get("sub"):esc(cv,e["sub"],232,y+44,32,450,"#8A8782",tr=0,a=p*(.35+.65*min(1,q)))
def s_cartao(cv,c,t,y=1416):
  """cartão branco sobre o vídeo: ícone, rótulo pequeno, título e botão opcional que muda ao clique"""
  a=c.em(c["em"],.2);b=c.em(c["some"]) if c["some"] else c.dur+1;p=mola(P(t,a,.26));q=1-P(t,b,.14);E=TEMA[EST]
  if p<=0 or q<=0:return
  c.som(a,"pop");y+=(1-min(1,p))*50;w=W-200;por(cv,caixa(w,156,38,"#FFFFFF",22),W/2,y,.94+.06*p,min(1,p)*q);A=min(1,p)*q
  if c["icone"]:por(cv,ico(c["icone"],64,E["ac"]),180,y,1,A)
  x=240 if c["icone"] else 146
  if c["sub"]:esc(cv,c["sub"],x,y-16,30,450,"#8A8782",tr=0,a=A)
  L=300 if c["botao"] else 0;esc(cv,c["cartao"],x,y+(34 if c["sub"] else 16),cabe(c["cartao"],46,W-150-x-L,640),640,E["tx"],tr=-.03,a=A)
  if c["botao"]:
    k=c.em(c["clica"],c.dur*.7);on=t>=k;s=c["feito"] if on and c["feito"] else c["botao"];w=int(larg(s,32,640))+64;e=1-.07*math.sin(math.pi*P(t,k,.2));por(cv,caixa(w,80,40,E["ac"] if on else E["tx"]),W-130-w/2,y,e,A);esc(cv,s,W-130-w/2,y+11,32,640,"#FFFFFF",al="m",a=A)
    c.som(k,"clique")
def s_comentar(cv,c,t,y=1416):
  """campo de comentário sendo digitado e enviado"""
  a=c.em(c["em"],.6);p=mola(P(t,c.em(c["entra"],max(0,a-.7)),.26));b=c.em(c["some"]) if c["some"] else c.dur+1;q=1-P(t,b,.14);E=TEMA[EST]
  if p<=0 or q<=0:return
  A=min(1,p)*q;s=c["campo"];n=int(round(len(s)*P(t,a,.06*len(s))));fim=a+.06*len(s)+.16;on=t>=fim;c.som(max(0,a-.7) if not c["entra"] else c.em(c["entra"]),"pop");c.som(a,"teclas");c.som(fim,"clique")
  por(cv,caixa(W-200,128,64,"#FFFFFF",22),W/2,y,.94+.06*p,A);L=esc(cv,s[:n],164,y+17,50,620,E["tx"],tr=-.03,a=A) if n else 0
  if not n:esc(cv,c["dica"] or "Adicione um comentário",168,y+14,40,450,"#A5A29D",a=A)
  if n and int(t*2.500)%2==0 or 0<n<len(s):ret(cv,170+L,y-26,174+L,y+26,E["ac"],A)
  e=1+.16*math.sin(math.pi*P(t,fim,.24));por(cv,caixa(92,92,46,E["ac"] if n else "#DAD7D2"),W-164,y,e,A);por(cv,ico("certo" if on else "enviar",52,"#FFFFFF"),W-164,y,e,A)
def s_icones(cv,c,t,y=1420):
  """botões redondos que surgem na palavra (curtir, seguir, estrela...)"""
  I=c["itens"];T=[c.em(e.get("em"),.3+i*.5) for i,e in enumerate(I)];g=210;x=W/2-g*(len(I)-1)/2
  for i,e in enumerate(I):
    p=mola(P(t,T[i],.26));X=x+g*i
    if p>0:
      por(cv,sombra_tx(e["texto"],32,600,"sans"),X,y+92,1,min(1,p));bola(cv,e["icone"],X,y,54,p);esc(cv,e["texto"],X,y+100,32,600,"#FFFFFF",al="m",a=min(1,p));c.som(T[i],"pop")
def vazio(cv,c,t):cab(cv,c,t)
@lru_cache(400)
def sombra_tx(s,tam,peso,f,tr=-.02):
  im,L,b=tx(s,tam,peso,"#000000",f,tr);q=40;im=cv2.copyMakeBorder(im,q,q,q,q,cv2.BORDER_CONSTANT);k=cv2.GaussianBlur(im.astype(np.float32),(0,0),13)*1.15+cv2.GaussianBlur(im.astype(np.float32),(0,0),4)*.35;return np.clip(k*.62,0,255).astype(np.uint8)
EST_TX={"~":("sans",300,62,-.02,74),"*":("sans",640,132,-.05,124),"_":("serif",400,146,-.02,122)}   # fonte, peso, tamanho, espaçamento, altura da linha
def queixo(c,T0,T1):
  """altura do queixo na tela (o maior valor no intervalo), para a legenda nunca cobrir o rosto"""
  if QX is None:return 0
  a,b=TAM;o=0
  for T in np.linspace(T0,max(T0,min(T1,c.fim-.01)),4):s,e,x,y=enquadra(T,a,b,W,H,c["alvo"] or .4,c["zoom"] or 1.);o=max(o,(QX[min(int(s*FPS),len(QX)-1)]-y)*e)
  return o
QX=None;TAM=(H,W)
def monta_soft():
  """casa ROT['legendas'] com as palavras faladas; o que não estiver lá vira linha simples"""
  O=[];i=0;L=ROT.get("legendas") or []
  def simples(P_):
    global PALO
    B=[c.ini-.05 for c in CENAS];ps=[]
    for w in P_:   # a linha nunca atravessa a troca de cena
      if ps and sum(w[1]>=x for x in B)==ps[-1][0]:ps[-1][1].append(w)
      else:ps.append((sum(w[1]>=x for x in B),[w]))
    for _,P_ in ps:g=PALO;PALO=P_;O.extend(dict(k=0,l=[("",[(re.sub(r"[;:]$","",w).lower() if not (w.isupper() and len(norm(w))>1) and norm(w) not in PROPRIOS else w,a,b) for w,a,b in q])],a=q[0][1],b=q[-1][2]) for q in grupos(26));PALO=g
  for s in L:
    ls=[(x[0],x[1:]) if x[0] in "~*_" else ("",x) for x in s.split("|")];W_=[w for _,x in ls for w in x.split()];alvo=[norm(w) for w in W_ if norm(w)];j=next((k for k in range(i,len(PALO)) if [norm(p[0]) for p in PALO[k:k+len(alvo)]]==alvo),None)
    if j is None:raise SystemExit(f"legenda não bate com a fala: {s!r}. Próximas palavras: {' '.join(p[0] for p in PALO[i:i+12])}")
    simples(PALO[i:j]);it=iter(PALO[j:j+len(alvo)]);u=None;R=[]
    for e,x in ls:
      q=[]
      for w in x.split():
        if norm(w):u=next(it)
        q.append((w,u[1],u[2]))
      R.append((e,q))
    O.append(dict(k=int(any(e for e,_ in ls)),l=R,a=PALO[j][1],b=PALO[j+len(alvo)-1][2]));i=j+len(alvo)
  simples(PALO[i:]);return O
def leg_soft(cv,c,t):
  T=c.ini+t;lu=c.lay=="arte";tem=lu and c["bolha"] is not False;cor=TEMA[EST]["tx"] if lu else "#FFFFFF";carta=c.lay=="rosto" and c["tipo"]
  for i,g in enumerate(GR):
    n=GR[i+1]["a"] if i+1<len(GR) else 1e9;b=max(g["b"]-.1,min(n-.15,g["b"]+.55));b=min(b,n-.13)
    if not g["a"]-.1<=T<b+.07 or not c.ini-.08<=g["a"]<c.fim-.05:continue
    qx=0 if lu else queixo(c,g["a"],b)
    q=1-P(T,b,.07)
    if not g["k"]:   # linha simples: cada palavra aparece ao ser dita
      tam,pe=50,600;F=[g["l"][0][1]]
      if tem:   # ao lado da bolha: quebra em linhas curtas
        F=[[]]
        for w in g["l"][0][1]:
          if F[-1] and larg(" ".join(x[0] for x in F[-1]+[w]),tam,pe)>430:F.append([])
          F[-1].append(w)
      for k,li in enumerate(F):
        L=[larg(w[0],tam,pe) for w in li];e=tam*.25;tot=sum(L)+e*(len(L)-1);X=100 if tem else W/2-tot/2;y=(1215 if tem else (1400 if lu else min(max(1262,qx+88),1300 if carta else 1470)))+k*62
        for w,l in zip(li,L):
          p=P(T,w[1]-.05,.12)*q
          if not lu:por(cv,sombra_tx(w[0],tam,pe,"sans"),X+l/2,y-14,1,p)
          esc(cv,w[0],X,y,tam,pe,cor,a=p);X+=l+e
      continue
    alt=sum(EST_TX[e or "~"][4] for e,_ in g["l"]);y=(1010 if tem else 1180 if not lu else 1290)+(0 if len(g["l"])>1 else 60)
    if not lu:y=max(y,qx+92)
    if carta:y=min(y,1300-alt+60)
    mx=W-200 if not tem else 860
    for e,li in g["l"]:
      f,pe,tam,tr,al=EST_TX[e or "~"];s=" ".join(w[0] for w in li);y0=y;tam=cabe(s,tam,mx if y<1050 or not tem else 470,pe,f,tr);X=100;esp=tam*(.25 if f=="sans" else .2);y+=al if e!="~" else al
      yb=y0+{"~":0,"*":46,"_":46}[e or "~"]
      for w in li:
        l=larg(w[0],tam,pe,f,tr);k=int(math.floor((T-w[1]+.075)*FPS+1e-3))   # quadros desde a entrada
        if e in("*","_"):
          if 0<=k<3:ret(cv,X,yb-tam*.74,X+l*(.16 if k==0 else 1),yb+tam*(.06 if e=="*" else .16),cor,q)
          on=float(k>=3)
          if k>=0:SO_SOM.append((round(w[1]-.05,2),"tique" if e=="_" else "toque"))
        else:on=P(T,w[1]-.05,.1)*.95
        if on:
          if not lu:por(cv,sombra_tx(w[0],int(tam),pe,f,tr),X+l/2,yb-tam*.3,1,on*q)
          esc(cv,w[0],X,yb,tam,pe,cor,f=f,tr=tr,a=on*q)
        X+=l+esp
SO_SOM=[];PROPRIOS=set()
def desenha_soft(c,t):
  E=TEMA[EST];T=c.ini+t
  if c.lay=="arte":cv=fundo_soft(E["bg"]).copy()
  else:
    cv=rosto_soft(T,W,H,c["alvo"] or .4,c["zoom"] or 1.)
    cv=(cv*sombra_baixo()).astype(np.uint8)
  if c["tipo"]:
    if c["tipo"] not in COMP[EST]:raise SystemExit(f"o estilo soft não tem o componente '{c['tipo']}'. Opções: {', '.join(COMP[EST])}")
    COMP[EST][c["tipo"]](cv,c,t)
  if c.lay=="arte" and c["bolha"] is not False:bolha(cv,c,t)
  leg_soft(cv,c,t);return cv
@lru_cache(1)
def sombra_baixo():
  """escurece de leve a faixa da legenda, para o branco ler sobre roupa clara"""
  y=np.arange(H)/H;return (1-.29*np.exp(-((y-.69)/.13)**2))[:,None,None].astype(np.float32)
def quadro_soft(T):
  i=max(k for k,c in enumerate(CENAS) if T>=c.ini-1e-6);c=CENAS[i];t=T-c.ini;B=desenha_soft(c,t);ant=CENAS[i-1] if i else None;f=ROT.get("escurecer")
  if f and T>DUR-f:B=(B*(1-.9*io(P(T,DUR-f,f*.85)))).astype(np.uint8)
  if not i:return B
  tr=c["entrada"] or ("corte" if c.lay==ant.lay=="rosto" else "deslizar")
  if tr=="corte":return B
  A=lambda:desenha_soft(ant,ant.dur-.001)
  if tr=="deslizar":
    d=.27;c.som(-.06,"sopro")
    if t<d:
      p=1-(1-P(t+1/FPS,0,d))**4;x=int(W*(1-p))
      if c.lay=="arte":a=A();o=a.copy();s=int(x*.25);o[:,:W]=np.roll(a,-(W-x)//4,1);o[:,x:]=B[:,:W-x] if x else B
      else:o=B.copy();a=A();o[:,:x]=a[:,W-x:] if x else o[:,:0]
      return o
  elif tr=="chicote":
    d=.27;c.som(-.12,"sopro")
    if t<d:
      p=t/d;k=int(150*(1-p)**1.500)|1;s=int(W*.5*(1-p)**2.500);o=np.roll(cv2.copyMakeBorder(B,0,0,s,0,cv2.BORDER_REFLECT)[:,:W],0,1) if s else B
      return cv2.blur(o,(k,1)) if k>2 else o
  else:raise SystemExit("entrada desconhecida no soft: "+tr)
  return B
# ---------- componentes: dossiê ----------
def pessoa(cv,x,y,h,cor,esp=4,noiva=False,balanco=0.):
  q=h/100;L=lambda *p:linha(cv,[(x+a*q,y+b*q) for a,b in p],cor,esp);b=balanco*6
  L((-11,-50),(11,-50),(11,-30),(-11,-30),(-11,-50));[cv2.circle(cv,(int(x+k*q),int(y-41*q)),max(1,int(2*q)),hexa(cor),-1,cv2.LINE_AA) for k in(-4,4)];L((0,-30),(0,12) if not noiva else (0,-5));L((-22,-2+b),(0,-20),(22,-2-b))
  if noiva:L((0,-20),(-20,34),(20,34),(0,-20));L((-6,34),(-6,48));L((6,34),(6,48));L((-11,-48),(-22,-30),(-26,0),(-24,14))
  else:L((-16,48),(0,12),(16,48))
def icone(cv,n,x,y,r,cor,t=0.,fundo="#DE1F2B"):
  e=max(4,int(r*.045));L=lambda *p:linha(cv,[(x+a*r,y+b*r) for a,b in p],cor,e);Q=lambda a,b,c,d:ret(cv,x+a*r,y+b*r,x+c*r,y+d*r,cor)
  C=lambda a,b,q,k=e:cv2.circle(cv,(int(x+a*r),int(y+b*r)),int(q*r),hexa(cor),k,cv2.LINE_AA);p=sai(cl(t/.6))
  if n=="pausa":Q(-.3,-.42,-.08,.42);Q(.08,-.42,.3,.42)
  elif n=="play":cv2.fillPoly(cv,[np.array([(x-.25*r,y-.42*r),(x-.25*r,y+.42*r),(x+.45*r,y)],np.int32)],hexa(cor),cv2.LINE_AA)
  elif n=="pessoa":pessoa(cv,x,y,r*1.15,cor,e,balanco=math.sin(t*4))
  elif n=="casal":pessoa(cv,x-.33*r,y,r,cor,e,True,math.sin(t*4));pessoa(cv,x+.33*r,y,r,cor,e,False,math.sin(t*4+1))
  elif n=="tesoura":
    a=.32+.22*math.sin(t*9)*(t<1.2);[(C(-.42,k*.3,.15),L((-.29,k*.22),(.55,-k*a))) for k in(-1,1)]
  elif n=="chip":
    L((-.4,-.4),(.4,-.4),(.4,.4),(-.4,.4),(-.4,-.4));L((-.18,-.18),(.18,-.18),(.18,.18),(-.18,.18),(-.18,-.18))
    for k in(-.26,-.09,.09,.26):L((k,-.4),(k,-.58));L((k,.4),(k,.58));L((-.4,k),(-.58,k));L((.4,k),(.58,k))
  elif n=="rede":
    K=[[(-.5,b) for b in(-.32,0,.32)],[(0,b) for b in(-.45,-.15,.15,.45)],[(.5,b) for b in(-.2,.2)]];[linha(cv,[(x+a[0]*r,y+a[1]*r),(x+(a[0]+(b[0]-a[0])*p)*r,y+(a[1]+(b[1]-a[1])*p)*r)],cor,2) for i in(0,1) for a in K[i] for b in K[i+1]];[C(a,b,.075,-1) for k in K for a,b in k]
  elif n=="infinito":
    q=np.linspace(0,6.283*p,90);X=.68*np.cos(q)/(1+np.sin(q)**2);Y=X*np.sin(q);L(*zip(X,Y));k=t*2.2;a=.68*math.cos(k)/(1+math.sin(k)**2);disco(cv,x+a*r,y+a*math.sin(k)*r,.085*r,"#05080B")
  elif n=="globo":
    for k in np.linspace(-1.2,1.2,7):q=np.linspace(0,6.29,60);L(*[(.62*math.cos(k)*math.cos(u),.62*math.sin(k)+.62*math.cos(k)*math.sin(u)*.16) for u in q])
    for k in range(6):o=k*math.pi/6+t*.5;L(*[(.62*math.cos(u)*math.cos(o),.62*math.sin(u)) for u in np.linspace(-1.57,1.57,40)])
    C(0,0,.62)
  elif n=="cadeado":L((-.34,-.05),(.34,-.05),(.34,.5),(-.34,.5),(-.34,-.05));L(*[(-.22*math.cos(u),-.05-.38*math.sin(u)) for u in np.linspace(0,3.14,24)]);C(0,.2,.06,-1);L((0,.2),(0,.34))
  elif n=="coracao":q=np.linspace(0,6.283*p,80);L(*[(.034*16*math.sin(u)**3,-.034*(13*math.cos(u)-5*math.cos(2*u)-2*math.cos(3*u)-math.cos(4*u))) for u in q])
  elif n=="lampada":L(*[(.34*math.cos(u),-.14+.34*math.sin(u)) for u in np.linspace(2.2,7.2,40)]);L((-.2,.14),(-.14,.32),(.14,.32),(.2,.14));L((-.12,.42),(.12,.42))
  else:raise SystemExit(f"ícone desconhecido: {n}")
def frase(cv,pal,t,y,tam=78,cor=None,maxw=940,enf=(),k0=0):
  """palavras entram uma a uma com borrão horizontal e a linha se recentraliza; ênfase em serifa itálica"""
  E=TEMA["dossie"];cor=cor or E["tx"];ln=[[]];x=0;esp=tam*.34
  for s,a in pal:
    it=norm(s) in enf;s=re.sub(r"[.,!?]+$","",s) if it else s;f=("serif",int(tam*1.28),400,-.01) if it else ("sans",tam,480,-.035);L=larg(s,f[1],f[2],f[0],f[3])
    if x+L>maxw and ln[-1]:ln.append([]);x=0
    ln[-1].append((s,a,f,L));x+=L+esp
  for l in ln:
    vis=[(q,sai(P(t,q[1],.16))) for q in l];tot=sum((q[3]+esp)*p for q,p in vis)-esp;X=W/2-tot/2
    for q,p in vis:
      if p>0:esc(cv,q[0],X+(1-p)*70,y,q[2][1],q[2][2],cor,q[2][0],tr=q[2][3],a=p,bx=(1-p)*34)
      X+=(q[3]+esp)*p
    y+=tam*1.32
  return y
def tarja(cv,s,x,y,t,tam=72,verm=False,al="l",risca=None):
  """etiqueta que se abre da esquerda para a direita"""
  E=TEMA["dossie"];p=sai(P(t,0,.16))
  if p<=0:return 0
  im,L,b=tx(s,tam,720,E["bg"],"sans",-.05);h=int(tam*1.28);w=L+int(tam*.5);x=x-w/2 if al=="m" else x;k=np.empty((h,w,3),np.uint8);k[:]=hexa(E["ac"] if verm else E["tx"]);por(k,im,w/2,h/2+im.shape[0]/2-b+tam*.36);cola(cv,k[:,:max(1,int(w*p))],x,y-h/2)
  if risca is not None and t>risca:q=sai(P(t,risca,.2));linha(cv,[(x-24,y+6),(x-24+(w+48)*q,y)],E["ac"],10)
  return w
def d_frase(cv,c,t):
  pal=[(w,saida_t(a)-c.ini) for w,a,b in PAL if c.a0-.15<=a<c.d["fim"]] if not c["texto"] else c.pals(c["texto"]);enf=[norm(x) for x in c["enfase"] or []];tj=c["tarja"]
  if tj:n=norm(tj["texto"]).strip();q=[norm(x) for x in tj["texto"].split()];i=next((i for i in range(len(pal)) if [norm(x[0]) for x in pal[i:i+len(q)]]==q),None);ta=pal[i][1] if i is not None else c.em(tj.get("em"),c.dur*.6);pal=pal[:i]+pal[i+len(q):] if i is not None else pal;c.som(ta,"grave")
  ic=c["icone"];y=c.alt*(.30 if ic or tj else .42)
  if ic:D=TEMA[EST];p=mola(P(t,.05,.35));r=(190 if c.lay=="dividido" else 250)*p;Y=c.alt*(.26 if c.lay=="dividido" else .34);disco(cv,W/2,Y,r,D["ac"],.5+.12*math.sin(t*3));icone(cv,ic,W/2,Y,r,D["tx"],t-.1) if p>.5 else 0;y=Y+(300 if c.lay=="dividido" else 420);c.som(.05,"pop")
  y=frase(cv,pal,t,y,c["tam"] or (66 if c.lay=="dividido" else 82),enf=enf)
  if tj:tarja(cv,tj["texto"],W/2,y+60,t-ta,tj.get("tam",104),tj.get("verm",True),"m")
def d_tarjas(cv,c,t):
  y=c.alt*.4
  if c["texto"]:y=frase(cv,c.pals(c["texto"]),t,y,78)+30
  for i,e in enumerate(c["itens"]):a=c.em(e.get("em"),.4+i*.4);c.som(a,"clique");tarja(cv,e["texto"],150+i*110,y+i*122,t-a,80,e.get("verm",False),risca=c.em(e["risca"])-a if e.get("risca") else None)
def d_numero(cv,c,t):
  s=num(c["valor"],c["casas"] or 0,c["pre"] or "",c["suf"] or "");E=TEMA[EST];f=cabe(s,560,W-90,900,"ital",-.05);X=W/2-larg(s,f,900,"ital",-.05)/2;y=c.alt*.46;c.som(0,"grave")
  for i,ch in enumerate(s):
    p=sai(P(t,.03+i*.06,.26));x=X+larg(s[:i],f,900,"ital",-.05) if i else X
    if p>0:esc(cv,ch,x+(1-p)*420,y,f,900,E["tx"],"ital",tr=-.05,a=min(1,p*2),bx=(1-p)*70)
  g=np.linspace(0,.55,int(f*.24))[:,None,None];y0=int(y-f*.2);z=cv[y0:y0+len(g)];z[:]=z*(1-g)+vinheta(E["escuro"] if c.lay=="arte" else E["bg"])[y0:y0+len(g)]*g
  for i,l in enumerate(c["linhas"] or []):l=l if isinstance(l,dict) else dict(texto=l);a=c.em(l.get("em"),.4+.3*i);p=sai(P(t,a,.18));F=cabe(l["texto"],112 if i==0 else 66,W-140,720,tr=-.045);esc(cv,l["texto"],W/2+(1-p)*60,y+190+i*105,F,720,E["tx"],al="m",tr=-.045,a=p,bx=(1-p)*26)
def d_multidao(cv,c,t):
  y0=430 if c["texto"] else 160;k=c["escala"] or 1.;px,py=int(150/k),int(196/k);nx,ny=W//px,int((1840-y0)/py);tot=nx*ny;n=tot*sai(P(t,.05,c["dura"] or 1.));cx,cy=(nx-1)/2,(ny-1)/2;o=sorted(range(tot),key=lambda i:math.hypot(i%nx-cx,(i//nx-cy)*1.2)+random.Random(i).random()*.8);c.som(.05,"sobe")
  for j,i in enumerate(o):
    if j<n:pessoa(cv,W/2+(i%nx-cx)*px,y0+80/k+i//nx*py,150/k,TEMA[EST]["tx"] if n-j>4 or n>tot-.5 else TEMA[EST]["fraco"],max(2,int(5/k)),balanco=math.sin(t*3+i))
  if c["texto"]:frase(cv,c.pals(c["texto"]),t,220,84,enf=[norm(x) for x in c["enfase"] or []])
  if c["tarja"]:a=c.em(c["tarja"].get("em"),c.dur*.5);c.som(a,"grave");tarja(cv,c["tarja"]["texto"],W/2,1480,t-a,120,True,"m")
def d_documento(cv,c,t):
  """trecho de documento com marca-texto; 'marca' = palavras exatas do trecho"""
  E=TEMA[EST];frase(cv,c.pals(c["titulo"] or ""),t,360,82,enf=[norm(x) for x in c["enfase"] or []]);F=46;ln=[[]];x=0;esp=larg("a a",F,480)-2*larg("a",F,480)
  for w in c["trecho"].split():
    L=larg(w,F,480)
    if x+L>860 and ln[-1]:ln.append([]);x=0
    ln[-1].append((w,x,L));x+=L+esp
  h=len(ln)*70+100;p=sai(P(t,.1,.3));y=620+(1-p)*80;por(cv,caixa(W-100,h,14,"#0D1216",0,"#30383D",2),W/2,y+h/2,1,p);M=[norm(w) for w in (c["marca"] or "").split()];T=[(norm(q[0]),i,q) for i,l in enumerate(ln) for q in l];k=next((k for k in range(len(T)) if M and [z[0] for z in T[k:k+len(M)]]==M),None);a=c.em(c["em"],.7)
  if M and k is None:raise SystemExit(f"cena {c.n+1}: 'marca' não aparece igual no trecho")
  if k is not None:
    c.som(a,"risco");g=T[k:k+len(M)];tot=sum(z[2][2] for z in g);ac=0
    for z in g:v=cl((sai(P(t,a,.6))*tot-ac)/z[2][2]);ac+=z[2][2];ret(cv,110+z[2][1]-8,y+44+z[1]*70,110+z[2][1]-8+(z[2][2]+esp+4)*v,y+104+z[1]*70,E["ac"],p) if v>0 else 0
  [esc(cv,w,110+x,y+90+i*70,F,480,E["tx"],a=p) for i,l in enumerate(ln) for w,x,L in l]
  if c["fonte"]:esc(cv,c["fonte"],W/2,y+h+60,30,450,E["fraco"],al="m",a=p)
def d_decifrar(cv,c,t):
  s=c["texto"];a=c.em(c["em"],0);p=P(t,a,.7);r=random.Random(int(t*15));n=int(len(s)*p);v=s[:n]+"".join(r.choice("AKXQ370MZHE") if ch!=" " else " " for ch in s[n:]);E=TEMA[EST];F=cabe(s,230,W-140,850,tr=-.05);c.som(a,"teclas");y=c.alt*.45
  frase(cv,c.pals(c["titulo"] or ""),t,y-F-50,74)
  if p<.55:esc(cv,v,W/2,y,cabe(s,190,W-140,400,"pixel",0),400,E["tx"],"pixel",al="m",tr=0)
  else:esc(cv,v if p<1 else s,W/2,y,F,850,E["tx"],al="m",tr=-.05)
  L=larg(s,F,850,tr=-.05);q=sai(P(t,a+.7,.25));ret(cv,W/2-L/2,y+45,W/2-L/2+L*q,y+58,E["ac"]) if q>0 else 0
  for i,l in enumerate(c["etiquetas"] or []):q=P(t,a+1+.15*i,.12);D=larg(l.upper(),32,500,"mono",.08);por(cv,caixa(D+50,64,2,E["bg"],0,E["fraco"],2),W/2,y+150+i*84,1,q);esc(cv,l.upper(),W/2,y+161+i*84,32,500,E["tx"],"mono",al="m",tr=.08,a=q)
def d_fila(cv,c,t):
  """dois itens trocam de lugar e o de baixo recebe carimbo"""
  E=TEMA[EST];a=c.em(c["troca"],.6);b=c.em(c["em"],a+.5);p=io(P(t,a,.3));c.som(a,"obturador");c.som(b,"carimbo");frase(cv,c.pals(c["titulo"] or ""),t,430,84,enf=[norm(x) for x in c["enfase"] or []])
  for i,s in enumerate(c["itens"][:2]):
    y=800+(i+(p if i==0 else -p))*180;ret(cv,90,y-68,W-90,y+68,E["ac"] if i==1 else E["card"]);esc(cv,s,140,y+20,cabe(s,62,520 if i==0 else 800,680,tr=-.04),680,E["tx"],tr=-.04)
    if i==0:
      q=P(t,b,.12)
      if q>0:im,L,bb=tx(c["carimbo"] or "ADIADO",60,850,E["ac"],tr=.02);k=caixa(L+50,100,4,E["card"],0,E["ac"],6).copy();por(cv,k,W-250,y,1.7-.7*q,q,-.12);por(cv,im,W-250+3,y+(im.shape[0]/2-bb+21),1.7-.7*q,q,-.12)
# ---------- componentes: painel ----------
def cx_p(c):return (190,580,1034) if c.lay=="dividido" else (445,622,W-34)
def p_midia(cv,c,t):
  M=c["midias"] or [dict(midia=c["midia"])];k=0
  for i,m in enumerate(M):
    a=c.em(m.get("em"),i*c.dur/len(M))
    if t>=a:k,t0=i,a
  w=1040 if c.lay=="dividido" else 1000;h=int(w*(c["prop"] or .5625));h=min(h,700 if c.lay!="dividido" else 600);y=(870-h)//2+20 if c.lay=="dividido" else 450;por(cv,caixa(w,h,26,"#FFFFFF",22),W/2,y+h/2);m=arte(M[k]["midia"],w,h,t-t0);z=1+.02*(t-t0);cola(cv,cobre(m,w,h,z=z),(W-w)//2,y,24)
  if c["credito"]:esc(cv,c["credito"],W/2+w/2-24,y+h-24,26,600,"#FFFFFF",al="r",a=.85)
def meio(c):return 0 if c.lay=="dividido" else 330
def p_valor(cv,c,t):
  E=TEMA[EST];o=meio(c);a=c.em(c["em"],c.dur*.45);A,B=c["antes"],c["depois"];p=io(P(t,a,.25));c.som(a,"risco");c.som(a+.75,"pop");esc(cv,(c["titulo"] or "").upper(),W/2,205+o,40,750,E["fraco"],al="m",tr=0,a=P(t,0,.12));s=A["texto"].upper();F=cabe(s,140,W-120,850,tr=-.01);y=440+o-100*p;z=1-.38*p;esc(cv,s,W/2,y,F,850,E["tx"] if p<.5 else E["fraco"],al="m",tr=-.01,a=P(t,.02,.1),z=z)
  if p<1:esc(cv,A.get("sub","").upper(),W/2,520+o,38,750,E["fraco"],al="m",tr=0,a=max(0,1-2.5*p)*P(t,.1,.1))
  if p>0:
    L=larg(s,F,850,tr=-.01)*z;linha(cv,[(W/2-L/2-16,y-F*.36*z),(W/2-L/2-16+(L+32)*sai(P(t,a+.05,.2)),y-F*.36*z)],E["ac"],9);v0,v1=A.get("valor"),B.get("valor");s2=B["texto"].upper()
    if v0 is not None and v1 is not None and t<a+.85:s2=num(v0+(v1-v0)*sai(P(t,a+.15,.7)),B.get("casas",0),B.get("pre",""),B.get("suf","")).upper()
    F2=cabe(B["texto"].upper(),160,W-110,850,tr=-.01);esc(cv,s2,W/2,630+o,F2,850,E["ac"],al="m",tr=-.01,a=P(t,a+.12,.1));esc(cv,B.get("sub","").upper(),W/2,720+o,40,800,E["tx"],al="m",tr=0,a=P(t,a+.8,.12))
def p_escala(cv,c,t):
  E=TEMA[EST];o=meio(c);N=c["niveis"];w=(W-80-14*(len(N)-1))//len(N);a=c.em(c["em"],c.dur*.5);esc(cv,c["titulo"].upper(),W/2,215+o,cabe(c["titulo"].upper(),56,W-90,850,tr=0),850,E["tx"],al="m",tr=0);esc(cv,c["sub"] or "",W/2,275+o,36,650,E["fraco"],al="m",tr=0);c.som(a,"grave")
  for i,s in enumerate(N):
    p=P(t,.25+i*max(.15,(a-.5)/len(N)),.12);at=i==c["ativo"] and t>=a;q=mola(P(t,a,.3)) if at else 0;x=40+w/2+i*(w+14);por(cv,caixa(w,124,16,E["ac"] if at else E["card"] if p>.5 else "#C9D1D4",0),x,530+o,1+.05*q);esc(cv,s.upper(),x,543+o,cabe(s.upper(),38,w-30,800,tr=0),800,"#FFFFFF" if p>.5 else "#98A2A6",al="m",tr=0)
    if at and c["nota"]:cv2.fillPoly(cv,[np.array([(x-16,640+o),(x+16,640+o),(x,616+o)],np.int32)],hexa(E["ac"]),cv2.LINE_AA);L=larg(c["nota"].upper(),38,800,tr=0);esc(cv,c["nota"].upper(),cl(x,L/2+40,W-40-L/2),690+o,38,800,E["ac"],al="m",tr=0,a=P(t,a+.25,.12))
def p_acesso(cv,c,t):
  E=TEMA[EST];o=meio(c);s=c["titulo"].upper();F=cabe(s,68,W-330,850,tr=0);L=larg(s,F,850,tr=0);w=L+190;p=P(t,0,.08);por(cv,caixa(int(w),170,28,E["card"],14),W/2,240+o,1,1);x=W/2-w/2+80;y=250+o;q=np.linspace(math.pi,2*math.pi,20);linha(cv,[(x+24*math.cos(u),y-22+30*math.sin(u)) for u in q],E["ac"],9);por(cv,caixa(76,60,10,E["ac"]),x,y+8);cv2.circle(cv,(int(x),int(y+6)),7,hexa(E["card"]),-1,cv2.LINE_AA);esc(cv,s,W/2-w/2+145,240+o+F*.36,F,850,"#FFFFFF",tr=0);esc(cv,(c["sub"] or "").upper(),W/2,410+o,38,750,E["fraco"],al="m",tr=0,a=P(t,.4,.12));I=[i if isinstance(i,dict) else dict(texto=i) for i in c["itens"] or []];D=[larg(i["texto"].upper(),42,800,tr=0)+54 for i in I];X=W/2-(sum(D)+20*(len(D)-1))/2
  for i,d in zip(I,D):a=c.em(i.get("em"),.7+.35*I.index(i));k=P(t,a,.1);c.som(a,"clique");por(cv,caixa(int(d),84,14,E["card"]),X+d/2,530+o,1,k);esc(cv,i["texto"].upper(),X+d/2,545+o,42,800,"#FFFFFF",al="m",tr=0,a=k);X+=d+20
  if c["estado"]:e=c["estado"];a=c.em(e.get("em"),c.dur*.75);k=mola(P(t,a,.25));c.som(a,"pop");L=larg(e["texto"].upper(),48,850,tr=0)+70;por(cv,caixa(int(L),96,14,E["ac"]),W/2,690+o,k,min(1,k));esc(cv,e["texto"].upper(),W/2,707+o,48,850,"#FFFFFF",al="m",tr=0,a=min(1,k))
def p_cta(cv,c,t):
  E=TEMA[EST];y=720 if c.lay!="dividido" else 480;p=mola(P(t,0,.3));por(cv,caixa(1000,560,34,E["card"],26),W/2,y,p);a=c.em(c["em"],.25);q=mola(P(t,a,.3));c.som(a,"grave")
  if p<.8:return
  esc(cv,(c["acao"] or "Comenta").upper(),W/2,y-105,80,850,"#FFFFFF",al="m",tr=0);s=c["palavra"].upper();F=cabe(s,200,780,900,tr=0);L=larg(s,F,900,tr=0);z=q*(1+.02*math.sin(t*5));por(cv,caixa(int(L+110),int(F*1.18),34,E["ac"]),W/2,y+60,z);im,_,b=tx(s,F,900,"#FFFFFF",tr=0);por(cv,im,W/2,y+60+(im.shape[0]/2-b+F*.36)*z,z);esc(cv,c["sub"] or "",W/2,y+235,38,650,"#FFFFFF",al="m",tr=0,a=P(t,a+.4,.15))
COMP=dict(vitrine=dict(marcas=v_marcas,ranking=v_ranking,barras=v_barras,numero=v_numero,lista=v_lista,placar=v_placar,midia=v_midia,janela=v_janela,pergunta=v_pergunta),
 dossie=dict(frase=d_frase,tarjas=d_tarjas,numero=d_numero,multidao=d_multidao,documento=d_documento,decifrar=d_decifrar,fila=d_fila),
 soft=dict(carrossel=s_carrossel,linha=s_linha,alternar=s_alternar,lista=s_lista,cartao=s_cartao,comentar=s_comentar,icones=s_icones,titulo=vazio),
 painel=dict(midia=p_midia,valor=p_valor,escala=p_escala,acesso=p_acesso,cta=p_cta))
# ---------- legendas ----------
def leg_vitrine(cv,c,t):
  T=c.ini+t;y=1500;claro=c.lay!="arte" or c["tipo"]=="numero" or c["fundo"]
  for i,g in enumerate(GR):
    a=g[0][1]-.06;b=min(GR[i+1][0][1]-.14 if i+1<len(GR) else 1e9,g[-1][2]+.7)
    if not a<=T<b+.09:continue
    p=sai(P(T,a,.16));q=P(T,b,.09);s=54;esp=s*.24;L=[larg(w[0],s,680,tr=-.025) for w in g];k=min(1,960/(sum(L)+esp*(len(g)-1)));s=int(s*k);L=[larg(w[0],s,680,tr=-.025) for w in g];X=W/2-(sum(L)+esp*(len(g)-1))/2
    if claro and c.lay!="arte" and i>=0:por(cv,caixa(int(sum(L)+esp*(len(g)-1))+20,40,20,"#000000",0),W/2,y-18,1.,.34*p*(1-q),0,1,60,34)
    for w,l in zip(g,L):
      f=P(T,w[1],.1);A=p*(1-q)
      esc(cv,w[0],X,y,s,680,"#FFFFFF" if claro else "#B4B6BB",tr=-.025,a=A*(.5+.5*f if claro else 1-f),by=(1-p+q)*9)
      if not claro:esc(cv,w[0],X,y,s,680,TEMA[EST]["tx"],tr=-.025,a=A*f,by=(1-p+q)*9)
      X+=l+esp
def leg_painel(cv,c,t):
  T=c.ini+t;E=TEMA[EST];y=dict(dividido=960,arte=1190 if c["tipo"]!="cta" else 1130,rosto=1500)[c.lay];br=c.lay=="rosto";G=ROT.get("gancho")
  if G and T<G.get("dura",3.4):
    ls=G["linhas"];F=min(cabe(re.sub(r"\*","",l).upper(),70,W-150,850,tr=0) for l in ls);h=len(ls)*int(F*1.18)+56;y=dict(dividido=960,arte=1230,rosto=1500)[c.lay];por(cv,caixa(W-76,h,28,E["card"],20),W/2,y)
    for i,l in enumerate(ls):
      ps=[(q.upper(),j%2) for j,q in enumerate(l.split("*")) if q];X=W/2-sum(larg(q,F,850,tr=0) for q,_ in ps)/2
      for q,d in ps:X+=esc(cv,q,X,y-h/2+28+F*.95+i*F*1.18,F,850,E["ac"] if d else "#FFFFFF",tr=0)
    return
  for i,g in enumerate(GR):
    b=min(GR[i+1][0][1] if i+1<len(GR) else 1e9,g[-1][2]+.5)
    if not g[0][1]<=T<b:continue
    s=50;esp=s*.27;w_=[re.sub(r"[.,!?]+$","",w[0]).upper() for w in g];L=[larg(w,s,800,tr=0) for w in w_];tot=sum(L)+esp*(len(g)-1);por(cv,caixa(int(tot)+68,86,16,"#FFFFFF" if br else E["card"],12),W/2,y);X=W/2-tot/2
    for w,l,o in zip(w_,L,g):
      on=T>=o[1];ch=norm(w) in DEST;esc(cv,w,X,y+18,s,800,(E["ac"] if ch else E["card"] if br else "#FFFFFF") if on else ("#8B9296" if br else "#8F979B"),tr=0);X+=l+esp
def leg_dossie(cv,c,t):
  if c.lay=="arte":return
  for i,e in enumerate(c["tarjas"] or []):
    a=c.em(e.get("em"),.3);b=c.em(e["fim"]) if e.get("fim") else c.dur+1
    if a<=t<b:c.som(a,"clique");tarja(cv,e["texto"],W/2,e.get("y",1500+i*140),t-a,e.get("tam",96),e.get("verm",False),"m",c.em(e["risca"])-a if e.get("risca") else None)
  for e in c["tarjas"] or []:c.som(c.em(e.get("em"),.3),"clique")
# ---------- cena, transição, quadro ----------
@lru_cache(6)
def vinheta(cor):
  y,x=np.mgrid[0:H,0:W].astype(np.float32);d=np.hypot((x-W/2)/W,(y-H/2)/H*.9);k=np.clip(1.1-d*.75,.45,1.1)[...,None];r=np.random.default_rng(1).normal(0,1.6,(H,W,1));return np.clip(np.array(hexa(cor))*k+r,0,255).astype(np.uint8)
def desenha(c,t):
  E=TEMA[EST];ti=c["tipo"];T=c.ini+t;cv=np.empty((H,W,3),np.uint8);cv[:]=hexa(E["bg"])
  if EST=="dossie":cv=vinheta(E["escuro"] if ti=="numero" and c.lay=="arte" else E["bg"]).copy()
  if EST=="vitrine" and ti=="numero":cv[:c.alt if c.lay=="dividido" else H]=0
  if c["fundo"]:cv[:]=arte(c["fundo"],W,H,t)*.4
  if c.lay=="rosto":
    if EST=="vitrine":por(cv,caixa(W-54,H-240,48,"#FFFFFF",24),W/2,H/2);cola(cv,rosto(T,W-54,H-240,.36),27,120,48)
    else:cv[:]=rosto(T,W,H,.38,1+.012*t)
  elif c.lay=="dividido":
    if EST=="vitrine":por(cv,caixa(1026,1080,48,"#FFFFFF",24),W/2,1350);cola(cv,rosto(T,1026,1080,.4),27,810,48)
    else:cv[960:]=rosto(T,W,960,.44)
  if ti:
    if ti not in COMP[EST]:raise SystemExit(f"o estilo {EST} não tem o componente '{ti}'. Opções: {', '.join(COMP[EST])}")
    COMP[EST][ti](cv,c,t)
  dict(vitrine=leg_vitrine,dossie=leg_dossie,painel=leg_painel)[EST](cv,c,t);return cv
def retr(s,d):return [float(v) for v in (s or d)]
def quadro_saida(T):
  if EST=="soft":return quadro_soft(T)
  i=max(k for k,c in enumerate(CENAS) if T>=c.ini-1e-6);c=CENAS[i];t=T-c.ini;B=desenha(c,t);tr=c["entrada"] or dict(vitrine="surgir",dossie="obturador",painel="corte")[EST]
  if i==0 or tr=="corte":return B
  c.som(0,dict(obturador="obturador",surgir="sopro").get(tr,"sopro"));A=lambda:desenha(CENAS[i-1],CENAS[i-1].dur-.001)
  if tr=="surgir":
    if t<.16:p=sai(t/.16);return cv2.addWeighted(B,p,A(),1-p,0)
  elif tr=="obturador":
    k=int(t*FPS+1e-3);o=np.array(hexa(TEMA["dossie"]["tx"]),np.uint8)
    if k==0 and CENAS[i-1].lay=="arte":a=A();g=255-a[:H//2].max(2,keepdims=True);a[:H//2]=(o*(.35+.65*g/255.)).astype(np.uint8);return a
    if k<2:B=B.copy();B[H//2:]=o;return B
  elif tr=="crescer":   # elemento de origem cresce até virar a nova cena
    d=.42
    if t<d:
      p=io(t/d);r=retr(c["origem"],(W/2-120,300,W/2+120,540));q=[r[k]+(f-r[k])*p for k,f in enumerate((0,0,W,H))];x0,y0,x1,y1=[int(v) for v in q];a=A()
      if x1-x0>4 and y1-y0>4:cola(a,cobre(B,x1-x0,y1-y0),x0,y0,int(60*(1-p)))
      return a
  elif tr=="encolher":  # a cena anterior inteira encolhe até virar miniatura
    d=.38
    if t<d+.12:
      p=io(cl(t/d));r=retr(c["origem"],(110,400,200,490));q=[f+(r[k]-f)*p for k,f in enumerate((0,0,W,H))];x0,y0,x1,y1=[int(v) for v in q];cola(B,cobre(A(),max(6,x1-x0),max(6,y1-y0)),x0,y0,int(8+18*p),1-P(t,d,.12));return B
  elif tr=="mascara":   # a nova cena aparece dentro do número da anterior, que cresce
    d=.6;ant=CENAS[i-1]
    if t<d:
      if ant["tipo"]!="numero":raise SystemExit(f"cena {i+1}: 'mascara' exige um 'numero' antes")
      s=numero_txt(ant,99);f=cabe(s,480,W-150,800,tr=-.05);im,L,b=tx(s,f,800,"#FFFFFF",tr=-.05);y=ant.alt*.47+f*.36;z=1.02+14*max(0,t/d-.3)**2.2/.7**2.2*1.4;m=np.zeros((H,W,3),np.uint8);por(m,im,W/2+(c["foco"] or 0)*z*L,y+(im.shape[0]/2-b)*z,z);m=m.astype(np.float32)/255
      k=P(t,0,.16);g=P(t,d-.12,.12);m=np.maximum(m,g);return np.clip((B*k+255*(1-k))*m,0,255).astype(np.uint8)
  else:raise SystemExit("entrada desconhecida: "+tr)
  return B
# ---------- som (sintetizado; escolha desta skill) ----------
def efeito(k,sr=48000):
  arq=f"{AQUI}/../sons/{k}.wav"
  if EST=="soft" and os.path.exists(arq):
    with wave.open(arq) as w:return np.frombuffer(w.readframes(w.getnframes()),np.int16)/32768.*NIVEL.get(k,1.)
  r=np.random.default_rng(5);n=lambda d:np.arange(int(d*sr))/sr
  def fil(x,a):return np.diff(x,prepend=0) if a else np.convolve(x,np.ones(24)/24,"same")
  if k=="grave":t=n(.55);return np.sin(2*np.pi*(46*t+30*(1-np.exp(-t*18))/18*3))*np.exp(-t*7)*.8
  if k=="pop":t=n(.12);return np.sin(2*np.pi*(420*t+1500*t*t))*np.exp(-t*38)*.45
  if k=="clique":t=n(.05);return (r.normal(0,1,len(t))*.5+np.sin(2*np.pi*1900*t))*np.exp(-t*130)*.3
  if k=="tique":t=n(.03);return np.sin(2*np.pi*2600*t)*np.exp(-t*170)*.18
  if k=="sopro":t=n(.36);return fil(r.normal(0,1,len(t)),0)*np.sin(np.pi*t/.36)**2*.75
  if k=="obturador":t=n(.13);return fil(r.normal(0,1,len(t)),1)*(np.exp(-t*70)+.8*np.exp(-np.abs(t-.066)*120))*.28
  if k=="risco":t=n(.24);return fil(r.normal(0,1,len(t)),1)*np.sin(np.pi*t/.24)*.16
  if k=="carimbo":t=n(.25);return (np.sin(2*np.pi*85*t)+fil(r.normal(0,1,len(t)),0))*np.exp(-t*24)*.8
  if k=="sobe":t=n(.6);return np.sin(2*np.pi*(240*t+300*t*t))*np.sin(np.pi*t/.6)*.09
  if k=="teclas":
    x=np.zeros(int(.7*sr));c=efeito("clique")*.6
    for a in np.arange(0,.62,.07):i=int((a+r.random()*.02)*sr);x[i:i+len(c)]+=c
    return x
NIVEL=dict(sopro=.85,impacto=1.,clique=.55,toque=.5,tique=.4,pop=.6,teclas=.6,aviso=.5)   # soft: efeitos discretos
def trilha(sai_wav):
  f=f"{DIR}/audio.wav" if os.path.exists(f"{DIR}/audio.wav") else f"{DIR}/a16.wav";sr=48000
  le=lambda *a:np.frombuffer(sp.run(["ffmpeg","-v","error","-i",f,*a,"-ac","1","-ar",str(sr),"-f","f32le","-"],capture_output=True,check=True).stdout,np.float32)
  bruto=le();x=le("-af","highpass=f=75,afftdn=nr=8,acompressor=threshold=-20dB:ratio=2.5")
  # a redução de ruído atrasa a voz; mede o atraso e compensa
  n=min(len(bruto),len(x),20*sr);N=1<<(2*n-1).bit_length();c=np.fft.irfft(np.fft.rfft(x[:n],N)*np.conj(np.fft.rfft(bruto[:n],N)),N);at=int(np.abs(c[:sr//5]).argmax());x=x[at:]
  o=[]
  for a,b in SEG:
    k=x[int(a*sr):int(a*sr)+int(round((b-a)*sr))].copy();q=min(240,len(k)//2);g=np.linspace(0,1,q);k[:q]*=g;k[len(k)-q:]*=g[::-1];o.append(k)
  v=np.concatenate(o);n=int(DUR*sr);v=np.pad(v,(0,max(0,n-len(v))))[:n];m=np.abs(v)>.02;v=v*(.13/max(1e-4,np.sqrt((v[m]**2).mean()) if m.any() else 1));s=np.zeros(n+sr);SONS.clear();SO_SOM.clear()
  for i,c in enumerate(CENAS):quadro_saida(c.ini+c.dur*.5)
  if EST=="soft":   # a legenda também marca sons; varre o vídeo em baixa cadência
    for g in GR:quadro_saida(min(g["b"],DUR-.01)) if g["k"] else None
    SONS.extend(x for x in SO_SOM);SONS.extend((saida_t(e["em"]),e["som"]) for e in ROT.get("sons",[]))
  for t,k in sorted(set((round(t,2),k) for t,k in SONS)):
    if 0<=t<DUR:e=efeito(k);i=int(t*sr);z=s[i:i+len(e)];z+=e[:len(z)]
  h=np.ones(int(.08*sr))/int(.08*sr);env=np.convolve(np.abs(v),h,"same");d=1-.55*np.clip(env/.07,0,1);y=v+s[:n]*d*.32*(ROT.get("efeitos",1.));np.save(sai_wav+".npy",y.astype(np.float32));y=np.tanh(y*1.05)
  with wave.open(sai_wav,"w") as w:w.setnchannels(1);w.setsampwidth(2);w.setframerate(sr);w.writeframes((np.clip(y,-1,1)*32767).astype(np.int16).tobytes())
  os.remove(sai_wav+".npy");return len(SONS)
def carrega(d,est,rot):
  global DIR,EST,ROT,RAIZ,SEG,PAL,PALO,CENAS,GR,DEST,FX,DUR,FONTES
  if est not in TEMA:raise SystemExit("estilo deve ser: "+", ".join(TEMA))
  DIR,EST=d,est;ROT=json.load(open(rot,encoding="utf8"));RAIZ=os.path.dirname(os.path.abspath(rot));FONTES=next((p for p in (f"{d}/models",f"{d}/../models",os.environ.get("ESTILOS_FONTES","")) if p and os.path.exists(f"{p}/InterTight.ttf")),None)
  if not FONTES:raise SystemExit("fontes ausentes: rode modelos.py "+d+"/models")
  TEMA[est].update(ROT.get("cores",{}));C=sorted(ROT["cenas"],key=lambda c:c["ini"]);a,b=C[0]["ini"],C[-1]["fim"]
  SEG=[[max(x,a),min(y,b)] for x,y in ROT.get("trechos") or (json.load(open(f"{d}/seg.json")) if ROT.get("cortar") else [[a,b]]) if y>a and x<b]
  for i in range(len(SEG)-1,0,-1):
    if SEG[i][0]<=SEG[i-1][1]:SEG[i-1][1]=max(SEG[i-1][1],SEG[i][1]);del SEG[i]
  for x,y in zip(C,C[1:]):
    if abs(x["fim"]-y["ini"])>.02:raise SystemExit(f"buraco ou sobreposição entre cenas em {x['fim']} e {y['ini']}")
  PAL=[w for w in json.load(open(f"{d}/words.json",encoding="utf8")) if a-.1<=w[1] and (w[1]+w[2])/2<b];PALO=[(w,saida_t(x),saida_t(y)) for w,x,y in PAL];CENAS=[Cena(c,i) for i,c in enumerate(C)];DUR=round(CENAS[-1].fim*FPS)/FPS;GR=grupos(dict(vitrine=24,painel=21).get(est,24));DEST={norm(x) for q in ROT.get("destaques",[]) for x in q.split()};FX=None
  if est=="soft":global PROPRIOS;PROPRIOS={norm(x) for x in ROT.get("proprios",[])};GR=monta_soft()
  if os.path.exists(f"{d}/track.json"):
    if est=="soft":
      global QX,TAM;q=np.array([max(p[1] for p in f["f"]) if f["f"] else np.nan for f in json.load(open(f"{d}/track.json"))],float);o=~np.isnan(q);v=cv2.VideoCapture(f"{d}/cfr.mp4");TAM=(int(v.get(4)),int(v.get(3)));QX=np.interp(np.arange(len(q)),np.flatnonzero(o),q[o]) if o.any() else None
    X=np.array([np.mean([p[:2] for p in f["f"]],0) if f["f"] else (np.nan,)*2 for f in json.load(open(f"{d}/track.json"))],float);ok=~np.isnan(X[:,0])
    if ok.any():from scipy.ndimage import gaussian_filter1d;FX=np.stack([gaussian_filter1d(np.interp(np.arange(len(X)),np.flatnonzero(ok),X[ok,k]),18) for k in(0,1)],1)
def main():
  m,d,est,rot,out=sys.argv[1:6];carrega(d,est,rot);cv2.setNumThreads(1 if m=="parte" else 0)
  if m=="still":
    T=[float(x) for x in sys.argv[6].split(",")] if len(sys.argv)>6 else [x for c in CENAS for x in (c.ini+c.dur*.5,c.fim-.05)];I=[cv2.resize(quadro_saida(min(t,DUR-.01)),(360,640),interpolation=cv2.INTER_AREA) for t in T];n=min(8,len(I));I+=[np.zeros_like(I[0])]*(-len(I)%n);Image.fromarray(np.vstack([np.hstack(I[k:k+n]) for k in range(0,len(I),n)])).save(out,quality=90);print("tempos",[round(t,2) for t in T])
  elif m=="parte":
    a,b=int(sys.argv[6]),int(sys.argv[7]);p=sp.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-vf","scale=out_color_matrix=bt709:out_range=tv","-c:v","libx264","-preset","fast","-crf","17","-pix_fmt","yuv420p","-colorspace","bt709","-color_primaries","bt709","-color_trc","bt709",out],stdin=sp.PIPE)
    for n in range(a,b):p.stdin.write(quadro_saida(n/FPS).tobytes())
    p.stdin.close();sys.exit(p.wait())
  elif m=="render":
    N=round(DUR*FPS);k=int(sys.argv[6]) if len(sys.argv)>6 else 4;q=[N*i//k for i in range(k+1)];b=os.path.splitext(out)[0];F=[f"{b}.p{i}.mp4" for i in range(k)];J=[sp.Popen([sys.executable,os.path.abspath(__file__),"parte",d,est,rot,f,str(q[i]),str(q[i+1])]) for i,f in enumerate(F)];n=trilha(b+".wav")
    if any([j.wait() for j in J]):raise SystemExit("uma parte falhou")
    open(b+".txt","w",encoding="utf8").write("".join(f"file '{os.path.abspath(f)}'\n".replace("\\","/") for f in F));r=sp.run(["ffmpeg","-hide_banner","-i",b+".wav","-af","ebur128=peak=true","-f","null","-"],capture_output=True,text=True).stderr;I=float(re.findall(r"I:\s+(-?[\d.]+) LUFS",r)[-1])
    sp.run(["ffmpeg","-v","error","-y","-f","concat","-safe","0","-i",b+".txt","-i",b+".wav","-map","0:v","-map","1:a","-c:v","copy","-af",f"volume={-14-I:.2f}dB,alimiter=limit=0.8:level=false","-ar","48000","-c:a","aac","-b:a","192k","-movflags","+faststart",out],check=True);[os.remove(f) for f in F+[b+".txt",b+".wav"]];print("ok",out,N,"quadros,",n,"efeitos")
if __name__=="__main__":main()
