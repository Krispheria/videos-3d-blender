"""Andar y bailar con peso: pasa capturas de movimiento reales (BVH) a un muñeco propio, con los pies clavados.

Solo numpy. Devuelve posturas en el marco del muñeco (mira hacia -Y, su izquierda es +X, Z arriba), listas para la cinemática inversa.
  A = Andar('82_12.bvh', cuerpo, ini, fin)      un ciclo limpio de dos pisadas, en bucle
  q = A.q(f, brio=1, baile=0)                   f en pisadas: cada entero, un pie recibe el peso
  A.zancada                                     metros que avanza el cuerpo por pisada: el cuerpo se mueve con ESTE número, nunca con otro
  C = Baile('93_03.bvh', cuerpo, ini, fin, anclas=[(segundo de la captura, golpe), ...])
  pos, giro, q = C.q(golpe)                     un tramo entero, con desplazamiento y giro propios
"""
import math,re,numpy as np
CUERPO=dict(muslo=.32,espinilla=.30,cadera=(.105,-.04),pelvis=.76,tobillo=.10,bola=(-.14,-.10),talon=(.085,-.10),punta=(-.285,-.09),brazo=.51,hombro=(.205,1.195),ancho=.092,abre=.095)
suave=lambda k:k*k*(3-2*k)
def lim(x,a=0.,b=1.): return max(a,min(b,x))
class Bvh:
    """lee un BVH de CMU (versión cgspeed, 120 imágenes por segundo) y lo deja en metros con Z arriba"""
    def __init__(s,f,unidad=.0254/.45):
        h,m=open(f).read().split('MOTION'); s.n=[];s.par=[];s.off=[];s.ch=[];pila=[];k=-1
        for l in h.splitlines():
            w=l.split()
            if not w: continue
            if w[0] in('ROOT','JOINT','End'): s.n.append(w[1] if w[0]!='End' else s.n[pila[-1]]+'_fin'); s.par.append(pila[-1] if pila else -1); s.off.append([0,0,0]); s.ch.append([]); k=len(s.n)-1
            elif w[0]=='{': pila.append(k)
            elif w[0]=='}': pila.pop()
            elif w[0]=='OFFSET': s.off[k]=[float(x) for x in w[1:4]]
            elif w[0]=='CHANNELS': s.ch[k]=w[2:]
        L=m.strip().splitlines(); s.dt=float(L[1].split()[-1]); D=np.array([[float(x) for x in l.split()] for l in L[2:] if l.strip()]); s.F=len(D); O=np.array(s.off,float)       # L[2] es la pose en T
        R=np.zeros((s.F,len(s.n),3,3)); P=np.zeros((s.F,len(s.n),3)); c=0
        for j in range(len(s.n)):
            r=np.tile(np.eye(3),(s.F,1,1)); p=np.tile(O[j],(s.F,1))
            for q in s.ch[j]:
                v=D[:,c]; c+=1
                if q.endswith('position'): p[:,'XYZ'.index(q[0])]=v
                else: a=np.radians(v); i='XYZ'.index(q[0]); M=np.tile(np.eye(3),(s.F,1,1)); a1,a2=[(1,2),(2,0),(0,1)][i]; M[:,a1,a1]=M[:,a2,a2]=np.cos(a); M[:,a1,a2]=-np.sin(a); M[:,a2,a1]=np.sin(a); r=r@M
            b=s.par[j]
            if b<0: R[:,j]=r; P[:,j]=p
            else: R[:,j]=R[:,b]@r; P[:,j]=P[:,b]+np.einsum('fij,fj->fi',R[:,b],p)
        A=np.array([[1,0,0],[0,0,-1],[0,1,0.]]); P=P@A.T*unidad; s.T,s.P=P[0],P[1:]; s.F-=1; s.i={n:k for k,n in enumerate(s.n)}       # la primera imagen es la pose en T: dice cómo es el esqueleto recto
    def p(s,n): return s.P[:,s.i[n]].copy()
