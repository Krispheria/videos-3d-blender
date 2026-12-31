"""Mide un movimiento antes de renderizar: patinazo, hundimiento, rodillas, talón, peso. mide(fn,dur,pie) con fn(t)->(pos(x,y,z), giro, q)"""
import math,numpy as np
from mueve import CUERPO,Andar,Baile,lim
def rz(a,v): c,s=math.cos(a),math.sin(a); return np.array([c*v[0]-s*v[1],s*v[0]+c*v[1],v[2]])
def punto(p,pit,gir,o): y=p[0]*math.cos(pit)-p[1]*math.sin(pit); z=p[0]*math.sin(pit)+p[1]*math.cos(pit); return np.array([o[0]-math.sin(gir)*y,o[1]+math.cos(gir)*y,o[2]+z])
def cadera(c,q,sg):
    x,z=sg*c['cadera'][0],c['cadera'][1]; g,l=q.get('cad',0),q.get('ladcad',0); hx=x*math.cos(l)+z*math.sin(l); hz=-x*math.sin(l)+z*math.cos(l); h=q['hips']; return np.array([h[0]+math.cos(g)*hx,h[1]+math.sin(g)*hx,c['pelvis']+h[2]+hz])
def mide(fn,ini,fin,suelo=0.,c=CUERPO,fps=120):
    T=np.arange(ini,fin,1/fps); r={}; H=[]
    for l,sg in(('L',1),('R',-1)):
        P={n:[] for n in('talon','bola','punta')}; rod=[];falta=[];pit=[]
        for t in T:
            p,g,q=fn(t); o=np.array(q['p'+l],float); f=q.get('f'+l,0); gi=q.get('g'+l,sg*.14+q.get('cad',0)*.5); D=np.linalg.norm(o-cadera(c,q,sg)); lt=c['muslo']+c['espinilla']; falta.append(max(0,D-lt*.998)); D=min(D,lt*.998); rod.append(180-math.degrees(math.acos(max(-1,min(1,(c['muslo']**2+c['espinilla']**2-D*D)/(2*c['muslo']*c['espinilla'])))))); pit.append(math.degrees(f))
            for n in P: ff=(q.get('t'+l,f) if n=='punta' else f); P[n].append(rz(g,punto(c[n],f,gi,o) if n!='punta' else punto(c['bola'],f,gi,o)+punto((c['punta'][0]-c['bola'][0],c['punta'][1]-c['bola'][1]),ff,gi,(0,0,0)))+np.array(p))
            if l=='L': H.append(rz(g,np.array(q['hips']))+np.array(p))
        P={n:np.array(v) for n,v in P.items()}; B=P['bola']; bajo=np.min([P[n][:,2] for n in P],0)-suelo; ap=np.minimum(P['talon'][:,2],B[:,2])-suelo<.0015; d=0;peor=0;tot=[]
        for i in range(1,len(T)):        # patinazo: lo que se mueve en el suelo el punto que apoya, por apoyo
            if ap[i] and ap[i-1]: n='talon' if P['talon'][i,2]<B[i,2]-.004 else 'bola'; d+=np.linalg.norm(P[n][i,:2]-P[n][i-1,:2])
            else:
                if d>0: tot.append(d)
                d=0
        tot.append(d); r[l]=dict(patina_mm=round(1000*max(tot)),hunde_mm=round(-1000*min(0,bajo.min())),rodilla=(round(min(rod)),round(max(rod))),talon=round(max(pit)),puntera=round(min(pit)),pie_alto_cm=round(float(100*(P['bola'][:,2].max()-suelo)),1),no_llega_mm=round(1000*max(falta)),apoyo=round(float(ap.mean()),2))
    ch=9
    for t in T[::3]:          # hueco entre zapatos, tratados como dos barras de 8,5 cm de radio
        p,g,q=fn(t); A=[[punto((y,-.06),q.get('f'+l,0),q.get('g'+l,sg*.14),np.array(q['p'+l],float)) for y in np.linspace(.02,-.21,8)] for l,sg in(('L',1),('R',-1))]; ch=min(ch,min(np.linalg.norm(a-b) for a in A[0] for b in A[1])-.17)
    r['hueco_pies_mm']=round(1000*float(ch)); H=np.array(H); r['cadera_sube_cm']=round(float(100*np.ptp(H[:,2])),1); return r
def fallos(r):
    """lo que se ve mal en pantalla, en palabras. Lista vacía = se puede renderizar"""
    F=[]
    for l,n in(('L','izquierdo'),('R','derecho')):
        p=r[l]
        if p['patina_mm']>21: F.append(f"el pie {n} patina {p['patina_mm']} mm mientras apoya")
        if p['hunde_mm']>4: F.append(f"el pie {n} se hunde {p['hunde_mm']} mm")
        if p['rodilla'][0]>20: F.append(f"la pierna {'izquierda' if l=='L' else 'derecha'} no se estira nunca ({p['rodilla'][0]} grados)")
        if p['pie_alto_cm']<8: F.append(f"el pie {n} casi no se levanta ({p['pie_alto_cm']} cm)")
        if p['no_llega_mm']>3: F.append(f"la pierna no llega al pie {n} ({p['no_llega_mm']} mm)")
    if r['hueco_pies_mm']<0: F.append(f"los zapatos se atraviesan {-r['hueco_pies_mm']} mm")
    return F
if __name__=='__main__':
    import os
    D=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','assets','movimiento'); B=.627; A=Andar(D+'/82_12.bvh')
    C=Baile(D+'/93_03.bvh',ini=.3,fin=3.6,anclas=[(.53,0),(1.16,1),(1.81,2),(2.48,3),(3.17,4),(3.59,4.67)])
    for n,fn,fin in(('andar',lambda t:((0,-A.zancada*t/B,0),0,A.q(t/B)),4*B),('andar bailando',lambda t:((0,-A.zancada*t/B,0),0,A.q(t/B,1.25,1)),4*B),('charlestón',lambda t:C.q(t/B),4.6*B)):
        r=mide(fn,0,fin); print(n,r); print('   ','; '.join(fallos(r)) or 'SIN FALLOS')
