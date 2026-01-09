import pandas as pd
from fuzzywuzzy import fuzz
import sqlite3

# connect to E2CAF
con = sqlite3.connect("E2CAF.db")

# pull reference lists
domains = pd.read_sql("SELECT domain_name FROM Domain", con)["domain_name"].tolist()
subs = pd.read_sql("SELECT subdomain_name FROM SubDomain", con)["subdomain_name"].tolist()
caps = pd.read_sql("SELECT capability_name FROM Capability", con)["capability_name"].tolist()

# read the extracted data
df = pd.read_csv("Extracted_Use_Case_Data.csv")   # or df_staging if already in memory

def fuzzy_match(x, ref_list):
    if not isinstance(x, str): return None
    scores = [(item, fuzz.token_sort_ratio(x, item)) for item in ref_list]
    best = max(scores, key=lambda t: t[1])
    return best[0] if best[1] >= 80 else None

df["domain_name"] = df["domain_name"].apply(lambda x: fuzzy_match(x, domains))
df["subdomain_name"] = df["subdomain_name"].apply(lambda x: fuzzy_match(x, subs))
df["capability_name"] = df["capability_name"].apply(lambda x: fuzzy_match(x, caps))

df.to_sql("UseCaseImportStaging", con, if_exists="append", index=False)

print(f"{len(df)} rows inserted into UseCaseImportStaging")