def liso(x,seg,dt):
    """media móvil gaussiana, sin comerse los extremos"""
    n=max(1,int(3*seg/dt)); k=np.exp(-.5*(np.arange(-n,n+1)*dt/seg)**2); k/=k.sum(); y=np.asarray(x,float); u=y.ndim==1; y=y[:,None] if u else y; e=np.pad(y,((n,n),(0,0)),mode='reflect',reflect_type='odd'); r=np.stack([np.convolve(e[:,c],k,'valid') for c in range(e.shape[1])],1); return r[:,0] if u else r
class Lectura:
    """lo que interesa de la captura, medido: cadera, pelvis, hombros, tobillos, giro de los pies, muñecas y apoyos"""
    def __init__(s,f,cuerpo=CUERPO,ini=None,fin=None):
        b=Bvh(f); s.dt=dt=b.dt; a,z=int((ini or 0)/dt),int(fin/dt) if fin else b.F; z=min(z,b.F); s.t0=a*dt; c=cuerpo
        s.pierna=float(np.median(np.linalg.norm(b.p('LeftUpLeg')-b.p('LeftLeg'),axis=1)+np.linalg.norm(b.p('LeftLeg')-b.p('LeftFoot'),axis=1))); s.k=k=(c['muslo']+c['espinilla'])/s.pierna
        br=float(np.median(np.linalg.norm(b.p('LeftArm')-b.p('LeftForeArm'),axis=1)+np.linalg.norm(b.p('LeftForeArm')-b.p('LeftHand'),axis=1))); s.kb=c['brazo']/br
        g=lambda n:liso(b.p(n)[a:z],.012,dt); hl,hr=g('LeftUpLeg'),g('RightUpLeg'); s.cad=(hl+hr)/2; d=hl-hr; s.giro=np.unwrap(np.arctan2(d[:,1],d[:,0])); s.ladea=np.arctan2(d[:,2],np.hypot(d[:,0],d[:,1]))
        sl,sr=g('LeftArm'),g('RightArm'); d=sl-sr; s.giroh=np.unwrap(np.arctan2(d[:,1],d[:,0])); s.giroh+=2*np.pi*np.round((s.giro.mean()-s.giroh.mean())/2/np.pi); s.ladeah=np.arctan2(d[:,2],np.hypot(d[:,0],d[:,1])); s.tronco=(sl+sr)/2-s.cad; T=lambda n:b.T[b.i[n]]; w=(T('LeftArm')+T('RightArm'))/2-(T('LeftUpLeg')+T('RightUpLeg'))/2; e=T('LeftArm')-T('RightArm'); g0=math.atan2(e[1],e[0]); s.recto=math.atan2(w[0]*math.sin(g0)-w[1]*math.cos(g0),w[2])
        s.hom={'L':sl,'R':sr}; s.mun={'L':g('LeftHand'),'R':g('RightHand')}; s.codo={'L':g('LeftForeArm'),'R':g('RightForeArm')}; s.cabeza=g('Head_fin' if 'Head_fin' in b.i else 'Head')-g('Neck1')
        s.tob={'L':g('LeftFoot'),'R':g('RightFoot')}; s.dedo={'L':g('LeftToeBase'),'R':g('RightToeBase')}; s.suelo=min(np.percentile(s.dedo[l][:,2],3) for l in 'LR'); s.pit={};s.gpie={};s.apoyo={}
        for l in 'LR':
            v=s.dedo[l]-s.tob[l]; p=-np.arctan2(v[:,2],np.hypot(v[:,0],v[:,1])); s.gpie[l]=np.unwrap(np.arctan2(v[:,1],v[:,0])+np.pi/2); s.gpie[l]+=2*np.pi*np.round((s.giro.mean()-s.gpie[l].mean())/2/np.pi)
            vel=np.linalg.norm(np.gradient(s.dedo[l],dt,axis=0),axis=1); q=(liso(vel,.015,dt)<.42)&(s.dedo[l][:,2]<s.suelo+.055)
            I=[]; e=np.flatnonzero(np.diff(np.r_[0,q.astype(int),0]))
            for x,y in zip(e[::2],e[1::2]):
                if I and x-I[-1][1]<.05/dt: I[-1][1]=y
                else: I.append([x,y])
            va=liso(np.linalg.norm(np.gradient(s.tob[l],dt,axis=0),axis=1),.01,dt); vd=liso(vel,.01,dt); I=[I_ for I_ in I if I_[1]-I_[0]>=.07/dt]
            for w,I_ in enumerate(I):          # del golpe de talón a que se despega la punta
                x,y=I_; z0=np.median(s.tob[l][x:y,2]); a_=I[w-1][1]+2 if w else 0; b_=I[w+1][0]-2 if w+1<len(I) else len(q)-1
                while x>a_ and va[x-1]<.75 and s.tob[l][x-1,2]<z0+.03 and I_[0]-x<.16/dt: x-=1
                while y<b_ and vd[y]<.75 and y-I_[1]<.06/dt: y+=1
                I_[:]=[x,y]
            s.apoyo[l]=[(int(x),int(y)) for x,y in I]
            pl=np.concatenate([p[int(x+(y-x)*.25):int(x+(y-x)*.6)+1] for x,y in s.apoyo[l]]) if s.apoyo[l] else p; s.pit[l]=p-np.median(pl)      # 0 = planta apoyada; + = talón arriba; - = punta arriba
        s.n=len(s.cad)
