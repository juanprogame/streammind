"""Verifica la conexion: ping, version de MongoDB, colecciones e indices."""
from _conexion import get_db


def main():
    client, db = get_db()
    print("Ping:", client.admin.command("ping"))
    print("Version de MongoDB:", client.server_info()["version"])
    print("Base de datos:", db.name)
    for nombre in sorted(db.list_collection_names()):
        idx = [i["name"] for i in db[nombre].list_indexes() if i["name"] != "_id_"]
        try:
            vec = [f'{i["name"]} ({i.get("status")})' for i in db[nombre].list_search_indexes()]
        except Exception:
            vec = []
        print(f"- {nombre}: indices={idx} vectoriales={vec}")
    client.close()


if __name__ == "__main__":
    main()
