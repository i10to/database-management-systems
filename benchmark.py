import argparse, os, random, time, platform, json, statistics, itertools
from datetime import datetime, timedelta
from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt
from pymongo import MongoClient, ASCENDING, DESCENDING

# All data are synthetic. Only a new, dedicated database is used.
P=argparse.ArgumentParser(); P.add_argument('--sizes', nargs='+', type=int, default=[10000,50000,100000,500000]); P.add_argument('--repeats',type=int,default=30); P.add_argument('--out',default='results'); A=P.parse_args()
OUT=Path(A.out); OUT.mkdir(parents=True,exist_ok=True)
client=MongoClient(os.getenv('MONGO_URI','mongodb://localhost:27017'),serverSelectionTimeoutMS=5000)
client.admin.command('ping')
db=client['seg2102_bench_'+datetime.now().strftime('%Y%m%d_%H%M%S_%f')]; c=db.orders
base=datetime(2026,1,1); cats=['Electronics','Fashion','Home','Sports','Books']; regions=['Selangor','Johor','Penang']; statuses=['Delivered','Pending','Cancelled']
weights=[.30,.25,.20,.10,.10,.05]; alt=[.10,.10,.10,.25,.25,.20]
indexes=[ [('customer_id',1)], [('category',1)], [('category',1),('order_date',-1)], [('region',1),('order_status',1)], [('total_cents',1)], [('order_date',-1)] ]
singles=[[('customer_id',1)],[('category',1)],[('order_date',-1)],[('region',1)],[('order_status',1)],[('total_cents',1)]]

def docs(n,seed,offset=0):
    r=random.Random(seed)
    for i in range(n):
        q=r.randint(1,5); price=r.randint(500,50000)
        yield {'_id':offset+i,'customer_id':r.randrange(5000),'category':r.choice(cats),'region':r.choice(regions),'order_status':r.choice(statuses),'order_date':base+timedelta(days=r.randrange(365)),'quantity':q,'unit_cents':price,'total_cents':q*price}

def load(n):
    c.drop()
    db.create_collection('orders',validator={'$jsonSchema':{'bsonType':'object','required':['customer_id','category','order_date','total_cents'],'properties':{'customer_id':{'bsonType':'int'},'category':{'bsonType':'string'},'order_date':{'bsonType':'date'},'total_cents':{'bsonType':'int','minimum':0}}}})
    it=docs(n,42)
    while batch:=list(itertools.islice(it,5000)): c.insert_many(batch)

def configure(spec):
    c.drop_indexes()
    for idx in spec: c.create_index(idx)

def workload(seed,count):
    r=random.Random(seed)
    return [[({'customer_id':r.randrange(5000)},[]),({'category':r.choice(cats)},[]),({'category':r.choice(cats),'order_date':{'$gte':base+timedelta(days=(d:=r.randrange(300))),'$lt':base+timedelta(days=d+30)}},[]),({'region':r.choice(regions),'order_status':r.choice(statuses)},[]),({'total_cents':{'$gte':(p:=r.randrange(500,50000)),'$lt':p+5000}},[]),({},[('order_date',-1),('_id',1)])] for _ in range(count)]

def cursor(q):
    filt,sort=q; cur=c.find(filt)
    if sort: cur=cur.sort(sort)
    return cur.limit(100) if sort else cur

def measure(q):
    t=time.perf_counter(); result=list(cursor(q)); return (time.perf_counter()-t)*1000, len(result)

def read_test(w):
    for q in w[0]: measure(q)
    rows=[]
    for i,qs in enumerate(w):
        order=list(range(6)); random.Random(i).shuffle(order)
        for j in order:
            ms,count=measure(qs[j]); rows.append((j,ms,count))
    return rows

def storage(): return db.command('collStats','orders')['totalIndexSize']/1048576

def write_test(n):
    batch=list(docs(500,99,n)); t=time.perf_counter(); c.insert_many(batch); ms=(time.perf_counter()-t)*1000/len(batch); c.delete_many({'_id':{'$gte':n}}); return ms

