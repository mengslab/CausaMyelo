from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

def test_run_sh_defaults_to_ui_and_has_headless_mode():
    t=(ROOT/'run.sh').read_text()
    assert 'HEADLESS=0' in t
    assert 'scripts/run_app.py' in t
    assert '--headless' in t

def test_v11_docs_boundary_present():
    assert (ROOT/'docs/v1.1/V110_ALPHA_UX.md').exists()
    assert (ROOT/'docs/v1.1/PUBLICATION_STUDIO.md').exists()
