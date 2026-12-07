cat > seed.py <<'EOF'
import os, psycopg2
from werkzeug.security import generate_password_hash

con = psycopg2.connect(
    host=os.getenv("DB_HOST", "localhost"), dbname=os.getenv("DB_NAME", "hth"),
    user=os.getenv("DB_USER", "postgres"), password=os.environ["DB_PASSWORD"],
    sslmode=os.getenv("DB_SSLMODE", "prefer"))
cur = con.cursor()
for org in ("Apex Motors", "Zenith Cars"):
    cur.execute("INSERT INTO organizaciones(nombre) VALUES (%s) ON CONFLICT DO NOTHING", (org,))
    cur.execute("SELECT id FROM organizaciones WHERE nombre=%s", (org,))
    oid = cur.fetchone()[0]
    slug = org.split()[0].lower()
    for rol in ("admin", "capturista", "lector"):
        cur.execute(
            "INSERT INTO usuarios(org_id,email,password_hash,rol) VALUES (%s,%s,%s,%s) "
            "ON CONFLICT DO NOTHING",
            (oid, f"{rol}@{slug}.test", generate_password_hash("Prueba123!"), rol))
con.commit()
EOF