def ancla(c,pit,gir,xy):
    """tobillo cuando la suela pivota sobre la bola (talón arriba) o sobre el talón (punta arriba). xy = sitio de la bola en el suelo"""
    p=c['bola'] if pit>=0 else c['talon']; ca,sa=math.cos(pit),math.sin(pit); y=p[0]*ca-p[1]*sa; z=p[0]*sa+p[1]*ca; dy=-y; dz=-z       # del pivote al tobillo
    b=(p[0]-c['bola'][0])+dy; return np.array([xy[0]-math.sin(gir)*b,xy[1]+math.cos(gir)*b,c['tobillo']+(dz+p[1])])
def bola_de(c,tob,pit,gir):
    y=c['bola'][0]*math.cos(pit)-c['bola'][1]*math.sin(pit); return np.array([tob[0]-math.sin(gir)*y,tob[1]+math.cos(gir)*y])
def minimo(c,tz,pit):
    """altura del punto más bajo de la suela"""
    return tz+min(p[0]*math.sin(pit)+p[1]*math.cos(pit) for p in(c['talon'],c['bola']))
def alcance(c,h,Rg,Rl,tob,tope=.996):
    """altura máxima de la cadera para que las piernas lleguen (Kovar: se mueve la raíz, no se estira el pie)"""
    L=(c['muslo']+c['espinilla'])*tope; zs=[]
    for l,sg in(('L',1),('R',-1)):
        x,z=sg*c['cadera'][0],c['cadera'][1]; hx=x*math.cos(Rl)+z*math.sin(Rl); hz=-x*math.sin(Rl)+z*math.cos(Rl); o=(h[0]+math.cos(Rg)*hx,h[1]+math.sin(Rg)*hx); d2=L*L-(o[0]-tob[l][0])**2-(o[1]-tob[l][1])**2; zs.append(tob[l][2]+math.sqrt(max(1e-4,d2))-hz-c['pelvis'])
    return zs
def blando(a,b,e=.012):
    """mínimo de dos alturas sin esquina"""
    return -e*math.log(math.exp(-a/e)+math.exp(-b/e)) if abs(a-b)<20*e else min(a,b)
