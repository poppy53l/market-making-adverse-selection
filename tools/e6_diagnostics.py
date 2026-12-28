"""Descriptive dependence diagnostic on saved E6 paths; not a coverage study."""
from pathlib import Path
from publication_io import require, write_json
import json
import numpy as np
from market_making import phase7_runner as runner
from market_making.randomness import RandomStreams

root = Path(__file__).resolve().parents[1]
plan = runner.load_plan("full")
cells = [c for c in plan["cells"] if c["experiment"]=="E6"]
require(plan["seed"]==620001 and {c["group"] for c in cells}=={40}, "E6 mapping")
require(RandomStreams.from_seed(620001,4000000).draw(30)==RandomStreams.from_seed(620001,4000000).draw(100)[:30], "Stream prefix")
influences,labels = [],[]
for cell in cells:
    data = runner.load_cell("full",cell)
    for metric,index,scale in (("inventory",3,1),("markout",1,.001),("wealth",2,.001)):
        values = data[:,index]*scale
        influences.append((values-values.mean())**2)
        labels.append(f"{cell['id']}/{metric}/T{cell['horizon']}/{cell['arm']}")
cor = np.corrcoef(influences)
offdiag = cor[np.triu_indices(len(cor),1)]
result = {"classification":"Exploratory descriptive dependence diagnostic on unchanged saved paths",
          "coverage_experiment":False,"new_primary_simulations":False,
          "seed":620001,"group":40,"address":"4000000+r","replications":9000,
          "prefix_check":"passed","influence_labels":labels,
          "correlation_matrix":cor.tolist(),
          "off_diagonal_summary":{"minimum":float(offdiag.min()),"median":float(np.median(offdiag)),
                                  "maximum":float(offdiag.max())},
          "interpretation":"Dependence is measured, not an explanation that removes marginal exclusions or estimates nominal coverage."}
write_json(root/"qa/e6-dependence.json", result)
print(json.dumps(result["off_diagonal_summary"]))
