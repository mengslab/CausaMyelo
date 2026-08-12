from pathlib import Path
import json
ROOT=Path(__file__).resolve().parents[1]

def test_gse150344_is_registered_as_state_not_longitudinal():
    r=json.loads((ROOT/'data/real/cycle1/public_reference/source_registry.json').read_text())
    assert r['geo_accession']=='GSE150344'
    assert r['geo_status']=='verified_public'
    assert 'not longitudinal' in r['truthfulness'].lower()
    reg=json.loads((ROOT/'data/real/registry.json').read_text())
    a=next(x for x in reg['assets'] if x['asset_id']=='PUB-GSE150344-GMP-STATE')
    assert a['domain']=='gmp_state'
    assert a['status']=='metadata_only'

def test_gse150344_does_not_replace_cycle1_longitudinal_input():
    cfg=json.loads((ROOT/'configs/cycle1.json').read_text())
    assert cfg['default_gmp_data'].endswith('gmp_longitudinal.csv')
