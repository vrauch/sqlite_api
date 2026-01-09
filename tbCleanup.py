from db import get_db
# db_path = "your.db"
conn = sqlite3.connect(db_path)
cur = conn.cursor()

# Clean shorter name fields: word-capitalized
cur.execute("SELECT rowid, Domain, \"Sub-Domain\" FROM Master28")
rows = cur.fetchall()

for rowid, domain, subdomain in rows:
    new_domain = clean_text(domain, sentence_case=False)
    new_subdomain = clean_text(subdomain, sentence_case=False)
    cur.execute("""
        UPDATE Master28
        SET Domain = ?, "Sub-Domain" = ?
        WHERE rowid = ?
    """, (new_domain, new_subdomain, rowid))

# Clean longer text columns in sentence case
cur.execute("""
    SELECT rowid, sd_description
    FROM SubDomain
""")
rows = cur.fetchall()

for rowid, desc in rows:
    new_desc = clean_text(desc, sentence_case=True)
    cur.execute("""
        UPDATE SubDomain
        SET sd_description = ?
        WHERE rowid = ?
    """, (new_desc, rowid))

conn.commit()
conn.close()
