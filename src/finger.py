import os, sys, json, re
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from fractions import Fraction as Fr
from arrange import (parse, V, NAMES, beat_info, segments, slices, hist, seg_scores, viterbi, NOTE, D)

OPEN=[40,45,50,55,59,64]
STRC=[3.0,2.0,0.9,0.25,0.0,0.0]
MAJ=[0,2,4,5,7,9,11]; MIN=[0,2,3,5,7,8,10]

def fret_cost(f): return 0.08*f if f<=4 else 0.32+0.7*(f-4)

def cands_for(p):
    q=p
    for _ in range(3):
        c=[(s,q-OPEN[s]) for s in range(6) if 0<=q-OPEN[s]<=7]
        if c: return q,c
        q+= -12 if q>OPEN[5]+7 else 12
    return p,[(5,max(0,min(7,p-OPEN[5])))]

def place_melody(pitches):
    """viterbi sobre posições (corda, casa); devolve custo médio e posições"""
    C=[];fixed=[]
    for p in pitches:
        q,c=cands_for(p); fixed.append(q); C.append(c)
    n=len(C)
    if n==0: return 0,[],[]
    best=[{c:STRC[c[0]]+fret_cost(c[1]) for c in C[0]}]; bp=[{}]
    for i in range(1,n):
        cur={};b={}
        for c in C[i]:
            opts=[]
            for pc,v in best[-1].items():
                tr=0.03*abs(c[0]-pc[0])+(0.06*abs(c[1]-pc[1]) if c[1]>0 and pc[1]>0 else 0)
                opts.append((v+tr,pc))
            v,pc=min(opts); cur[c]=v+STRC[c[0]]+fret_cost(c[1]); b[c]=pc
        best.append(cur); bp.append(b)
    last=min(best[-1],key=best[-1].get); tot=best[-1][last]; path=[last]
    for i in range(n-1,0,-1): path.append(bp[i][path[-1]])
    path=path[::-1]
    pen=sum(1 for p,q in zip(pitches,fixed) if p!=q)
    return (tot/n+0.5*pen/n), path, fixed

def bass_pos(pc):
    best=None
    for s in (0,1,2):
        for f in range(0,5):
            if (OPEN[s]+f)%12==pc:
                key=(f,s)   # prefere casa baixa; empate corda mais grave
                p=OPEN[s]+f
                if best is None or key<best[0]: best=(key,(s,f,p))
    return best[1] if best else None

def bass_any(pitch_pc, near):
    """posição de baixo para um pc, oitava mais próxima de `near`"""
    opts=[]
    for s in (0,1,2):
        for f in range(0,5):
            p=OPEN[s]+f
            if p%12==pitch_pc: opts.append((abs(p-near),f,s,f,p))
    if not opts: return None
    o=min(opts); return (o[2],o[3],o[4])

def mains_for(L,pulse):
    L=Fr(L)
    if pulse==Fr(3,2): return [Fr(3,2)*i for i in range(int(L/Fr(3,2)))]
    if L==4: return [Fr(0),Fr(2)]
    if L==2: return [Fr(0)]
    if L==3: return [Fr(0)]
    if L==6: return [Fr(0),Fr(3)] if pulse==1 else [Fr(0),Fr(2),Fr(4)]
    if L==9: return [Fr(0),Fr(3),Fr(6)]
    return [Fr(0)]

def finger_assign(notes):
    """notes: lista ordenada por t de dicts t,s,f,hold. Preenche 'g' (dedo 0-4) e 'h' (fim da pressão)."""
    slots=[None]*4
    for n in notes:
        t=n['t']
        for i in range(4):
            if slots[i] and (slots[i][0]<=t or slots[i][1]==n['s']): slots[i]=None
        if n['f']==0: n['g']=0; n['h']=t+n['hold']; continue
        pref=min(max(n['f'],1),4); order=[pref]
        for d in (1,-1,2,-2,3,-3):
            if 1<=pref+d<=4: order.append(pref+d)
        g=None
        for c in order:
            if slots[c-1] is None: g=c; break
        if g is None:
            g=min(range(1,5),key=lambda c:slots[c-1][0])
        n['g']=g; n['h']=t+n['hold']; slots[g-1]=(n['h'],n['s'])
    return notes