def pies_clavados(L,c,k,O,G,avisa=None):
    """trayectoria de los dos tobillos: exacta en los apoyos (el punto de apoyo no se mueve) y la captura, con el error repartido, en el aire"""
    T={};PI_={};GI={}
    for l in 'LR':
        t=np.c_[(L.tob[l][:,:2]-O)*k,0*L.tob[l][:,2]]; cs,sn=math.cos(-G),math.sin(-G); t[:,:2]=t[:,:2]@np.array([[cs,sn],[-sn,cs]]); t[:,2]=(L.tob[l][:,2]-np.median([L.tob[l][int(x+(y-x)*.4),2] for x,y in L.apoyo[l]]))*k+c['tobillo']; pit=np.clip(L.pit[l],-.45,1.0); gi=L.gpie[l]-G; r=t.copy(); fijo=np.zeros(L.n,bool); E=[]
        for x,y in L.apoyo[l]:
            m=slice(int(x+(y-x)*.25),max(int(x+(y-x)*.25)+1,int(x+(y-x)*.65))); g=float(np.median(gi[m])); xy=np.median([bola_de(c,t[i],pit[i],gi[i]) for i in range(m.start,m.stop)],0)
            for i in range(x,y): gi[i]=g; r[i]=ancla(c,pit[i],g,xy)
            fijo[x:y]=True; E.append((x,y))
        gg=L.gpie[l]-G; B=[(0,0)]+E+[(L.n,L.n)]
        for (a0,a1),(b0,b1) in zip(B,B[1:]):          # en el aire
            if b0<=a1: continue
            ea=r[a1-1]-t[a1-1] if a1>0 else (r[b0]-t[b0] if b0<L.n else 0); eb=r[b0]-t[b0] if b0<L.n else ea; ga=gi[a1-1]-gg[a1-1] if a1>0 else (gi[b0]-gg[b0] if b0<L.n else 0); gb=gi[b0]-gg[b0] if b0<L.n else ga
            for i in range(a1,b0):
                q=suave((i-a1+1)/(b0-a1+1)); r[i]=t[i]+ea*(1-q)+eb*q; gi[i]=gg[i]+ga*(1-q)+gb*q; u=(i-a1+1)/(b0-a1+1); f=.016*math.sin(math.pi*u)**.45-minimo(c,r[i][2],pit[i])
                if f>0: r[i][2]+=f
        r[:,0]+=(1 if l=='L' else -1)*c['abre']; T[l],PI_[l],GI[l]=r,pit,gi
    return T,PI_,GI
def _tabla(L,c,k,O,G,T,PI_,GI):
    """todo lo demás en el marco del muñeco: una fila por imagen"""
    R=np.array([[math.cos(G),math.sin(G)],[-math.sin(G),math.cos(G)]]); xy=lambda v:v[:,:2]@R.T; h=np.c_[xy(L.cad-np.r_[O,0])*k,(L.cad[:,2]-L.suelo)*k]; C={}
    C['h']=h; C['pg']=L.giro-G; C['pl']=-L.ladea; C['tg']=L.giroh-G; C['tl']=-L.ladeah; tr=np.c_[xy(L.tronco),L.tronco[:,2]]; C['ti']=np.arctan2(-tr[:,1]*np.cos(L.giroh-G)+tr[:,0]*np.sin(L.giroh-G),tr[:,2])-L.recto
    for l in 'LR': m=np.c_[xy(L.mun[l]-L.hom[l]),(L.mun[l]-L.hom[l])[:,2]]*L.kb; co=np.c_[xy(L.codo[l]-(L.hom[l]+L.mun[l])/2),(L.codo[l]-(L.hom[l]+L.mun[l])/2)[:,2]]; C['m'+l]=m; C['c'+l]=co; C['p'+l]=T[l]; C['f'+l]=PI_[l]; C['g'+l]=GI[l]
    return C
