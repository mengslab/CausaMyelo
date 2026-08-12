from __future__ import annotations
from pathlib import Path
import json, math, hashlib
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages


def _sha(p):
    h=hashlib.sha256();
    with open(p,'rb') as f:
        for c in iter(lambda:f.read(1024*1024),b''):h.update(c)
    return h.hexdigest()

def _save(fig,base):
    base=Path(base); fig.savefig(base.with_suffix('.svg'),bbox_inches='tight'); fig.savefig(base.with_suffix('.pdf'),bbox_inches='tight'); fig.savefig(base.with_name(base.name+'_600dpi.png'),dpi=600,bbox_inches='tight'); plt.close(fig)
    return [base.with_suffix('.svg'),base.with_suffix('.pdf'),base.with_name(base.name+'_600dpi.png')]

def export_gallery(root, session):
    root=Path(root); sid=session['session_id']; out=root/'workspace/figures'/sid; out.mkdir(parents=True,exist_ok=True)
    rows=(session.get('evaluation') or {}).get('candidates',[])
    files=[]
    # 1 Pareto landscape
    fig,ax=plt.subplots(figsize=(6.6,5.4)); x=[r['therapeutic_state_score'] for r in rows]; y=[r['structure_score'] for r in rows]; sizes=[80+360*(1-r['inflammatory_liability']) for r in rows]
    ax.scatter(x,y,s=sizes,alpha=.78,edgecolors='white',linewidth=.8); 
    for r,xx,yy in zip(rows,x,y):
        if r['pareto_optimal'] or r['candidate_id']==session.get('selected_candidate_id'): ax.text(xx,yy,r['candidate_id'].replace('THER-GEN-','T'),fontsize=7,ha='left',va='bottom')
    ax.set_xlabel('Virtual GMP therapeutic-state score');ax.set_ylabel('Structure / molecular evaluation score');ax.set_title('Integrated therapeutic design · Pareto landscape');ax.grid(alpha=.18);files+=_save(fig,out/'01_pareto_landscape')
    # 2 whole-cell objective comparison
    top=rows[:6]; metrics=['expansion','lineage_fidelity','differentiated_function','antigen_routing_score','resilience','manufacturing_fitness']
    fig,ax=plt.subplots(figsize=(7.2,5.6)); mat=np.array([[r[m] for m in metrics] for r in top]); im=ax.imshow(mat,aspect='auto',vmin=0,vmax=1);ax.set_xticks(range(len(metrics)),[m.replace('_','\n') for m in metrics],fontsize=7);ax.set_yticks(range(len(top)),[r['candidate_id'].replace('THER-GEN-','T') for r in top],fontsize=8);ax.set_title('Top candidates · whole-cell objective matrix');fig.colorbar(im,ax=ax,label='Predicted score');files+=_save(fig,out/'02_objective_matrix')
    # 3 candidate comparison bars
    fig,ax=plt.subplots(figsize=(7.2,4.8)); labels=[r['candidate_id'].replace('THER-GEN-','T') for r in top]; vals=[r['whole_cell_reward'] for r in top]; ax.bar(labels,vals);ax.set_ylabel('Weighted whole-cell reward');ax.set_title('Candidate comparison');ax.tick_params(axis='x',labelrotation=30);files+=_save(fig,out/'03_candidate_comparison')
    # 4 liabilities vs benefit
    fig,ax=plt.subplots(figsize=(6.6,5.3)); risk=[(r['inflammatory_liability']+r['off_target_liability'])/2 for r in rows]; benefit=[r['whole_cell_reward'] for r in rows]; ax.scatter(risk,benefit,s=90);ax.set_xlabel('Mean predicted liability');ax.set_ylabel('Whole-cell reward');ax.set_title('Benefit–liability design space');ax.grid(alpha=.18);files+=_save(fig,out/'04_benefit_liability')
    # 5 workflow/evidence schematic
    fig,ax=plt.subplots(figsize=(8.2,3.8));ax.axis('off');steps=['GSE150344\nGMP state','CAR/CAR-Fc\nconditioning','Baker GenAI /\nstructure','Virtual GMP\nwhole-cell reward','Pareto\nselection','Candidate\nfreeze'];xs=np.linspace(.07,.93,len(steps))
    for i,(xx,label) in enumerate(zip(xs,steps)):
        ax.text(xx,.55,label,ha='center',va='center',fontsize=9,bbox=dict(boxstyle='round,pad=.55',fc='white',ec='0.55'))
        if i<len(steps)-1:ax.annotate('',xy=(xs[i+1]-.065,.55),xytext=(xx+.065,.55),arrowprops=dict(arrowstyle='->',lw=1.2,color='0.4'))
    ax.text(.5,.15,'Real state anchor + computational design catalogs; biological validation remains separate',ha='center',fontsize=8);ax.set_title('CausaMyelo v1.1.0 · integrated design provenance');files+=_save(fig,out/'05_workflow_provenance')
    manifest={'release':'1.1.0','session_id':sid,'figures':[{'path':str(p.relative_to(root)),'sha256':_sha(p),'bytes':p.stat().st_size} for p in files],'dpi':600,'formats':['SVG','PDF','PNG'],'source':'session evaluation values','truthfulness':'Figures visualize computational/reference data and do not imply biological validation.'}
    (out/'gallery_manifest.json').write_text(json.dumps(manifest,indent=2,sort_keys=True));return {'bundle_ref':str(out.relative_to(root)),'manifest_ref':str((out/'gallery_manifest.json').relative_to(root)),'figure_count':5,'file_count':len(files)+1}