def feas(g,pos,pose):
    """alcance da mão: dedos em ordem (indicador<=médio<=...) e sem esticar além da distância natural entre dedos."""
    fg=pos[1]
    if fg==0: return True
    for h in range(1,5):
        if h==g or not pose[h] or pose[h][1]==0 or pose[h][0]==pos[0]: continue
        d=(pose[h][1]-fg) if h>g else (fg-pose[h][1])
        if d<0 or d>abs(h-g): return False
        if d==0 and ((h>g and pose[h][0]<pos[0]) or (h<g and pose[h][0]>pos[0])): return False
    return True

def simulate_poses(allv, spans):
    """Mão ancorada no formato do acorde; desfaz o formato quando o alcance humano não permite e volta depois."""
    ps=[]; st={'last':None,'lt':-1.0}
    def emit(t,pose):
        enc=tuple(-1 if pose[g] is None else pose[g][0]*8+pose[g][1] for g in range(1,5))
        if enc!=st['last']:
            t=max(float(t),st['lt']); ps.append((t,enc)); st['last']=enc; st['lt']=t
    stats={'borrow':0,'notes':0,'broken':0,'rootmoved':0}
    for (a,e,cname) in spans:
        a=float(a); e=float(e)
        fr=V[cname][2]; fi=V[cname][3]
        anchors={}
        for s_ in range(6):
            if fi[s_]>0 and fr[s_]>0: anchors[fi[s_]]=(s_,fr[s_])
        ns=[n for n in allv if a<=float(n['t'])<e]
        root_pos=None
        bn=[n for n in ns if n['role']==1]
        if bn and (bn[0]['s'],bn[0]['f']) in anchors.values(): root_pos=(bn[0]['s'],bn[0]['f'])
        pose={g:anchors.get(g) for g in range(1,5)}
        lock={g:-1.0 for g in range(1,5)}
        emit(a,pose)
        def restore(t):
            locked={g:(pose[g] if lock[g]>t else None) for g in range(1,5)}
            tgt=dict(locked)
            # dedo que segura a tônica continua nela
            if root_pos:
                for g in range(1,5):
                    if pose[g]==root_pos and locked[g] is None: tgt[g]=root_pos
            for g in range(1,5):
                if tgt[g] is not None or lock[g]>t: continue
                p=anchors.get(g)
                if p is None: continue
                if root_pos and p==root_pos and root_pos in tgt.values(): continue
                if any(q and q[0]==p[0] and q!=p for q in tgt.values()): continue
                if feas(g,p,tgt): tgt[g]=p
            if tgt!=pose:
                for g in range(1,5): pose[g]=tgt[g]
                emit(t,pose)
        for n in ns:
            t=float(n['t']); s_=n['s']; f_=n['f']
            hold=0.5 if n['role'] in (2,3) else min(max(float(n.get('d',0.5)),0.5),2.0)
            exp=sorted((lock[g],g) for g in range(1,5) if lock[g]>=0 and lock[g]<=t)
            for lt,g in exp:
                lock[g]=-1.0; pose[g]=None; restore(lt)
            restore(t)
            stats['notes']+=1
            if f_==0:
                n['g']=0
                for g in range(1,5):
                    if pose[g] and pose[g][0]==s_:
                        pose[g]=None; lock[g]=t+hold; emit(t,pose)
                continue
            cur=[g for g in range(1,5) if pose[g]==(s_,f_)]
            if cur:
                g=cur[0]; n['g']=g
                if pose[g]!=anchors.get(g) and pose[g]!=root_pos: lock[g]=max(lock[g],t+hold)
                continue
            def choose(allow_root=False,only_feas=True):
                best=None
                tg=min(f_,4)
                fut=[m for m in allv if m['f']==f_ and m['s']!=s_ and t<float(m['t'])<=t+hold+0.01]
                lo=any(m['s']<s_ for m in fut); hi=any(m['s']>s_ for m in fut)
                if lo and not hi: tg=min(4,tg+1)
                elif hi and not lo: tg=max(1,tg-1)
                for g in range(1,5):
                    if lock[g]>t: continue
                    if not allow_root and root_pos and pose[g]==root_pos and pose[g][0]!=s_: continue
                    tmp=dict(pose); tmp[g]=None
                    if only_feas and not feas(g,(s_,f_),tmp): continue
                    cost=0.6*abs(g-tg)
                    home=anchors.get(g)
                    if home is not None and pose[g]==home: cost+= 0.3 if home[0]==s_ else 1.6
                    if pose[g]: cost+=0.1*abs(pose[g][1]-f_)
                    if best is None or cost<best[0]: best=(cost,g)
                return best
            best=choose()
            if best is None:
                # 1) desfaz o formato do acorde (mantém só a tônica)
                for g in range(1,5):
                    if pose[g] and pose[g]!=root_pos and lock[g]<=t: pose[g]=None
                emit(t,pose); stats['broken']+=1
                best=choose()
            if best is None and root_pos:
                # 2) a tônica passa para o indicador e o resto fica livre para o alcance
                rg=[g for g in range(1,5) if pose[g]==root_pos]
                if rg and rg[0]!=1 and lock[1]<=t and pose[1] is None:
                    pose[rg[0]]=None; pose[1]=root_pos; stats['rootmoved']+=1
                    emit(t,pose); best=choose()
            if best is None:
                best=choose(allow_root=True,only_feas=False)
            if best is None:
                g=min(range(1,5),key=lambda x:lock[x])
            else: g=best[1]
            if anchors.get(g) is not None and pose[g]==anchors[g] and anchors[g][0]!=s_: stats['borrow']+=1
            for h_ in range(1,5):
                if h_!=g and pose[h_] and pose[h_][0]==s_ and pose[h_][1]>f_:
                    pose[h_]=None; lock[h_]=t+hold
            pose[g]=(s_,f_); lock[g]=t+hold; n['g']=g
            emit(t,pose)
    return ps,stats