def weighted(rows,w): return sum(w[j]*statistics.mean(x[1] for x in rows if x[0]==j) for j in range(6))

# Select at most three indexes, greedily, using tuning queries only.
def select(n):
    tuning=workload(100,5); configure([]); current=weighted(read_test(tuning),weights); base_size=storage(); base_write=write_test(n); chosen=[]; log=[]
    for step in range(3):
        options=[]
        for k,idx in enumerate(indexes):
            if k in chosen: continue
            configure([indexes[i] for i in chosen+[k]])
            size=storage(); wr=write_test(n); latency=weighted(read_test(tuning),weights)
            feasible=size-base_size<=max(1,n*100/1048576) and wr<=max(base_write*2,base_write+.05)
            log.append({'step':step,'candidate':k,'latency_ms':latency,'index_mb':size,'insert_ms':wr,'feasible':feasible})
            if feasible: options.append((latency,k))
        if not options: break
        latency,k=min(options)
        if latency>=current*.98: break
        chosen.append(k); current=latency
    return [indexes[i] for i in chosen],log

raw=[]; summaries=[]; plans=[]; selections=[]
for n in A.sizes:
    load(n); chosen,log=select(n); selections.append({'size':n,'selected':chosen,'tuning':log})
    configs={'A_baseline':[],'B_single':singles,'C_compound':[indexes[0],indexes[2],indexes[3],indexes[4],indexes[5]],'D_proposed':chosen}
    test=workload(200,A.repeats); expected=None
    for name,spec in configs.items():
        load(n); configure(spec); rows=read_test(test)
        counts=[(j,count) for j,ms,count in rows]
        if expected is None: expected=counts
        assert counts==expected,'Query result count mismatch'
        for j,ms,count in rows: raw.append({'size':n,'method':name,'query':j+1,'latency_ms':ms,'count':count})
        latency=weighted(rows,weights)
        summaries.append({'size':n,'method':name,'latency_ms':latency,'p95_ms':float(pd.Series([x[1] for x in rows]).quantile(.95)),'weighted_qps':1000/latency,'alternative_latency_ms':weighted(rows,alt),'insert_ms':write_test(n),'index_mb':storage()})
        for j,(filt,sort) in enumerate(test[0]):
            cmd={'find':'orders','filter':filt}
            if sort: cmd.update(sort=dict(sort),limit=100)
            e=db.command('explain',cmd,verbosity='executionStats')['executionStats']; plans.append({'size':n,'method':name,'query':j+1,'docs_examined':e['totalDocsExamined'],'keys_examined':e['totalKeysExamined'],'returned':e['nReturned']})
        print(n,name,round(latency,3),flush=True)
    pd.DataFrame(raw).to_csv(OUT/'raw.csv',index=False); pd.DataFrame(summaries).to_csv(OUT/'summary.csv',index=False); pd.DataFrame(plans).to_csv(OUT/'execution_stats.csv',index=False); (OUT/'selection.json').write_text(json.dumps(selections,indent=2))
(OUT/'environment.json').write_text(json.dumps({'platform':platform.platform(),'python':platform.python_version(),'mongodb':client.server_info()['version'],'database':db.name,'repeats':A.repeats},indent=2))
s=pd.DataFrame(summaries)
for metric in ['latency_ms','weighted_qps','insert_ms','index_mb','alternative_latency_ms']:
    ax=s.pivot(index='size',columns='method',values=metric).plot(marker='o'); ax.set(xlabel='Documents',ylabel=metric,title=metric.replace('_',' ').title()); plt.tight_layout(); plt.savefig(OUT/(metric+'.png'),dpi=200); plt.close()
r=pd.DataFrame(raw); ax=r[r['size']==max(A.sizes)].groupby(['query','method']).latency_ms.mean().unstack().plot.bar(); ax.set(ylabel='Mean latency (ms)',title='Query type comparison'); plt.tight_layout(); plt.savefig(OUT/'query_types.png',dpi=200); plt.close()
print('Finished. Dedicated database retained:',db.name)
