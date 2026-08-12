from pathlib import Path
import json
from PIL import Image
from causamyelo.app_v110.api import ROOT
from causamyelo.app_v110.publication import export_gse150344_reference_figure


def test_publication_bundle_complete(tmp_path):
    r=export_gse150344_reference_figure(ROOT,tmp_path)
    b=Path(r['bundle_path'])
    required=['GSE150344_GMP_state_reference.svg','GSE150344_GMP_state_reference.pdf','GSE150344_GMP_state_reference_600dpi.png','source_data.csv','figure_spec.json','caption.txt','provenance.json','manifest.json']
    assert all((b/x).exists() and (b/x).stat().st_size>0 for x in required)
    spec=json.loads((b/'figure_spec.json').read_text()); assert spec['synthetic_embedding_used'] is False
    prov=json.loads((b/'provenance.json').read_text()); assert prov['accession']=='GSE150344'; assert prov['platform_validation_status']=='NOT_VALIDATED'


def test_publication_png_is_high_resolution(tmp_path):
    r=export_gse150344_reference_figure(ROOT,tmp_path)
    p=Path(r['bundle_path'])/'GSE150344_GMP_state_reference_600dpi.png'
    im=Image.open(p)
    assert im.size[0] >= 3500 and im.size[1] >= 4000