def build(path):
    title,meta,parts=parse(path)
    b,bt=meta['beats'],meta['beat_type']; L,pulse=beat_info(b,bt)
    ms=[m for m in parts[0]['measures'] if m['end']>m['start']]
    allnotes=[n for p in parts for n in p['notes']]
    sl=slices(allnotes)
    segs=segments(ms,L)
    if len(segs)>1 and (segs[0][1]-segs[0][0])<min(L,Fr(2)) and (segs[0][1]-segs[0][0])<(segs[1][1]-segs[1][0]):
        segs=[(segs[0][0],segs[1][1])]+segs[2:]
    H=[hist(sl,a,e) for a,e in segs]
    fifths=meta['fifths']; tonic=(fifths*7)%12
    last_on=max(n['start'] for n in allnotes)
    fb=min([n['midi'] for n in allnotes if n['start']<=last_on<n['start']+n['dur']]+[999])%12
    minor=(fb==(tonic+9)%12); ton_pc=(tonic+9)%12 if minor else tonic
    # melodia (soprano)
    p0=parts[0]['notes']; mel=[]
    for t in sorted({n['start'] for n in p0}):
        top=max((n for n in p0 if n['start']==t),key=lambda n:n['midi'])
        if top['tie_stop'] and mel and mel[-1][2]==top['midi'] and mel[-1][0]+mel[-1][1]==t: mel[-1][1]+=top['dur']
        else: mel.append([t,top['dur'],top['midi']])
    best=None
    for k in range(-5,8):
        tname=[nm for nm,(r,iv,_,_,_) in V.items() if (r+k)%12==ton_pc and len(iv)==3 and ((iv[1]==3)==minor)]
        if not tname: continue
        S=[seg_scores(h,hb,k) for h,hb in H]
        tot,pathc=viterbi(S,k,tname)
        fit=tot/len(segs)
        for o in (-12,0):
            pit=[m[2]-k+o for m in mel]
            mc,pos,fixed=place_melody(pit)
            kpen=(0.03*abs(k) if k<0 else 0.025*k+(0.1 if k>5 else 0))
            score=fit-0.55*mc-kpen+(0.05 if tname[0] in ('G','C','D') else 0)
            if best is None or score>best[0]: best=(score,k,o,pathc,pos,fixed,mc,fit)
    score,k,o,pathc,pos,fixed,mc,fit=best
    # spans de acorde (espaço das formas)
    spans=[]
    for (a,e),c in zip(segs,pathc):
        if spans and spans[-1][2]==c and spans[-1][1]==a: spans[-1][1]=e
        else: spans.append([a,e,c])
    def span_at(t):
        for sp in spans:
            if sp[0]<=t<sp[1]: return sp
        return spans[-1]
    shape_ton=(ton_pc-k)%12
    scale=[(shape_ton+x)%12 for x in (MIN if minor else MAJ)]
    # ---- notas ----
    notes=[]
    melnotes=[]
    for (t,d,_),(s,f),p in zip(mel,pos,fixed):
        melnotes.append(dict(t=t,s=s,f=f,p=OPEN[s]+f,d=d,role=0,hold=min(max(float(d),0.5),3.0)))
    mon=[m['t'] for m in melnotes]
    def mel_at(t):
        cur=None
        for m in melnotes:
            if m['t']<=t+Fr(1,1000): cur=m
            else: break
        return cur
    # compassos: tempos fortes e slots
    mains=mains_for(L,pulse)
    bass_times=[]   # (t, spanidx)
    slots=[]
    for m in ms:
        a,e=m['start'],m['end']
        base=e-L
        for mb in mains:
            t=base+mb
            if t>=a: bass_times.append(t)
        x=base
        while x<e:
            if x>=a: slots.append(x)
            x+=Fr(1,2)
    # nota de baixo por tempo forte
    first_bass=bass_times[0] if bass_times else Fr(0)
    bnotes=[]; cur_bass=None
    for t in bass_times:
        sp=span_at(t); root=V[sp[2]][0]
        bp=bass_any(root,45)
        if bp is None: continue
        if bp[1]>0:
            mx=max([m['f'] for m in melnotes if sp[0]<=m['t']<sp[1]]+[0])
            if mx>bp[1]+3:
                iv=V[sp[2]][1]
                for off in (0,iv[2],iv[1]):
                    pc=(root+off)%12
                    o=[x for x in range(4) if OPEN[x]%12==pc]
                    if o: bp=(o[0],0,OPEN[o[0]]); break
        m=mel_at(t)
        # evita colisão de corda com melodia que soa na mesma corda
        if m and m['s']==bp[0] and m['t']<=t: continue
        bnotes.append(dict(t=t,s=bp[0],f=bp[1],p=bp[2],role=1,hold=2.0))
    bn_times={n['t'] for n in bnotes}
    # passagem no baixo antes da troca de tônica
    passing=[]
    for i in range(1,len(spans)):
        tc=spans[i][0]
        prev_root=V[spans[i-1][2]][0]; new_root=V[spans[i][2]][0]
        if prev_root==new_root: continue
        ts=tc-Fr(1,2)
        if ts<=spans[i-1][0] or ts in bn_times: continue
        if any(abs(float(mt-ts))<0.2 for mt in mon): continue
        # nota de aproximação diatônica
        cp=bass_any(prev_root,45); np_=bass_any(new_root,45)
        if not cp or not np_: continue
        up=cp[2]>np_[2]
        # degrau da escala vizinho à nova tônica, vindo do lado da tônica atual
        cand=[]
        for dlt in (1,2):
            pc=(new_root+(dlt if up else -dlt))%12
            if pc in scale: cand.append(pc)
        if not cand: continue
        ap=bass_any(cand[0],np_[2]+(1 if up else -1))
        if not ap or ap[2]==np_[2] or ap[2]==cp[2]: continue
        passing.append(dict(t=ts,s=ap[0],f=ap[1],p=ap[2],role=3,hold=0.5))
    pass_times={n['t'] for n in passing}
    # preenchimento nos contratempos
    fill=[]; counter=0; last_span=None
    for t in slots:
        if t<first_bass or t in bn_times or t in pass_times: continue
        if any(abs(float(mt-t))<0.2 for mt in mon): continue
        sp=span_at(t)
        if sp is not last_span: counter=0; last_span=sp
        name=sp[2]; root,iv=V[name][0],V[name][1]
        tones={(root+x)%12 for x in iv}
        bn=[n for n in bnotes if n['t']<=t]; bl=bn[-1] if bn else None
        low=(bl['p'] if bl else 40)+2
        m=mel_at(t); hi=(m['p']-3) if m else 99; sm=m['s'] if m else -1
        bs=bl['s'] if bl else -1
        c=[]
        for s in range(6):
            if s in (sm,bs): continue
            best=None
            for f in range(0,4):
                p=OPEN[s]+f
                if p%12 in tones and low<=p<=hi:
                    cost=0 if f==0 else 1+0.2*f
                    if best is None or cost<best[0]: best=(cost,s,f,p)
            if best: c.append(best)
        if not c: continue
        opens=[x for x in c if x[0]==0]
        if len(opens)>=2: c=opens
        c.sort(key=lambda x:x[3])
        pat=[0,1,2,1]; idx=pat[counter%4]; counter+=1
        sel=c[idx%len(c)] if idx<len(c) else c[-1]
        fill.append(dict(t=t,s=sel[1],f=sel[2],p=sel[3],role=2,hold=0.5))
    allv=sorted(melnotes+bnotes+passing+fill,key=lambda n:(n['t'],n['s']))
    # bass hold até próximo baixo
    bl=[n for n in allv if n['role'] in (1,3)]
    for i,n in enumerate(bl):
        nx=bl[i+1]['t'] if i+1<len(bl) else n['t']+2
        n['hold']=min(float(nx-n['t']),3.0) if n['role']==1 else 0.5
    for n in allv: n['d']=float(n.get('d',0.5)) if n['role']==0 else 0.5
    ps,pst=simulate_poses(allv,spans)
    f=lambda x: round(float(x),3)
    flat=[]
    for n in allv:
        flat+= [f(n['t']),n['s'],n['f'],n['role'],n['g']]
    pz=[]
    for t_,enc in ps: pz+=[f(t_)]+list(enc)
    FLn={1:'Db',3:'Eb',6:'Gb',8:'Ab',10:'Bb'}
    kp=(tonic+9)%12 if minor else tonic
    okey=(FLn.get(kp,NOTE[kp]) if fifths<0 else NOTE[kp])+('m' if minor else '')
    skp=shape_ton if not minor else (shape_ton)  # tônica da forma
    # shape_ton já é o pc da tônica (ton_pc); nome:
    skey=NOTE[(ton_pc-k)%12]+('m' if minor else '')
    return dict(ts=[b,bt],bpm=meta['tempo'] or 72,okey=okey,skey=skey,k=k,cap=(k if 1<=k<=7 else 0),
        L=f(L),ms=[[f(m['start']),f(m['end'])] for m in ms],ch=[[f(a),f(e-a),NAMES.index(c)] for a,e,c in spans],
        nt=flat,pz=pz,pst=pst,lyr=None,end=f(ms[-1]['end']),score=round(score,3),mc=round(mc,3),fit=round(fit,3),
        _mel=mel,_allv=allv,_spans=spans)

def ascii_tab(h,mstart=0,mcount=4):
    sl='eBGDAE'
    out=[]
    nt=h['_allv']; ms=h['ms'][mstart:mstart+mcount]
    for a,e in ms:
        cols=int(round((e-a)/0.5))+1
        grid=[['--']*cols for _ in range(6)]
        for n in nt:
            if a<=float(n['t'])<e:
                c=int(round((float(n['t'])-a)/0.5));
                tag=str(n['f'])
                grid[5-n['s']][c]=(tag+'-')[:2] if len(tag)==1 else tag
        out.append(grid)
    lines=[]
    for r in range(6):
        lines.append(sl[r]+'|'+'|'.join(''.join(c if len(c)==2 else c+'' for c in g[r]) for g in out)+'|')
    return '\n'.join(lines)
