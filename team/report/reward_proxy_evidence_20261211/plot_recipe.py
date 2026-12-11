"""Render this frozen accounting export; no simulation or private data needed."""
from pathlib import Path
import json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

root=Path(__file__).resolve().parent
output=root/'fuel_budget_and_proxy.png'
if output.exists():raise FileExistsError('Use a fresh export folder to preserve evidence.')
data=json.loads((root/'PROXY_ALIGNMENT.json').read_text(encoding='utf-8'))
cases=data['cases'];labels=[c['scenario'].split('/')[-1].split('_')[0].title() for c in cases]
fig,(a,b)=plt.subplots(1,2,figsize=(12,4.4),gridspec_kw={'width_ratios':[1.15,1]})
positions=np.arange(len(cases));left=np.zeros(len(cases))
for field,label,color in [('electric_loss','Electricity','#24699b'),('gas_loss','Gas','#c96c39'),('comfort_loss','Comfort','#60966d')]:
    share=np.array([100*c[field]/c['baseline_loss'] for c in cases])
    a.barh(positions,share,left=left,label=label,color=color);left+=share
a.set_yticks(positions,labels);a.invert_yaxis();a.set_xlim(0,100)
a.set_xlabel('Share of each case total DEV loss (%)');a.set_title('R04 weighted loss by fuel + comfort')
a.legend(loc='lower center',bbox_to_anchor=(.5,-.32),ncol=3,frameon=False)
med=np.array([c['ratio_median'] for c in cases]);low=med-np.array([c['ratio_min'] for c in cases]);high=np.array([c['ratio_max'] for c in cases])-med
b.errorbar(med,positions,xerr=np.array([low,high]),fmt='o',color='#24699b',capsize=4,label='Min / median / max')
b.axvline(1.9,color='#b04430',ls='--',label='Fixed proxy 1.9')
b.set_yticks(positions,labels);b.invert_yaxis();b.set_xlabel('Official marginal electric / gas loss per W')
b.set_title('Model-derived rates across 8,640 timestamps');b.legend(loc='lower center',bbox_to_anchor=(.5,-.32),frameon=False,ncol=2,fontsize=9)
fig.suptitle('Existing R04 development evidence — no candidate gain or Kaggle forecast',fontsize=12)
fig.tight_layout(rect=[0,.03,1,.94]);fig.savefig(output,dpi=160,bbox_inches='tight');plt.close(fig)
