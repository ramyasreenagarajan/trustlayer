import re
import sqlite3
import sys
from pathlib import Path

import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")
con = sqlite3.connect("data/dashboard/trustlayer.db")
for block in re.split(r"(?m)^-- name: ", Path("docs/queries.sql").read_text(encoding="utf-8"))[1:]:
    name, _, q = block.partition("\n")
    print(f"\n=== {name} ===")
    print(pd.read_sql_query(q, con).to_string(index=False))