from pathlib import Path
import json, math
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'reports/v1.1/stable/figures';OUT.mkdir(parents=True,exist_ok=True)

def save(fig,name):
    for ext in ('svg','pdf'):fig.savefig(OUT/f'{name}.{ext}',bbox_inches='tight')
    fig.savefig(OUT/f'{name}_600dpi.png',dpi=600,bbox_inches='tight')
    plt.close(fig)

def read(p):
    try:return json.loads((ROOT/p).read_text())
    except:return {}

# 1 release atlas
versions=['0.1','0.2','0.3','0.4','0.5','0.6','0.7','0.8','0.9','1.0','1.0 ref','1.1 α','1.1 β','1.1 rc','1.1 stable']
classes=['Synthetic','Synthetic','Synthetic','Synthetic','Synthetic','Synthetic','Synthetic','Synthetic','Synthetic','Real gate','Real data','Software','External AI','Software','Software']
fig,ax=plt.subplots(figsize=(10.5,4.8)); y=np.arange(len(versions))[::-1]
colors={'Synthetic':'#8a90a1','Real gate':'#c77c2f','Real data':'#287f8e','Software':'#526ea5','External AI':'#7458a6'}
ax.scatter(np.zeros_like(y),y,s=260,c=[colors[c] for c in classes],edgecolors='white',linewidths=1.5,zorder=3)
for yy,v,c in zip(y,versions,classes):
    ax.text(.035,yy,f'v{v}',va='center',fontsize=10,fontweight='bold');ax.text(.19,yy,c,va='center',fontsize=9,color='#5a6070')
ax.set_xlim(-.04,.55);ax.set_ylim(-1,len(versions));ax.axis('off');ax.set_title('CausaMyelo validation lineage · evidence classes remain separated',loc='left',fontsize=16,fontweight='bold',pad=10)
ax.text(0,-.9,'Synthetic release gates validate software behavior only. Real/public data and external GPU backends never inherit synthetic biological claims.',fontsize=8.5,color='#606775')
save(fig,'01_release_evidence_atlas')

# 2 benchmark atlas selected real metrics from reports
vals=[];labs=[]
d=read('reports/history/v0.1.0_exit_criterion.json');labs+=['v0.1\nstate BA','v0.1\ntrajectory R²'];vals+=[d.get('population_reproduction',{}).get('value',np.nan),d.get('trajectory_reproduction',{}).get('value',np.nan)]
d=read('reports/history/v0.6.0_exit_criterion.json');labs+=['v0.6\nCAR-GMP gain'];vals+=[d.get('top3_portfolio_min_axis_gain_vs_best_baselines',np.nan)]
d=read('reports/history/v0.7.0_exit_criterion.json');labs+=['v0.7\nrouting gain'];vals+=[d.get('top3_mean_routing_gain_vs_best_baseline',np.nan)]
d=read('reports/history/v0.8.0_exit_criterion.json');labs+=['v0.8\nwhole-cell adv.'];vals+=[d.get('portfolio_comparison',{}).get('whole_cell_advantage',np.nan)]
d=read('reports/history/v0.9.0_exit_criterion.json');labs+=['v0.9\nspatial R²','v0.9\nR² gain'];vals+=[d.get('metrics',{}).get('spatial',{}).get('mean_r2',np.nan),d.get('metrics',{}).get('mean_r2_gain_vs_intrinsic',np.nan)]
fig,ax=plt.subplots(figsize=(10.5,4.5));x=np.arange(len(vals));bars=ax.bar(x,vals,color='#77839b',width=.68);ax.axhline(0,color='#b9bdc7',lw=.8);ax.set_xticks(x,labs);ax.set_ylabel('Reported release metric');ax.set_title('Selected historical software-validation metrics',loc='left',fontsize=15,fontweight='bold');ax.grid(axis='y',alpha=.18)
for b,v in zip(bars,vals):
    if np.isfinite(v):ax.text(b.get_x()+b.get_width()/2,v+(.02 if v>=0 else -.04),f'{v:.3f}',ha='center',va='bottom' if v>=0 else 'top',fontsize=8)
ax.text(.995,-.24,'Metrics have different definitions and are shown as a release atlas, not a common performance scale. All v0.x values are synthetic.',transform=ax.transAxes,ha='right',fontsize=8,color='#606775')
save(fig,'02_historical_benchmark_atlas')

# 3 data separation
items=['Bundled synthetic demos\nv0.1–v0.9','Real public reference\nGSE150344','Real longitudinal/prospective\nCycle 1','External Baker/IPD\nGPU/runtime']
state=[9,1,0,2]
fig,ax=plt.subplots(figsize=(9.8,4.4));bars=ax.bar(np.arange(4),state,color=['#8a90a1','#287f8e','#d7a04a','#7458a6'],width=.62);ax.set_xticks(np.arange(4),items);ax.set_ylabel('Connected assets / operational categories');ax.set_title('Stable platform data and execution separation',loc='left',fontsize=15,fontweight='bold');ax.grid(axis='y',alpha=.15)
for b,v in zip(bars,state):ax.text(b.get_x()+b.get_width()/2,v+.12,str(v),ha='center',fontweight='bold')
ax.text(.99,-.22,'External backends are counted as integrated smoke-tested categories, not completed neural inference.',transform=ax.transAxes,ha='right',fontsize=8,color='#606775')
save(fig,'03_data_execution_separation')

# 4 architecture
fig,ax=plt.subplots(figsize=(11,6));ax.axis('off')
cols=[('DATA',['Synthetic demos','GSE150344','Future longitudinal']),('MODELS',['State/clock/Virtual GMP','CAR-GMP / CAR-Fc','Therapeutics / spatial']),('GENAI',['NA-MPNN','PLACER','RFdiffusion/RFAA adapters']),('DESIGN',['Whole-cell reward','Pareto ranking','Candidate freeze']),('EVIDENCE',['Figures / reports','Provenance ledger','Strict v1 gate'])]
xs=np.linspace(.08,.92,len(cols));
for i,(head,rows) in enumerate(cols):
    x=xs[i];ax.text(x,.9,head,ha='center',fontsize=10,fontweight='bold',color='#3b4353')
    for j,r in enumerate(rows):
        y=.74-j*.18;rect=plt.Rectangle((x-.085,y-.055),.17,.11,facecolor='#f5f6f8',edgecolor='#c8ccd4',lw=1);ax.add_patch(rect);ax.text(x,y,r,ha='center',va='center',fontsize=8.5)
    if i<len(cols)-1:ax.annotate('',xy=(xs[i+1]-.095,.56),xytext=(x+.095,.56),arrowprops=dict(arrowstyle='->',lw=1.4,color='#6e7584'))
ax.text(.5,.08,'UI / API / projects / jobs / Docker / Slurm / publication export / GitHub CI',ha='center',fontsize=11,fontweight='bold')
ax.set_title('CausaMyelo v1.1.0 stable · integrated research-platform architecture',loc='left',fontsize=16,fontweight='bold')
save(fig,'04_stable_platform_architecture')

manifest=[]
for p in sorted(OUT.iterdir()):
    if p.is_file():manifest.append({'file':p.name,'bytes':p.stat().st_size})
(OUT/'figure_manifest.json').write_text(json.dumps({'release':'1.1.0','publication_grade':True,'png_dpi':600,'files':manifest},indent=2)+'\n')
print(json.dumps({'figures':len(manifest),'output':str(OUT)},indent=2))
