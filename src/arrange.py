import os, sys, json, glob, re, math
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from fractions import Fraction
from mxparse import parse
D=os.environ.get('HINOS_DIR',os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','mxl'))+os.sep
OPEN=[40,45,50,55,59,64]  # E A D G B e
NOTE=['C','C#','D','D#','E','F','F#','G','G#','A','A#','B']
# name: (root, intervals, frets, fingers, penalty)
V={
'C':(0,(0,4,7),[-1,3,2,0,1,0],[0,3,2,0,1,0],0.0),
'D':(2,(0,4,7),[-1,-1,0,2,3,2],[0,0,0,1,3,2],0.0),
'E':(4,(0,4,7),[0,2,2,1,0,0],[0,2,3,1,0,0],0.0),
'G':(7,(0,4,7),[3,2,0,0,0,3],[2,1,0,0,0,3],0.0),
'A':(9,(0,4,7),[-1,0,2,2,2,0],[0,0,1,2,3,0],0.0),
'Am':(9,(0,3,7),[-1,0,2,2,1,0],[0,0,2,3,1,0],0.0),
'Em':(4,(0,3,7),[0,2,2,0,0,0],[0,2,3,0,0,0],0.0),
'Dm':(2,(0,3,7),[-1,-1,0,2,3,1],[0,0,0,2,3,1],0.04),
'G7':(7,(0,4,7,10),[3,2,0,0,0,1],[3,2,0,0,0,1],0.12),
'C7':(0,(0,4,7,10),[-1,3,2,3,1,0],[0,3,2,4,1,0],0.20),
'D7':(2,(0,4,7,10),[-1,-1,0,2,1,2],[0,0,0,2,1,3],0.10),
'A7':(9,(0,4,7,10),[-1,0,2,0,2,0],[0,0,1,0,2,0],0.10),
'E7':(4,(0,4,7,10),[0,2,0,1,0,0],[0,2,0,1,0,0],0.10),
'B7':(11,(0,4,7,10),[-1,2,1,2,0,2],[0,2,1,3,0,4],0.22),
}
NAMES=list(V)
def beat_info(b,bt):
    # pulse length in quarters, measure length in quarters
    L=Fraction(4*b,bt)
    pulse=Fraction(3,2) if (bt==8 and b%3==0 and b>=6) else (Fraction(2) if bt==2 else Fraction(1))
    return L,pulse
def segments(measures,L):
    segs=[]
    for i,m in enumerate(measures):
        a,b=m['start'],m['end']
        if b<=a: continue
        ml=b-a
        if L>=6: step=Fraction(3)
        elif L==4: step=Fraction(2)
        else: step=ml
        if ml<=step: segs.append((a,b)); continue
        x=a
        # align chunks to the END of measure for pickups
        full=L
        k=a
        while k<b:
            e=min(b,k+step); segs.append((k,e)); k=e
    return segs
def slices(notes):
    on=sorted({n['start'] for n in notes})
    res=[]
    for i,t in enumerate(on):
        nx=on[i+1] if i+1<len(on) else None
        snd=[n for n in notes if n['start']<=t<n['start']+n['dur']]
        end=min([n['start']+n['dur'] for n in snd]+([nx] if nx else []))
        if end<=t: continue
        res.append((t,end,sorted(n['midi'] for n in snd)))
    return res
def hist(sl,a,b):
    h=[0.0]*12; hb=[0.0]*12; tot=0
    for (t,e,ps) in sl:
        lo,hi=max(a,t),min(b,e)
        if hi<=lo: continue
        w=float(hi-lo)
        first=1.5 if lo==a else 1.0
        # strong beats of the slice get extra weight
        for j,p in enumerate(ps):
            wt=w*first*(1+(0.9 if j==0 else 0)+(0.9 if j==len(ps)-1 else 0))
            h[p%12]+=wt; tot+=wt
            if j==0: hb[p%12]+=w*first
    if tot>0: h=[x/tot for x in h]
    sb=sum(hb) or 1; hb=[x/sb for x in hb]
    return h,hb
def seg_scores(h,hb,capo):
    sc={}
    for nm,(root,iv,fr,fi,pen) in V.items():
        sr=(root+capo)%12
        tones={(sr+i)%12 for i in iv}
        inn=sum(h[p] for p in tones); out=1-inn
        s=inn-0.9*out+0.5*hb[sr]-pen
        if len(iv)==4:  # 7th only when 7th actually sounds
            seventh=(sr+10)%12
            s+=1.1*h[seventh]-0.16
        sc[nm]=s
    return sc
def viterbi(S,capo,tonic_names,ch_pen=0.17):
    n=len(S); 
    best=[{c:S[0][c] for c in NAMES}]; bp=[{}]
    for i in range(1,n):
        cur={};b={}
        for c in NAMES:
            cand=[(best[-1][p]-(0 if p==c else ch_pen),p) for p in NAMES]
            v,p=max(cand); cur[c]=v+S[i][c]; b[c]=p
        best.append(cur); bp.append(b)
    # force final chord to tonic
    last=max(tonic_names,key=lambda c:best[-1][c]) if tonic_names else max(best[-1],key=best[-1].get)
    tot=best[-1][last]
    path=[last]
    for i in range(n-1,0,-1): path.append(bp[i][path[-1]])
    return tot,path[::-1]
def arrange(path):
    title,meta,parts=parse(path)
    b,bt=meta['beats'],meta['beat_type']; L,pulse=beat_info(b,bt)
    ms=parts[0]['measures']
    allnotes=[n for p in parts for n in p['notes']]
    sl=slices(allnotes)
    segs=segments(ms,L)
    pickup=None
    if len(segs)>1 and (segs[0][1]-segs[0][0])<min(L,Fraction(2)) and (segs[0][1]-segs[0][0])<(segs[1][1]-segs[1][0]):
        pickup=segs[0]; segs=[(segs[0][0],segs[1][1])]+segs[2:]
    H=[hist(sl,a,e) for a,e in segs]
    fifths=meta['fifths']; tonic=(fifths*7)%12
    # final bass pitch class -> mode
    last_on=max(n['start'] for n in allnotes)
    fb=min([n['midi'] for n in allnotes if n['start']<=last_on<n['start']+n['dur']]+[999])%12
    minor=(fb==(tonic+9)%12)
    ton_pc=(tonic+9)%12 if minor else tonic
    bestres=None
    for capo in range(0,8):
        tname=[nm for nm,(r,iv,_,_,_) in V.items() if (r+capo)%12==ton_pc and len(iv)==3 and ((iv[1]==3)==minor)]
        if not tname: continue
        S=[seg_scores(h,hb,capo) for h,hb in H]
        tot,pathc=viterbi(S,capo,tname)
        tot=tot/len(segs)-0.035*capo+(0.05 if tname[0] in ('G','C','D') else 0)
        if bestres is None or tot>bestres[0]: bestres=(tot,capo,pathc)
    tot,capo,pathc=bestres
    # merge consecutive equal chords into spans
    spans=[]
    for (a,e),c in zip(segs,pathc):
        if spans and spans[-1][2]==c and spans[-1][1]==a: spans[-1][1]=e
        else: spans.append([a,e,c])
    # strum events (relative pulses aligned to measure ends)
    ev=[]
    for m in ms:
        a,e=m['start'],m['end']
        if e<=a: continue
        # pulse grid aligned to end of measure
        ppm=int(L/pulse)
        times=[]
        k=e-L
        for i in range(ppm):
            t=k+i*pulse
            if t>=a-Fraction(1,1000): times.append((t,i))
        for t,i in times:
            kind='b' if i==0 else ('a' if (ppm>=4 and i==ppm//2) else 's')
            ev.append((t,kind))
    # chord for each event
    def chord_at(t):
        for a,e,c in spans:
            if a<=t<e: return c
        return spans[-1][2]
    # melody
    mel=[];
    p0=[n for n in parts[0]['notes']]
    for t in sorted({n['start'] for n in p0}):
        top=max((n for n in p0 if n['start']==t),key=lambda n:n['midi'])
        if top['tie_stop'] and mel and mel[-1][2]==top['midi'] and mel[-1][0]+mel[-1][1]==t:
            mel[-1][1]+=top['dur']
        else: mel.append([t,top['dur'],top['midi']])
    # lyrics -> words
    words=[]
    SY={'single':0,'begin':1,'middle':2,'end':3}
    for t in sorted({n['start'] for n in p0}):
        ly=[n['lyr'] for n in p0 if n['start']==t and n['lyr']]
        if not ly: continue
        syl,txt=ly[0]
        txt=re.sub(r'^\s*\d+\.\s*','',txt).strip()
        if txt: words.append([t,txt,SY.get(syl,0)])
    f=lambda x: round(float(x),3)
    keyname=NOTE[(tonic+9)%12]+'m' if minor else NOTE[tonic]
    # proper flat naming
    FL={1:'Db',3:'Eb',6:'Gb',8:'Ab',10:'Bb'}
    kp=(tonic+9)%12 if minor else tonic
    kn=FL.get(kp,NOTE[kp]) if fifths<0 or kp in (1,3,6,8,10) and fifths<=-1 else NOTE[kp]
    if fifths>=0 and kp in (1,3,6,8,10): kn=NOTE[kp]
    keyname=kn+('m' if minor else '')
    return dict(
      ts=[b,bt],bpm=meta['tempo'] or 72,key=keyname,capo=capo,
      L=f(L),pulse=f(pulse),
      ms=[[f(m['start']),f(m['end'])] for m in ms if m['end']>m['start']],
      ch=[[f(a),f(e-a),NAMES.index(c)] for a,e,c in spans],
      ev=[[f(t),k] for t,k in ev],
      mel=[[f(a),f(d),m] for a,d,m in mel],
      lyr=[[f(t),w,k] for t,w,k in words],
      score=round(tot,3), end=f(ms[-1]['end']))
