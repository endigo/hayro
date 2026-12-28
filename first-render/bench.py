import argparse, csv, datetime, os, random, subprocess, time
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('split',choices=['dev','held','fresh','final'])
p.add_argument('tag')
p.add_argument('builds',nargs='+')
p.add_argument('-r','--runs',type=int,default=10)
p.add_argument('--seed',type=int,default=1)
args=p.parse_args()
assert Path(os.environ.get('SPEED_LOCK','../../../bench.lock')).is_dir()
def folder(split):
 if 'SPEED_CORPUS' in os.environ: return Path(os.environ['SPEED_CORPUS'])/split
 if split=='fresh': return Path('fresh')
 return Path('../../../reports/verify/corpus')/split
files=[(s,path) for s in (['held','fresh'] if args.split=='final' else [args.split]) for path in sorted(folder(s).glob('*.pdf'))]
if len(files) != {'dev': 60, 'held': 30, 'fresh': 36, 'final': 66}[args.split]:
    raise ValueError('unexpected number of PDFs in the benchmark folder')
out=Path(f'raw/{args.tag}.csv')
print(datetime.datetime.now(),out, len(files), args.builds,flush=True)
for build in args.builds:
 subprocess.run(['bins/'+build,'bench',files[0][1]],stdout=subprocess.DEVNULL,check=True,timeout=120)
with open(out,'x') as f:
 w=csv.writer(f)
 w.writerow('round,split,doc,build,first,rss'.split(','))
 for r in range(args.runs):
  start=time.monotonic()
  random.Random(args.seed*1000+r).shuffle(files)
  for j,(split,path) in enumerate(files):
   order=args.builds[:]
   if len(order)>2:
    offset=(j+r+args.seed)%len(order);order=order[offset:]+order[:offset]
   if (r+args.seed)%2==0:order.reverse()
   for build in order:
    row=subprocess.check_output(['bins/'+build,'bench',path],text=True,timeout=120).strip().split(',')
    assert len(row)==2,(path,row)
    w.writerow([r,split,path.name,build,*row])
    f.flush()
  print(r+1,round(time.monotonic()-start,2),datetime.datetime.now(),flush=True)
