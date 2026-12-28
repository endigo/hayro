from statistics import median,geometric_mean,quantiles
import math,csv,collections,sys,random,functools

def read(paths):
 result=collections.defaultdict(lambda:collections.defaultdict(list))
 for file in paths:
  for r in csv.DictReader(open(file)):
   for key,div in [('first',1e6),('rss',2**20)]:
    result[r['build'],key][(r['split'],r['doc'])].append(int(r[key])/div)
 return result

def stats(data,a,b,key='first',split=None,group=None):
 A,B=data[a,key],data[b,key]
 docs=sorted(k for k in A if k in B and (not split or k[0]==split) and (not group or k[1].startswith(group+'-')))
 pairs=[(median(A[k]),median(B[k])) for k in docs]
 ratio=geometric_mean(y/x for x,y in pairs)
 return docs,pairs,(ratio-1)*100

def desc(vals):
 q1,m,q3=quantiles(vals,n=4,method='inclusive')
 return f'{m:.3f} [{q1:.3f}, {q3:.3f}]'

def boot(d,a,b,split=None,rep=2000):
 docs,pairs,delta=stats(d,a,b,split=split)
 runs=[(d[a,'first'][k],d[b,'first'][k]) for k in docs];n=len(runs[0][0])
 assert all(len(x)==len(y)==n for x,y in runs)
 rng=random.Random(811)
 @functools.lru_cache(None)
 def result(ix):
  vals=[median([y[j] for j in ix])/median([x[j] for j in ix]) for x,y in runs]
  return (geometric_mean(vals)-1)*100
 q=quantiles([result(tuple(sorted(rng.choices(range(n),k=n)))) for _ in range(rep)],n=40,method='inclusive')
 return f'{delta:+.2f}% [{q[0]:+.2f}, {q[-1]:+.2f}]'

def short(d,a,b):
 docs,pairs,delta=stats(d,a,b)
 groups=sorted(set((s,k.split('-')[0]) for s,k in docs))
 vals=[stats(d,a,b,split=s,group=g)[2] for s,g in groups]
 print(f'{b:12} {delta:+.2f}%  {sum(x>y for x,y in pairs)}/{len(docs)}  RSS {stats(d,a,b,"rss")[2]:+.2f}%  '+ ' '.join(f'{g} {v:+.2f}' for (s,g),v in zip(groups,vals)),flush=True)

def show(d,a,b,groups=True):
 for split in [None]+sorted({s for s,k in d[a,'first']}):
  for key in ['first','rss']:
   docs,pairs,delta=stats(d,a,b,key,split)
   x,y=zip(*pairs)
   print(f'{split or "all":6} {key:5} {len(docs)} {desc(x)} -> {desc(y)}  {delta:+.2f}%  wins {sum(x>y for x,y in pairs)}  sum {sum(x):.3f} -> {sum(y):.3f}',flush=True)
  if groups and split:
   for g in sorted(set(k.split('-')[0] for s,k in docs)):
    ds,ps,p=stats(d,a,b,split=split,group=g); x,y=zip(*ps)
    print(f'{g:<12} {len(ds):3} {median(x):6.3f} {median(y):6.3f} {p:+.2f}%')
if __name__=='__main__':
 a,b,*paths=sys.argv[1:];d=read(paths)
 if b=='all':
  for label in sorted(set(k[0] for k in d if k[0]!=a)):short(d,a,label)
 else:
  show(d,a,b)
  for path in paths:
   one=read([path]); splits=sorted(set(s for s,k in one[a,'first']))
   print(path,boot(one,a,b),*[s+' '+boot(one,a,b,s) for s in splits if len(splits)>1],flush=True)