def _postura(c,v,z,dx=0.,pl=0.,pg=0.,tl=0.,tg=0.,ti=0.,cab=(0,0,0),brio=1.):
    """de fila a postura q. La altura de la cadera sale de lo que alcanzan las piernas"""
    h=v['h']; Rg,Rl=v['pg']+pg,v['pl']+pl; tob={l:v['p'+l] for l in 'LR'}; H=(h[0]+dx,h[1]); a,b=alcance(c,H,Rg,Rl,tob); z=blando(blando(a,b),z); q=dict(hips=(H[0],H[1],z),cad=Rg,ladcad=Rl)
    G,Lt,I=v['tg']+tg,v['tl']+tl,v['ti']+ti; q['tor']=(G,I,Lt); q['cab']=(-.55*G+cab[0],-.6*I+cab[1],-.5*Lt+cab[2])
    for l,sg in(('L',1),('R',-1)):
        q['p'+l]=tuple(tob[l]); f=float(v['f'+l]); q['f'+l]=f; zb=tob[l][2]+c['bola'][0]*math.sin(f)+c['bola'][1]*math.cos(f); q['t'+l]=min(min(0,f)+max(0,f)*v['aire'+l],math.asin(lim((zb-.004)/(c['bola'][0]-c['punta'][0]),0,1)) if f>=0 else 9); q['g'+l]=float(v['g'+l])          # los dedos nunca entran en el suelo; el giro del pie no sigue a la cadera
        ho=np.array([H[0]+sg*c['hombro'][0]*math.cos(G)*math.cos(Lt),H[1]+sg*c['hombro'][0]*math.sin(G)-math.sin(I)*(c['hombro'][1]-c['pelvis']),z+c['hombro'][1]-sg*c['hombro'][0]*math.sin(Lt)]); q['m'+l]=tuple(ho+v['m'+l]*(1,1,1)); q['pol'+l]=tuple(v['c'+l]+np.array([sg*.02,.02,0]))
    return q
def _fila(C,i,f):
    j=min(i+1,len(C['h'])-1); return {n:C[n][i]*(1-f)+C[n][j]*f for n in C}
def _aire(L,l,n):
    """0 con la suela en el suelo (los dedos se quedan planos al despegar el talón), 1 en el aire"""
    a=np.ones(n)
    for x,y in L.apoyo[l]: a[x:y]=0
    return liso(a,.02,L.dt).clip(0,1)
class Baile:
    """un tramo de captura entero, encajado en los golpes de la canción"""
    def __init__(s,f,cuerpo=CUERPO,ini=None,fin=None,anclas=None,altura=0.,escala=1.):
        s.c=c=cuerpo; s.L=L=Lectura(f,c,ini,fin); k=L.k*escala; G=float(np.median(L.giro[:max(2,int(.2/L.dt))])); O=L.cad[0,:2].copy(); T,P,Gp=pies_clavados(L,c,k,O,G); s.C=C=_tabla(L,c,k,O,G,T,P,Gp)
        for l in 'LR': C['aire'+l]=_aire(L,l,L.n)
        z=C['h'][:,2]; e=[max(alcance(c,C['h'][i],C['pg'][i],C['pl'][i],{l:T[l][i] for l in 'LR'})[0 if C['aireL'][i]<=C['aireR'][i] else 1],-.3) for i in range(L.n)]; ap=np.minimum(C['aireL'],C['aireR'])<.5; s.z=z-np.percentile((z-np.array(e))[ap],70)+altura; s.z=liso(s.z,.02,L.dt)
        s.an=sorted(anclas) if anclas else [(L.t0,0.),(L.t0+(L.n-1)*L.dt,(L.n-1)*L.dt/.627)]; s.ini,s.fin=s.an[0][1],s.an[-1][1]
        from numpy import interp; s.tt=lambda g:float(interp(g,[a[1] for a in s.an],[a[0] for a in s.an]))
    def fila(s,g): x=lim((s.tt(g)-s.L.t0)/s.L.dt,0,s.L.n-1.001); i=int(x); v=_fila(s.C,i,x-i); return v,s.z[i]*(1-x+i)+s.z[i+1]*(x-i)
    def q(s,g,**k): v,z=s.fila(g); return (0,0,0),0.,_postura(s.c,v,z,**k)
