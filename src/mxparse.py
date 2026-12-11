import zipfile, xml.etree.ElementTree as ET
from fractions import Fraction
STEP={'C':0,'D':2,'E':4,'F':5,'G':7,'A':9,'B':11}
def parse(path):
    r=ET.fromstring(zipfile.ZipFile(path).read('score.xml'))
    title=(r.findtext('.//work-title') or r.findtext('.//movement-title') or '')
    parts=[]
    meta={'fifths':0,'beats':4,'beat_type':4,'tempo':None,'pickup':False}
    for pi,p in enumerate(r.findall('part')):
        div=1; t=Fraction(0); measures=[]; notes=[]
        for m in p.findall('measure'):
            mstart=t; mpos=t; maxpos=t
            mi={'num':m.get('number'),'start':mstart,'implicit':m.get('implicit')=='yes','repeat':None,'ending':None}
            lastnote_start=None
            for e in m:
                if e.tag=='attributes':
                    d=e.findtext('divisions'); 
                    if d: div=int(d)
                    k=e.find('key')
                    if k is not None and pi==0 and not measures: meta['fifths']=int(k.findtext('fifths'))
                    ti=e.find('time')
                    if ti is not None and pi==0 and not measures:
                        meta['beats']=int(ti.findtext('beats')); meta['beat_type']=int(ti.findtext('beat-type'))
                elif e.tag=='direction':
                    s=e.find('sound')
                    if s is not None and s.get('tempo') and pi==0 and meta['tempo'] is None: meta['tempo']=float(s.get('tempo'))
                elif e.tag=='barline':
                    rp=e.find('repeat'); 
                    if rp is not None: mi['repeat']=(rp.get('direction'), e.get('location'))
                    en=e.find('ending')
                    if en is not None: mi['ending']=(en.get('number'),en.get('type'))
                elif e.tag=='backup':
                    mpos-=Fraction(int(e.findtext('duration')),div)
                elif e.tag=='forward':
                    mpos+=Fraction(int(e.findtext('duration')),div)
                elif e.tag=='note':
                    dur=Fraction(int(e.findtext('duration') or 0),div)
                    ischord=e.find('chord') is not None
                    if ischord: start=lastnote_start
                    else: start=mpos; lastnote_start=start; mpos+=dur
                    maxpos=max(maxpos,mpos)
                    if e.find('grace') is not None: continue
                    rest=e.find('rest') is not None
                    if rest: continue
                    pt=e.find('pitch'); 
                    midi=12*(int(pt.findtext('octave'))+1)+STEP[pt.findtext('step')]+int(float(pt.findtext('alter') or 0))
                    lyr=None
                    for ly in e.findall('lyric'):
                        if ly.get('number') in (None,'1'):
                            txt=''
                            for c in ly:
                                if c.tag=='text': txt+=c.text or ''
                                elif c.tag=='elision': txt+=' '
                            lyr=(ly.findtext('syllabic') or 'single', txt); break
                    tie_stop=any(x.get('type')=='stop' for x in e.findall('tie'))
                    tie_start=any(x.get('type')=='start' for x in e.findall('tie'))
                    notes.append(dict(part=pi,voice=e.findtext('voice'),start=start,dur=dur,midi=midi,lyr=lyr,tie_stop=tie_stop,tie_start=tie_start))
            t=max(maxpos,mpos) if not mi['implicit'] else max(maxpos,mpos)
            mi['end']=t; measures.append(mi)
        parts.append(dict(measures=measures,notes=notes))
    return title,meta,parts
