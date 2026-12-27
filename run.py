import duckdb,re,numpy as np,pandas as pd
from scipy import stats
c=duckdb.connect()
parts=re.split(r'^-- (setup|Q\d+)\n',open('queries.sql').read(),flags=re.M)[1:]
Q={}
for k,s in zip(parts[::2],parts[1::2]):
    if k=='setup': c.execute(s)
    else: Q[k]=(s.strip(),c.execute(s).df()); print(k,Q[k][1].to_dict('records'))
o=c.execute('select * from o').df()
print('range',o.ts.min(),o.ts.max(),'test',c.execute('select count(*) from (select distinct order_id,status from raw where is_test)').fetchone())
a=pd.read_csv('experiment_assignment.csv').merge(pd.read_csv('customers.csv'),on='customer_id').set_index('customer_id')
pre=o[~o.launched].groupby('customer_id').agg(pre_orders=('gmv','size'),pre_gmv=('gmv','sum'))
o['cm']=o.revenue-o.var_cost
L=o[o.launched]; N=L[L.period=='night']
a=a.join(pre).join(N.groupby('customer_id').agg(night_orders=('gmv','size'),night_cm=('cm','sum'),night_aov=('gmv','mean'))).join(L.groupby('customer_id').cm.sum().rename('all_cm'))
a=a.fillna({k:0 for k in ['pre_orders','pre_gmv','night_orders','night_cm','all_cm']}); a['converted']=(a.night_orders>0)*1.0
rows=[]
for m in ['pre_orders','pre_gmv','converted','night_orders','night_aov','night_cm','all_cm']:
    t=a[a.experiment_group=='free_delivery'][m].dropna(); k=a[a.experiment_group=='control'][m].dropna()
    d=t.mean()-k.mean(); se=np.sqrt(t.var()/len(t)+k.var()/len(k))
    rows.append((m,t.mean(),k.mean(),d,d-1.96*se,d+1.96*se,stats.ttest_ind(t,k,equal_var=False).pvalue))
E=pd.DataFrame(rows,columns=['metric','free','control','diff','ci_low','ci_high','p']); print(E.round(4).to_string())
x=pd.crosstab(a.city,a.experiment_group); print(x,'city p',stats.chi2_contingency(x)[1],a.experiment_group.value_counts())
N=N.assign(week=(N.ts-pd.Timestamp('2026-09-28')).dt.days//7+9)
W=N.groupby(['week','grp']).size().unstack()/a.experiment_group.value_counts(); W['lift_pct']=(W.free_delivery/W.control-1)*100; print(W.round(4))
print('fees',N.groupby(['grp','delivery_fee']).size())
L2=L.assign(band=pd.cut(L.ts.dt.hour,[-1,3,11,16,23],labels=['Night 00-04','Morning 04-12','Afternoon 12-17','Evening 17-24']))
B=L2.groupby('band',observed=True).agg(orders=('cm','size'),aov=('gmv','mean'),variable_cm=('cm','mean')); print(B.round(2))
sc=c.execute('select sum(cost) from store_cost').fetchone()[0]
nr=N.revenue.mean(); print('night rev',nr,'var',N.var_cost.mean(),'store/order',sc/len(N),'breakeven orders/storenight',2300/(nr-N.var_cost.mean()) if nr>N.var_cost.mean() else 'never','cm after refunds',L.assign(z=L.cm-L.refund).groupby('period').z.mean(), sc)
# dashboard data
alloc=c.execute('select store_id,cost from store_cost').df().set_index('store_id').cost/N.groupby('store_id').size()
o['store_cost']=np.where(o.launched&(o.period=='night'),o.store_id.map(alloc),0)
o['margin']=(o.cm-o.store_cost).round(2); o['grp']=o.grp.fillna('unassigned')
o[['order_id','customer_id','store_id','city','ts','gmv','delivery_fee','promised_minutes','delivered_minutes','margin','grp']].to_csv('orders_clean.csv.gz',index=False)
import pickle; pickle.dump((Q,E,W,B),open('res.pkl','wb'))
