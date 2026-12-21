import sys,os,re,zipfile,io,pandas as pd
from multiprocessing import Pool
D=os.environ.get('UCONN_DIR', os.path.expanduser('~/Downloads'))
COLS=['Cycle','Steps','State','Current(A)','Voltage(V)','Capacity(Ah)']
def summ(name,fh):
    d=pd.read_csv(fh,usecols=COLS)
    ch=d[d.State.str.contains('Chg')&~d.State.str.contains('DChg')]
    s=ch.groupby(['Cycle','Steps','State'],sort=False).agg(I=('Current(A)','median'),Q=('Capacity(Ah)','max')).reset_index()
    s['sig']=s.State+'@'+s.I.round(1).astype(str)+'/'+s.Q.round(2).astype(str)
    sig=s.groupby('Cycle').sig.apply(lambda x:' | '.join(x))
    dch=d[d.State=='CC DChg'].groupby('Cycle').agg(Id=('Current(A)','median'),Qd=('Capacity(Ah)','max'))
    pat=s.groupby('Cycle').sig.apply(lambda x:' | '.join(v.split('/')[0] for v in x)).value_counts()
    return f"{name}: cycles {d.Cycle.nunique()}; charge patterns {dict(pat.head(4))}; DChg I {dch.Id.median():.2f} A, Qd {dch.Qd.median():.3f}; ex cycle 5: {sig.iloc[min(4,len(sig)-1)]}"
def job(a):
    src,member=a
    try:
        if src.endswith('.zip'):
            with zipfile.ZipFile(src) as z, z.open(member) as f: return summ(os.path.basename(src)+':'+member,f)
        return summ(member,os.path.join(src,member))
    except Exception as e: return f"{member}: ERR {e}"
jobs=[]
for b in ['Batch 1 Part 2.zip','Batch 3-part 1.zip.zip','Batch 4 Part 1-2.zip']:
    z=zipfile.ZipFile(os.path.join(D,b)); groups={}
    for n in z.namelist():
        m=re.search(r'/(G\d+C\d+)/cycling (\d+)\.csv$',n)
        if m and not n.startswith('__MACOSX'): groups.setdefault(m.group(1),[]).append((int(m.group(2)),n))
    for g,l in sorted(groups.items()):
        l.sort(); jobs.append((os.path.join(D,b),l[0][1])); jobs.append((os.path.join(D,b),l[len(l)//2][1]))
for b in ['Batch 2 Part 2','Batch 2 Part 3']:
    for g in sorted(x for x in os.listdir(os.path.join(D,b)) if x.startswith("G")):
        fs=sorted([f for f in os.listdir(os.path.join(D,b,g)) if f.startswith('cycling')],key=lambda f:int(re.findall(r'\d+',f)[0]))
        for f in ([fs[0],fs[len(fs)//2]] if fs else []): jobs.append((os.path.join(D,b),f'{g}/{f}'))
if __name__=='__main__':
  with Pool(8) as p:
      for r in p.imap(job,jobs): print(r,flush=True)
