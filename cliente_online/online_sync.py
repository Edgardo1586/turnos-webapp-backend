import json, os, sqlite3, urllib.request, urllib.error
from datetime import datetime, timezone
from pathlib import Path

CONFIG = Path(__file__).with_name("config_online.json")


def expand(p):
    return os.path.expandvars(p.replace("/", os.sep))


def post_json(url, api_key, payload):
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(url, data=data, method="POST")
    req.add_header("Content-Type", "application/json")
    req.add_header("X-API-Key", api_key)
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode("utf-8"))


def table_names(con):
    return [r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'").fetchall()]


def read_all_records(db_path, module):
    con = sqlite3.connect(db_path)
    con.row_factory = sqlite3.Row
    items = []
    now = datetime.now(timezone.utc).isoformat()
    for table in table_names(con):
        rows = con.execute(f'SELECT * FROM "{table}"').fetchall()
        for row in rows:
            data = dict(row)
            pk = str(data.get("id") or data.get("key") or f"{table}_{len(items)+1}")
            items.append({"module": module, "table_name": table, "record_pk": pk, "data": data, "updated_at": data.get("updated_at") or now, "deleted": 0})
    con.close()
    return items


def push_all():
    cfg = json.loads(CONFIG.read_text(encoding="utf-8"))
    api_url = cfg["api_url"].rstrip("/")
    all_items = []
    for base in cfg["bases"]:
        db_path = expand(base["db_path"])
        if not os.path.exists(db_path):
            print(f"No existe base local: {db_path}")
            continue
        print(f"Leyendo {base['module']}: {db_path}")
        all_items.extend(read_all_records(db_path, base["module"]))
    # Subir en lotes para no saturar el servidor
    total = 0
    for i in range(0, len(all_items), 400):
        batch = all_items[i:i+400]
        resp = post_json(api_url + "/api/v1/sync/push", cfg["api_key"], {"client_id": cfg.get("client_id", "pc"), "items": batch})
        total += resp.get("upserted", 0)
        print("Subido lote", i//400 + 1, resp)
    print(f"Sincronización terminada. Registros enviados/actualizados: {total}")


if __name__ == "__main__":
    push_all()
