import pickle
from reportlab.platypus import *
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors
Q,E,W,B=pickle.load(open('res.pkl','rb'))
S=getSampleStyleSheet(); F=[]
def h(t): F.append(Paragraph(t,S['Heading2']))
def p(t): F.append(Paragraph(t,S['BodyText']))
def tb(r,w=None):
    F.append(Table([[Paragraph(str(x),S['BodyText']) for x in y] for y in r],colWidths=w,style=[('GRID',(0,0),(-1,-1),.4,colors.grey),('BACKGROUND',(0,0),(-1,0),colors.lightgrey),('VALIGN',(0,0),(-1,-1),'TOP')]))
h('CFO memo: Zippto night delivery')
p('<b>Decision:</b> Do not keep nights in their current form. End the free-delivery waiver now. Continue paid-delivery nights only as a time-boxed test in Bengaluru and Mumbai, and pause or consolidate night stores in Hyderabad and Gurugram.')
p('<b>1. Night orders lose money.</b> Contribution margin is -Rs 21.52 per night order against +Rs 97.17 by day, about Rs 6.3 lakh lost in 8 weeks. Night revenue per order (Rs 114) covers rider and packaging (Rs 65) but not the store cost (Rs 70 per order).')
p('<b>2. The loss is uneven.</b> Per night order: Hyderabad -Rs 52.14, Gurugram -Rs 50.65, Mumbai -Rs 9.41, Bengaluru -Rs 1.77.')
p('<b>3. Free delivery buys a fading lift at a cost.</b> Night orders per user rose 14.85%, but the weekly lift fell from 36.6% to about 0% by week 16. Night margin per assigned user (before store cost) was Rs 12.48 lower, and all-day margin Rs 7.47 lower.')
p('<b>Growth\'s habit claim:</b> 85.72% of night customers ordered at night twice or more, so repeat use is real. It does not show that the habit adds profit, and the waiver did not significantly raise the share of users who tried nights.')
p('<b>Risks:</b> Removing the waiver alone does not fix the loss: at control-group behaviour, night margin is still about -Rs 13 per order. Eight weeks is short. City actions were not tested and may lose customers or day orders. Deducting refunds in full would make night margin worse (about -Rs 34).')
p('<b>Next step:</b> Run 4 more weeks with fees charged; keep a city\'s nights only if margin per order turns positive (roughly 37 orders per store per night at paid-fee economics).')
F.append(PageBreak()); h('Data quality')
tb([['Issue','Rows affected','Fix'],['Duplicate (order_id, status) rows, including app/legacy_pos double logs',3702,'Kept one per order_id and status'],['Test orders (after de-duplication)',900,'Removed'],['Non-standard city spellings (raw)',102359,'Mapped to 4 cities'],['UTC timestamps (raw, legacy_pos)',102224,'Added 5h30m'],['Refunds as negative rows',10128,'Linked to order by order_id without -R'],['Cancelled orders (raw)',8793,'Excluded']],[250,80,150])
p('Raw rows 340,249; after de-duplication 336,547; after removing test rows 335,647; delivered orders 316,981.')
h('Unit economics')
p('Margin = 22% of (GMV - discount) + delivery fee - rider - packaging (Rs 7) - night store cost (Rs 2,300 x night store x night, including empty ones). Refunds are not deducted, following the cost sheet.')
tb([['Hour band','Orders','AOV','Margin before store cost']]+[[i,int(r.orders),round(r.aov,2),round(r.variable_cm,2)] for i,r in B.iterrows()])
p('After the Rs 70.23 store cost, night margin is -Rs 21.52.')
h('Experiment: free delivery vs control')
p('Randomisation: 21,098 vs 20,902 users. City mix (p = 0.49), pre-launch orders and GMV show no significant difference. Effects are per assigned user unless the metric is AOV.')
tb([['Metric','Free','Control','Diff','95% CI','p']]+[[r.metric,f'{r.free:.3f}',f'{r.control:.3f}',f'{r["diff"]:.3f}',f'{r.ci_low:.3f} to {r.ci_high:.3f}','<0.001' if r.p<.001 else f'{r.p:.3f}'] for _,r in E.iterrows()],[90,65,65,55,140,50])
p('converted = placed a night order; night_orders = frequency; night_aov is per converted user; night_cm and all_cm exclude store cost and refunds.')
h('Novelty check: night orders per user by week')
tb([['Week','Free','Control','Lift %']]+[[i,f'{r.free_delivery:.4f}',f'{r.control:.4f}',f'{r.lift_pct:.1f}'] for i,r in W.iterrows()])
F.append(PageBreak()); h('The 12 questions, with queries')
p('Setup (tables clean, refunds, o, store_cost) is at the top of queries.sql.')
for k,(sql,df) in Q.items():
    F.append(Paragraph(k,S['Heading3'])); tb([list(df.columns)]+df.values.tolist())
    F.append(Preformatted('\n'.join(l[i:i+95] for l in sql.split('\n') for i in range(0,len(l),95)),S['Code']))
SimpleDocTemplate('Zippto_Report.pdf',leftMargin=50,rightMargin=50,topMargin=40,bottomMargin=40).build(F)
