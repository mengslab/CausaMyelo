from pathlib import Path
import json,re
from fastapi.testclient import TestClient
from causamyelo.app_v110.api import app, ROOT

client=TestClient(app)

def _assets():
    return json.loads((ROOT/'frontend/dist/asset_manifest.json').read_text())

def test_frontend_has_no_external_runtime_dependency_and_uses_fingerprints():
    html=(ROOT/'frontend/dist/index.html').read_text()
    assert 'cdnjs.cloudflare.com' not in html
    assert 'unpkg.com' not in html
    a=_assets()
    assert f"/static/{a['react_asset']}" in html
    assert f"/static/{a['react_dom_asset']}" in html
    assert f"/static/{a['app_asset']}" in html
    assert (a['app_asset'].startswith('app-beta-') or a['app_asset'].startswith('app-rc-') or a['app_asset'].startswith('app-stable-'))

def test_fingerprinted_runtime_assets_are_served_with_no_store():
    a=_assets()
    for key,min_bytes in [('react_asset',5000),('react_dom_asset',50000),('app_asset',15000)]:
        r=client.get('/static/'+a[key])
        assert r.status_code==200 and len(r.content)>min_bytes
        assert 'no-store' in r.headers.get('cache-control','')
        assert r.headers.get('x-causamyelo-build') in ('1.1.0-beta','1.1.0-rc','1.1.0')

def test_html_is_no_store_and_has_staged_boot_diagnostics():
    r=client.get('/')
    html=r.text
    assert r.status_code==200
    assert 'no-store' in r.headers.get('cache-control','')
    assert 'CausaMyeloBootFail' in html
    assert '__CM_REACT_SCRIPT_LOADED__' in html
    assert '__CM_REACTDOM_SCRIPT_LOADED__' in html
    assert '__CM_APP_SCRIPT_LOADED__' in html
    assert '__CAUSAMYELO_APP_BUNDLE_EXECUTED__' in html
    assert '__CAUSAMYELO_REACT_RENDERED__' in html
    assert 'Application asset loaded but did not execute' in html

def test_frontend_diagnostics_endpoint_matches_manifest():
    a=_assets(); r=client.get('/api/frontend-diagnostics')
    assert r.status_code==200
    j=r.json()
    assert j['build'] in ('1.1.0-beta','1.1.0-rc','1.1.0')
    assert j['cache_policy']=='no-store'
    assert j['manifest']==a
    assert all(j['assets'][k]['exists'] for k in ('react_asset','react_dom_asset','app_asset'))

def test_app_bundle_sets_execution_and_render_markers():
    a=_assets(); text=(ROOT/'frontend/dist'/a['app_asset']).read_text()
    assert ("__CAUSAMYELO_APP_BUNDLE_EXECUTED__='1.1.0-beta'" in text or "__CAUSAMYELO_APP_BUNDLE_EXECUTED__='1.1.0-rc'" in text or "__CAUSAMYELO_APP_BUNDLE_EXECUTED__='1.1.0'" in text)
    assert '__CAUSAMYELO_REACT_RENDERED__=true' in text
    assert 'ReactDOM.render' in text