class Andar:
    """un ciclo de dos pisadas en bucle. Fase 0 = el pie izquierdo recibe el peso"""
    N=240
    def __init__(s,f,cuerpo=CUERPO,ini=None,fin=None,zancada=None,ciclo=0):
        s.c=c=cuerpo; L=Lectura(f,c,ini,fin); s.L=L; l0=[x for x,y in L.apoyo['L'] if x>2]; A,B=l0[ciclo],l0[ciclo+1]; M=[x for x,y in L.apoyo['R'] if A<x<B][0]; fw=L.cad[B,:2]-L.cad[A,:2]; av=float(np.linalg.norm(fw)); G=math.atan2(fw[1],fw[0])+math.pi/2; k=L.k; s.zancada=zancada or av*k/2; O=L.cad[A,:2]; N=s.N
        R=np.array([[math.cos(G),math.sin(G)],[-math.sin(G),math.cos(G)]]); t=np.interp(np.arange(N)/N,[0,.5,1],[A,M,B]); u=np.arange(N)/N; cog=lambda x:np.stack([np.interp(t,np.arange(L.n),x[:,j]) for j in range(x.shape[1])],1) if x.ndim==2 else np.interp(t,np.arange(L.n),x); lazo=lambda y,fin:y-(np.multiply.outer(u-.5,fin-y[0]) if y.ndim==2 else (u-.5)*(fin-y[0])); val=lambda x:lazo(cog(x),x[B]); s.av=av
        def loc(x):
            y=np.c_[(x[:,:2]-O)@R.T,x[:,2]]; z=cog(y); z[:,1]+=av*u; e=y[B]+[0,av,0]; return lazo(z,e)
        h=loc(L.cad)*k; ce=h[:,:2].mean(0); h[:,:2]-=ce; s.hz=h[:,2]-h[:,2].mean(); C={'h':h,'pg':val(L.giro)-G,'pl':-val(L.ladea),'tg':val(L.giroh)-G,'tl':-val(L.ladeah)}; 
        for n in('pg','pl','tg','tl'): C[n]=C[n]-C[n].mean()
        tr=L.tronco; C['ti']=val(np.arctan2(-(tr[:,:2]@R.T)[:,1],tr[:,2]))-L.recto; s.paso={}; a0=.5*s.zancada*2; hc=(L.cad[:,:2]-O)@R.T; ho=np.array([np.mean((cog(np.c_[hc,hc])[:,0])),0])
        for l,sg,fc in(('L',1,0.),('R',-1,.5)):
            x,y=[(x,y) for x,y in L.apoyo[l] if x==(A if l=='L' else M)][0]; d=(y-x)/(B-A); s.paso[l]=d; pit=np.clip(val(L.pit[l]),-.4,.95); gi=float(np.median(L.gpie[l][x:y])-G); gi=sg*lim(abs(gi),.06,.22); tb=loc(L.tob[l])*k; tb[:,:2]-=ce; tb[:,2]+=c['tobillo']-np.median(tb[[(int((fc+d*q)*N))%N for q in(.3,.4,.5)],2]); D=2*s.zancada
            i_m=[int((fc+d*q)*N)%N for q in(.3,.4,.5)]; b=np.mean([bola_de(c,tb[i],pit[i],gi)-[0,av*k*((i/N-fc)%1)] for i in i_m],0); b[1]*=D/(av*k); r=np.zeros((N,3)); E=int(round(d*N)); j0=int(round(fc*N))
            for m in range(E+1): i=(j0+m)%N; r[i]=ancla(c,pit[i],gi,(b[0],b[1]+D*m/N))
            i1,i2=(j0+E)%N,j0; ea=r[i1]-tb[i1]; eb=r[i2]-tb[i2]
            for m in range(E+1,N):
                i=(j0+m)%N; w=(m-E)/(N-E); r[i]=tb[i]+ea*(1-suave(w))+eb*suave(w); f=.020*math.sin(math.pi*w)**.45-minimo(c,r[i][2],pit[i]); r[i][2]+=max(0,f)
            C['p'+l]=r; C['v'+l]=np.array([math.sin(math.pi*lim((((i-j0)%N)-E)/(N-E)))**1.5 if (i-j0)%N>E else 0. for i in range(N)]); C['f'+l]=pit; C['g'+l]=np.full(N,gi); ai=np.array([0. if ((i-j0)%N)<=E else 1. for i in range(N)]); kk=np.exp(-.5*(np.arange(-12,13)/4.)**2); kk/=kk.sum(); C['aire'+l]=np.convolve(np.r_[ai[-12:],ai,ai[:12]],kk,'valid')
            m=np.c_[(L.mun[l]-L.hom[l])[:,:2]@R.T,(L.mun[l]-L.hom[l])[:,2]]*L.kb; C['m'+l]=val(m); co=L.codo[l]-(L.hom[l]+L.mun[l])/2; C['c'+l]=val(np.c_[co[:,:2]@R.T,co[:,2]])
        me=(C['pL'][:,0].mean()+C['pR'][:,0].mean())/2
        for l,sg in(('L',1),('R',-1)):          # los zapatos no se cruzan: cada pie apoya, como poco, a media anchura del suyo
            C['p'+l][:,0]-=me; ap=C['aire'+l]<.5; C['p'+l][:,0]+=sg*max(0,c['ancho']-sg*float(np.median(C['p'+l][ap,0])))
        lleg=lambda dy:np.mean([min(alcance(c,(C['h'][i][0],C['h'][i][1]+dy),C['pg'][i],C['pl'][i],{l:C['p'+l][i] for l in 'LR'})) for i in range(0,N,4) if C['aireL'][i]<.5 and C['aireR'][i]<.5]); dy=max(np.linspace(-.08,.08,33),key=lleg); C['h'][:,1]+=dy          # la cadera, entre los dos pies cuando ambos apoyan: así ninguna pierna obliga a la otra a doblarse
        s.C={n:np.concatenate([v,v[:1]]) for n,v in C.items()}; s.hz=np.r_[s.hz,s.hz[0]]
        ap=[alcance(c,C['h'][i],C['pg'][i],C['pl'][i],{l:C['p'+l][i] for l in 'LR'}) for i in range(N)]; ma=np.array([min([a for a,l in zip(p,'LR') if C['aire'+l][i]<.5] or [min(p)]) for i,p in enumerate(ap)]); s.z0=float(np.percentile(ma-s.hz[:N],55)); s.baja=float(((s.hz[:N].argmin()/N)*2)%1)       # cuánto después de pisar llega el punto más bajo, en pisadas
    def fila(s,f): x=((f/2)%1)*s.N; i=int(x); return _fila(s.C,i,x-i),s.hz[i]*(1-x+i)+s.hz[i+1]*(x-i)
    def q(s,f,brio=1.,baile=0.,peso=1.,alza=.02,**k):
        """brio: brazos y hombros. peso: sube y baja. alza: metros de más que se levanta el pie en el aire. baile: cadera, hombros y cabeza a compás, cada parte un poco más tarde que la anterior"""
        v,z=s.fila(f); v=dict(v); b=baile; v['pL']=v['pL']+np.array([0,0,(alza+.045*b)*v['vL']]); v['pR']=v['pR']+np.array([0,0,(alza+.045*b)*v['vR']]); la=lambda r:math.sin(math.pi*(f-r)); go=lambda r:(.5+.5*math.cos(2*math.pi*(f-r)))**2         # la: +1 a mitad del apoyo izquierdo
        for l in 'LR': m=v['m'+l]; v['m'+l]=np.array([m[0],m[1]*brio,m[2]+.05*(brio-1)*abs(m[1])/.2])
        d=dict(dx=.080*b*la(.04),pl=-.20*b*la(.02),pg=.12*b*math.cos(math.pi*(f-.05)),tl=.19*b*la(.12),tg=(brio-1)*v['tg']-.20*b*math.cos(math.pi*(f-.12)),ti=.08*b*go(.14),cab=(0,.14*b*go(.22),-.16*b*la(.28)))
        for n in k: d[n]=d[n]+k[n] if n!='cab' else tuple(x+y for x,y in zip(d[n],k[n]))
        return _postura(s.c,v,s.z0+z*peso-.055*b*go(.08),**d)
