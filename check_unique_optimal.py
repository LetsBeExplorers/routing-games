import pandas as pd

# B and C only; A is the same games as B's baseline
df = pd.concat([pd.read_csv("results/experiment_b.csv", low_memory=False),
                pd.read_csv("results/experiment_c.csv", low_memory=False)])

df = df[df.skipped.astype(str) != "True"]
optimal = pd.to_numeric(df.ratio) <= 1 + 1e-9
unique = pd.to_numeric(df.num_ne) == 1

print("optimal:", optimal.mean())
print("unique:", unique.mean())
print("both:", (optimal & unique).mean())