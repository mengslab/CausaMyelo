from __future__ import annotations
from pathlib import Path
from datetime import datetime, timezone
import hashlib, json
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

from .theme import THEME


def sha256(path: Path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''): h.update(b)
    return h.hexdigest()


def _read_json(path: Path, default=None):
    try: return json.loads(path.read_text())
    except Exception: return {} if default is None else default


def _bundle_manifest(bundle: Path):
    files=[]
    for p in sorted(bundle.iterdir()):
        if p.is_file() and p.name!='manifest.json': files.append({'name':p.name,'bytes':p.stat().st_size,'sha256':sha256(p)})
    out={'files':files,'created_at':datetime.now(timezone.utc).isoformat()}
    (bundle/'manifest.json').write_text(json.dumps(out,indent=2,sort_keys=True))
    return out


def export_gse150344_reference_figure(root: str|Path, export_root: str|Path, project_id='gse150344-reference', preset='publication', title=None):
    root=Path(root); export_root=Path(export_root); export_root.mkdir(parents=True,exist_ok=True)
    stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    bundle=export_root/f'GSE150344_GMP_state_reference_{stamp}'
    bundle.mkdir(parents=True,exist_ok=True)
    sample=pd.read_csv(root/'data/real/gmp_reference/sample_map.csv')
    meta=_read_json(root/'data/real/gmp_reference/GSE150344.metadata.json')
    status=_read_json(root/'reports/v1.0/reference/reference_status.json')
    metrics=_read_json(root/'models/gmp_reference/reference_metrics.json',{})
    transfer=_read_json(root/'models/gmp_reference/expanded_transfer_summary.json',{})
    confusion_path=root/'models/gmp_reference/fresh_holdout_confusion_matrix.csv'
    conf=pd.read_csv(confusion_path,index_col=0) if confusion_path.exists() else None

    c=THEME['semantic_colors']
    plt.rcParams.update({'font.family':THEME['publication']['font_family'],'font.size':8.5,'axes.titlesize':9.5,'axes.labelsize':8.5,
                         'xtick.labelsize':7.5,'ytick.labelsize':7.5,'legend.fontsize':7.5,'pdf.fonttype':42,'ps.fonttype':42})
    fig=plt.figure(figsize=(7.2,8.2), constrained_layout=False)
    gs=fig.add_gridspec(3,2,height_ratios=[1.05,1.15,1.2],hspace=.48,wspace=.38,left=.09,right=.96,top=.93,bottom=.07)
    axA=fig.add_subplot(gs[0,:]); axA.axis('off')
    axB=fig.add_subplot(gs[1,0]); axC=fig.add_subplot(gs[1,1]); axD=fig.add_subplot(gs[2,:])
    fig.suptitle(title or 'GSE150344 real GMP-state reference and transfer layer',x=.09,ha='left',y=.975,fontsize=13,fontweight='bold',color=c['ink'])
    fig.text(.09,.948,'CausaMyelo v1.1.0 · real public reference metadata; expanded cells held out from reference fitting',ha='left',fontsize=8,color=c['muted'])

    # A workflow schematic based strictly on registered GEO sample identities / roles.
    axA.text(-.01,1.02,'A',transform=axA.transAxes,fontsize=12,fontweight='bold',va='top')
    x0=.02; y=.48; w=.13; h=.34; gap=.025
    fresh=sample[sample['role'].astype(str).str.contains('fresh',case=False,na=False)]
    if fresh.empty: fresh=sample[sample['label']!='SCF/2i expanded bone marrow cell']
    order=['HSC','GMP','MEP','CMP','CLP']
    for i,lab in enumerate(order):
        x=x0+i*(w+gap)
        box=FancyBboxPatch((x,y),w,h,boxstyle='round,pad=0.012,rounding_size=.018',transform=axA.transAxes,facecolor='#EAF2F8',edgecolor=c['real'],linewidth=1)
        axA.add_patch(box); axA.text(x+w/2,y+h*.60,lab,ha='center',va='center',transform=axA.transAxes,fontweight='bold',color=c['ink'])
        gsm=sample.loc[sample.label==lab,'gsm']
        axA.text(x+w/2,y+h*.30,(gsm.iloc[0] if len(gsm) else ''),ha='center',va='center',transform=axA.transAxes,fontsize=6.8,color=c['muted'])
    axA.text(.39,.25,'fresh HSPCs → reference fit',transform=axA.transAxes,ha='center',fontsize=7.5,color=c['real'])
    axA.add_patch(FancyArrowPatch((.77,.65),(.83,.65),transform=axA.transAxes,arrowstyle='-|>',mutation_scale=11,color=c['ink'],linewidth=1))
    box=FancyBboxPatch((.84,.48),.14,.34,boxstyle='round,pad=0.012,rounding_size=.018',transform=axA.transAxes,facecolor='#F1ECF8',edgecolor=c['generative'],linewidth=1.2)
    axA.add_patch(box); axA.text(.91,.68,'SCF/2i',ha='center',va='center',transform=axA.transAxes,fontweight='bold',color=c['ink'])
    axA.text(.91,.56,'expanded cells',ha='center',va='center',transform=axA.transAxes,fontsize=7,color=c['ink'])
    axA.text(.91,.40,'held-out transfer query',ha='center',va='top',transform=axA.transAxes,fontsize=7,color=c['generative'])

    # B sample roles
    axB.text(-.20,1.05,'B',transform=axB.transAxes,fontsize=12,fontweight='bold',va='top')
    roles=['Fresh reference','Held-out query']; vals=[5,1]
    axB.barh(roles,vals,color=[c['real'],c['generative']],height=.55)
    axB.set_xlim(0,5.5); axB.set_xlabel('GEO samples'); axB.set_title('Reference design',loc='left',fontweight='bold')
    axB.spines[['top','right','left']].set_visible(False); axB.grid(axis='x',color='#E8EDF1',linewidth=.7); axB.set_axisbelow(True)
    for i,v in enumerate(vals): axB.text(v+.08,i,str(v),va='center',fontsize=8,color=c['ink'])

    # C real model outputs if available; otherwise explicit materialization state
    axC.text(-.20,1.05,'C',transform=axC.transAxes,fontsize=12,fontweight='bold',va='top')
    axC.set_title('GMP-state transfer',loc='left',fontweight='bold')
    if transfer and transfer.get('top1_distribution'):
        dist=transfer['top1_distribution']; labs=list(dist); vals=[dist[x] for x in labs]
        cols=[c['real'] if x=='GMP' else '#BFC9D3' for x in labs]
        axC.barh(labs,vals,color=cols,height=.62); axC.set_xlim(0,max(1,max(vals)*1.1)); axC.set_xlabel('Expanded-cell top-1 fraction')
        axC.spines[['top','right','left']].set_visible(False); axC.grid(axis='x',color='#E8EDF1',linewidth=.7); axC.set_axisbelow(True)
    else:
        axC.axis('off')
        axC.add_patch(FancyBboxPatch((.05,.16),.9,.66,boxstyle='round,pad=.02',transform=axC.transAxes,facecolor='#FAFBFC',edgecolor=c['line']))
        axC.text(.10,.69,'Real processed H5 not materialized',transform=axC.transAxes,fontweight='bold',color=c['ink'],fontsize=8.8,va='center')
        axC.text(.10,.49,'The interface uses verified GEO metadata now.\nAfter Fetch + Build, this panel becomes the real\nheld-out expanded-cell transfer distribution.',transform=axC.transAxes,color=c['muted'],fontsize=7.2,linespacing=1.45,va='center')
        axC.text(.10,.24,'No synthetic embedding is substituted.',transform=axC.transAxes,color=c['failure'],fontsize=7.4,fontweight='bold',va='center')

    # D status / boundary
    axD.text(-.035,1.05,'D',transform=axD.transAxes,fontsize=12,fontweight='bold',va='top')
    axD.axis('off'); axD.set_title('Evidence boundary and readiness',loc='left',fontweight='bold',pad=7)
    rows=[
        ('Dataset','GSE150344','REAL PUBLIC REFERENCE',c['real']),
        ('Organism',str(meta.get('organism','Mus musculus')),'REGISTERED',c['real']),
        ('Reference scope','HSC · GMP · MEP · CMP · CLP','FRESH HSPC FIT',c['validated']),
        ('Transfer query','SCF/2i-expanded cells','HELD OUT FROM FIT',c['generative']),
        ('Reference model',('Frozen real reference built' if status.get('reference_model_built') else 'Real H5/model not built'),('BUILT' if status.get('reference_model_built') else 'DATA NOT MATERIALIZED'),c['pending']),
        ('Longitudinal model','No longitudinal GMP dataset','LOCKED',c['failure']),
        ('Platform validation','CausaMyelo','NOT VALIDATED',c['failure']),
    ]
    y0=.88
    for i,(k,v,badge,bc) in enumerate(rows):
        yy=y0-i*.115
        axD.text(.02,yy,k,transform=axD.transAxes,fontsize=7.5,color=c['muted'],va='center')
        axD.text(.22,yy,str(v),transform=axD.transAxes,fontsize=7.8,color=c['ink'],va='center',fontweight='bold' if i in (0,4,6) else 'normal')
        axD.text(.98,yy,badge,transform=axD.transAxes,fontsize=6.8,color='white',ha='right',va='center',bbox=dict(boxstyle='round,pad=.28',facecolor=bc,edgecolor='none'))
        if i<len(rows)-1: axD.plot([.02,.98],[yy-.055,yy-.055],transform=axD.transAxes,color='#EDF1F4',lw=.8)
    axD.text(.02,.04,'GSE150344 is cross-sectional. This figure does not claim temporal, donor-holdout, prospective CAR-GMP, or therapeutic validation.',transform=axD.transAxes,fontsize=7,color=c['muted'])

    for fmt in ('svg','pdf'):
        fig.savefig(bundle/f'GSE150344_GMP_state_reference.{fmt}',bbox_inches='tight')
    fig.savefig(bundle/'GSE150344_GMP_state_reference_600dpi.png',dpi=600,bbox_inches='tight')
    plt.close(fig)

    source=sample.copy(); source['source_accession']='GSE150344'; source.to_csv(bundle/'source_data.csv',index=False)
    spec={'figure_id':'GSE150344_GMP_STATE_REFERENCE','preset':preset,'panels':{
        'A':'GEO sample/reference-transfer design','B':'reference vs held-out sample counts','C':'held-out transfer distribution if real model is built, otherwise materialization status','D':'evidence/readiness boundary'},
        'theme':THEME,'data_status':'real_public_metadata_plus_real_model_outputs_if_present','synthetic_embedding_used':False}
    (bundle/'figure_spec.json').write_text(json.dumps(spec,indent=2,sort_keys=True))
    caption=('GSE150344 real GMP-state reference/transfer layer. Fresh HSC, GMP, MEP, CMP and CLP populations define the reference; '
             'SCF/2i-expanded cells are reserved as a held-out transfer query. GSE150344 is cross-sectional and does not constitute longitudinal, donor-holdout, prospective CAR-GMP or therapeutic validation.')
    (bundle/'caption.txt').write_text(caption+'\n')
    provenance={'accession':'GSE150344','project_id':project_id,'metadata_file':'data/real/gmp_reference/GSE150344.metadata.json',
                'sample_map_file':'data/real/gmp_reference/sample_map.csv','reference_status':status,'reference_metrics_present':bool(metrics),
                'expanded_transfer_present':bool(transfer),'platform_validation_status':'NOT_VALIDATED','generated_at':datetime.now(timezone.utc).isoformat()}
    (bundle/'provenance.json').write_text(json.dumps(provenance,indent=2,sort_keys=True))
    manifest=_bundle_manifest(bundle)
    return {'bundle_name':bundle.name,'bundle_path':str(bundle),'files':manifest['files'],'relative_url':f'/exports/{bundle.name}/'}
