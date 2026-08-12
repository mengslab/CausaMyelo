from __future__ import annotations
from pathlib import Path
import csv, hashlib, json, mimetypes
from .base import GenAIArtifact, sha256_file

def collect_artifacts(run_dir:Path):
    arts=[]
    for f in sorted(run_dir.rglob('*')):
        if not f.is_file() or f.name.startswith('request') or f.name.startswith('command') or f.name.endswith('.log'):continue
        rel=f.relative_to(run_dir)
        ext=f.suffix.lower(); role='structure' if ext in ('.pdb','.cif','.mmcif') else 'sequence' if ext in ('.fa','.fasta') else 'scores' if ext in ('.csv','.npz','.json') else 'output'
        arts.append(GenAIArtifact('ART-'+hashlib.sha1(str(rel).encode()).hexdigest()[:10],role,str(rel),mimetypes.guess_type(str(f))[0],sha256_file(f),{'bytes':f.stat().st_size}))
    return arts

def fasta_sequences(run_dir:Path):
    out=[]
    for f in list(run_dir.rglob('*.fa'))+list(run_dir.rglob('*.fasta')):
        header=None; seq=[]
        for line in f.read_text(errors='ignore').splitlines():
            if line.startswith('>'):
                if header is not None:out.append({'file':str(f.relative_to(run_dir)),'header':header,'sequence':''.join(seq)})
                header=line[1:];seq=[]
            else:seq.append(line.strip())
        if header is not None:out.append({'file':str(f.relative_to(run_dir)),'header':header,'sequence':''.join(seq)})
    return out

def csv_summary(run_dir:Path):
    out=[]
    for f in run_dir.rglob('*.csv'):
        try:
            with f.open(newline='') as fh:
                rows=list(csv.DictReader(fh))
            out.append({'file':str(f.relative_to(run_dir)),'rows':len(rows),'columns':list(rows[0].keys()) if rows else []})
        except Exception:pass
    return out
