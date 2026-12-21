import os,re,pandas as pd
from multiprocessing import Pool
D=os.environ.get('UCONN_DIR', os.path.expanduser('~/Downloads'))
CELLS=[('Batch 2 Part 1','G1C1'),('Batch 2 Part 1','G2C1'),('Batch 1 Part 1','G3C1'),('Batch 2 Part 2','G4C1'),('Batch 1 Part 1','G5C1'),('Batch 2 Part 3','G16C1'),('Batch 2 Part 3','G17C1'),('Batch 4 Part 1-1','G23C1')]
def job(a):
    b,g,f=a
    d=pd.read_csv(os.path.join(D,b,g,f),usecols=['Cycle','State','Current(A)','Phase'])
    ch=d[d.State.str.contains('Chg')&~d.State.str.contains('DChg')]
    m=ch.groupby('Cycle')['Current(A)'].max()
    return g,int(re.findall(r'\d+',f)[0]),d.Phase.iloc[0],round(m.median(),2),round(m.min(),2),round(m.max(),2),len(m)
jobs=[]
for b,g in CELLS:
    for f in os.listdir(os.path.join(D,b,g)):
        if f.startswith('cycling'): jobs.append((b,g,f))
if __name__=='__main__':
    with Pool(10) as p: r=p.map(job,jobs)
    df=pd.DataFrame(r,columns=['cell','file','phase','Imax_med','Imax_min','Imax_max','cycles']).sort_values(['cell','file'])
    for g,x in df.groupby('cell',sort=False):
        fl=x[x.phase=='First life']
        print(g,'first-life files',len(fl),'cycles',fl.cycles.sum(),'| per-file median max charge current:',' '.join(map(str,fl.Imax_med)),'| second-life files',(x.phase!='First life').sum())
