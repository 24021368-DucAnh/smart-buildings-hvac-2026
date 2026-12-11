"""Reproduce the synthetic figure from the saved experiment in a fresh folder."""
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

root=Path(__file__).resolve().parent
output=root/'plant_tradeoff.png'
if output.exists():raise FileExistsError('Use a fresh folder; preserve existing evidence.')
data=json.loads((root/'PLANT_RESULTS.json').read_text(encoding='utf-8'))
fig,(a,b)=plt.subplots(1,2,figsize=(12,4.7))
labels=[];values=[]
for name,rows in data['profiles'].items():
    baseline=rows[0];greedy=next(x for x in rows if x['strategy']=='steady_frontier')
    labels.append(name.replace('_',' '))
    values.append(100*(baseline['equivalent_j']-greedy['equivalent_j'])/baseline['equivalent_j'])
a.barh(labels,values,color=['#287858' if v>0 else '#ac4b47' if v<0 else '#777777' for v in values])
for i,value in enumerate(values):
    a.annotate(f'{value:+.5f}%',(value,i),xytext=(4 if value>=0 else -4,0),
               textcoords='offset points',va='center',ha='left' if value>=0 else 'right',fontsize=9)
a.axvline(0,color='#555555',lw=.8);a.set_xlim(-.07,.10);a.invert_yaxis()
a.set_xlabel('Equivalent energy reduction vs threshold water schedule (%)')
a.set_title('Greedy steady-state target on dynamic loads\nPositive = better; same heat and terminal storage')
for frontier in data['frontiers']:
    if frontier['ratio']!=1.9:continue
    rows=frontier['points'];minimum=min(x['equivalent_w'] for x in rows)
    b.plot([x['water_k'] for x in rows],[100*(x['equivalent_w']/minimum-1) for x in rows],
           label=f"{frontier['coils']} coil{'s' if frontier['coils']!=1 else ''} x {frontier['heat_per_coil_w']/1000:g} kW")
b.set_xlim(310,350);b.set_ylim(bottom=0)
b.set_xlabel('Steady water temperature (K)')
b.set_ylabel('Excess equivalent power above each load minimum (%)')
b.set_title('Feasible static frontier at electric/gas weight 1.9')
b.legend(frameon=False,fontsize=9)
fig.suptitle('Synthetic plant only — no zone comfort, building reward or Kaggle score',fontsize=12)
fig.tight_layout(rect=(0,0,1,.94));fig.savefig(output,dpi=160,bbox_inches='tight');plt.close(fig)
