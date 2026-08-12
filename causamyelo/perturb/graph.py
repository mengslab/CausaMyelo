from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
import json
import numpy as np
import pandas as pd

DEFAULT_NODES = [
    "MPO","ROS","REDOX","IRE1A","XBP1","PERK","ATF4","CHOP","ATF6","NRF2",
    "AMPK","MTOR","MITO","LIPID","RESILIENCE","EXPANSION","DIFFERENTIATION"
]

DEFAULT_EDGES = [
    ("MPO","ROS",+0.80),("ROS","REDOX",-0.70),("REDOX","XBP1",+0.28),
    ("IRE1A","XBP1",+0.82),("XBP1","RESILIENCE",+0.55),("XBP1","EXPANSION",+0.30),
    ("ROS","PERK",+0.46),("PERK","ATF4",+0.72),("ATF4","CHOP",+0.58),
    ("CHOP","RESILIENCE",-0.62),("CHOP","EXPANSION",-0.42),("CHOP","DIFFERENTIATION",+0.18),
    ("ATF6","RESILIENCE",+0.34),("ATF6","XBP1",+0.18),("NRF2","REDOX",+0.48),
    ("NRF2","RESILIENCE",+0.30),("AMPK","MITO",+0.52),("AMPK","MTOR",-0.42),
    ("MTOR","LIPID",+0.38),("MITO","RESILIENCE",+0.44),("MITO","EXPANSION",+0.24),
    ("LIPID","RESILIENCE",-0.46),("LIPID","DIFFERENTIATION",+0.16),
    ("REDOX","RESILIENCE",+0.36),("RESILIENCE","EXPANSION",+0.58),
    ("RESILIENCE","DIFFERENTIATION",-0.22),("EXPANSION","DIFFERENTIATION",-0.16),
]

@dataclass
class SignedCausalGraph:
    nodes: list[str]
    edges: list[tuple[str,str,float]]

    @classmethod
    def default(cls) -> "SignedCausalGraph":
        return cls(DEFAULT_NODES.copy(), DEFAULT_EDGES.copy())

    @property
    def node_index(self) -> dict[str,int]:
        return {n:i for i,n in enumerate(self.nodes)}

    def adjacency(self) -> np.ndarray:
        idx=self.node_index
        A=np.zeros((len(self.nodes),len(self.nodes)),dtype=float)
        for a,b,w in self.edges:
            A[idx[a],idx[b]]=float(w)
        return A

    def propagate(self, direct: dict[str,float], steps:int=4, decay:float=0.55) -> dict[str,float]:
        """Signed multi-hop propagation used as a transparent causal-graph embedding.

        `direct` is an intervention stimulus by target node. Propagation is bounded and
        deliberately simple: this is a software adapter/benchmark, not a learned causal truth.
        """
        idx=self.node_index
        u=np.zeros(len(self.nodes),dtype=float)
        for n,v in direct.items():
            if n in idx: u[idx[n]] += float(v)
        A=self.adjacency()
        out=u.copy(); frontier=u.copy()
        for k in range(1,steps+1):
            frontier = frontier @ A
            out += (decay**k)*frontier
        out=np.tanh(out)
        return {n:float(out[i]) for i,n in enumerate(self.nodes)}

    def path_attribution(self, direct:dict[str,float], top_k:int=8) -> list[dict]:
        emb=self.propagate(direct)
        ranked=sorted(emb.items(),key=lambda kv:abs(kv[1]),reverse=True)[:top_k]
        return [{"node":n,"signed_effect":v} for n,v in ranked]

    def to_frame(self) -> pd.DataFrame:
        return pd.DataFrame(self.edges,columns=["source","target","weight"])

    def save(self,path:str|Path):
        path=Path(path); path.parent.mkdir(parents=True,exist_ok=True)
        path.write_text(json.dumps({"nodes":self.nodes,"edges":[list(e) for e in self.edges]},indent=2))

    @classmethod
    def load(cls,path:str|Path) -> "SignedCausalGraph":
        obj=json.loads(Path(path).read_text())
        return cls(list(obj["nodes"]),[(a,b,float(w)) for a,b,w in obj["edges"]])
