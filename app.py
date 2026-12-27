import streamlit as st, pandas as pd
st.set_page_config(page_title='Zippto Night Owl', layout='wide')
@st.cache_data
def load():
    d=pd.read_csv('orders_clean.csv.gz',parse_dates=['ts'])
    d['week']=(d.ts.dt.normalize()-pd.Timestamp('2026-08-03')).dt.days//7+1
    d['hour_band']=pd.cut(d.ts.dt.hour,[-1,3,11,16,23],labels=['Night 00-04','Morning 04-12','Afternoon 12-17','Evening 17-24']).astype(str)
    d['on_time']=(d.delivered_minutes<=d.promised_minutes)*100
    return d
d=load(); st.title('Zippto Night Owl: do nights make money?')
for col,label in [('city','City'),('hour_band','Hour band'),('week','Week (launch = 9)'),('grp','Experiment group')]:
    s=st.sidebar.multiselect(label,sorted(d[col].unique()))
    if s: d=d[d[col].isin(s)]
if d.empty: st.warning('No orders match these filters.'); st.stop()
n=d.groupby('customer_id').size()
for c,(k,v) in zip(st.columns(6),[('Orders',f'{len(d):,}'),('GMV',f'₹{d.gmv.sum()/1e7:.2f} Cr'),('AOV',f'₹{d.gmv.mean():.0f}'),('Margin/order',f'₹{d.margin.mean():.2f}'),('Repeat rate',f'{(n>=2).mean()*100:.1f}%'),('On-time',f'{d.on_time.mean():.1f}%')]): c.metric(k,v)
def table(by):
    return d.groupby(by).agg(orders=('gmv','size'),gmv=('gmv','sum'),aov=('gmv','mean'),margin_per_order=('margin','mean'),on_time_pct=('on_time','mean')).round(2)
st.subheader('Margin per order by hour band'); st.bar_chart(table('hour_band').margin_per_order)
st.subheader('Weekly orders'); st.line_chart(table('week').orders)
st.subheader('Drill-down: city → store → orders'); st.dataframe(table('city'),width='stretch')
city=st.selectbox('City',sorted(d.city.unique())); d=d[d.city==city]; st.dataframe(table('store_id'),width='stretch')
sid=st.selectbox('Store',sorted(d.store_id.unique())); st.dataframe(d[d.store_id==sid].sort_values('ts',ascending=False).head(500),width='stretch')
st.caption('Margin = 22% of (GMV − discount) + delivery fee − rider − packaging − night store cost (spread over each store’s night orders since launch). Refunds are not deducted.')
