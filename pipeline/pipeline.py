import sys
import pandas as pd

print("arguments", sys.argv)

month = int(sys.argv[1])

df = pd.DataFrame({
    "day": [1, 2],
    "num_passesngers": [4, 2],
    # "C": [5, 2]
})
df['month'] = month

print(df.head())

df.to_parquet(f"data_{month}.parquet")
print(f"hello pipeline, month = {month}")

