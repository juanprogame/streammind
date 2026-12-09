"""Crea los 3 indices de Atlas Vector Search (cupo maximo de M0: 3 indices de Atlas Search)."""
from pymongo.operations import SearchIndexModel
from _conexion import get_db
from schemas import VECTOR_INDEXES


def main():
    client, db = get_db()
    for col, nombre, definicion in VECTOR_INDEXES:
        ya = [i["name"] for i in db[col].list_search_indexes()]
        if nombre in ya:
            print(f"[=] {col}.{nombre} ya existe")
            continue
        db[col].create_search_index(
            SearchIndexModel(definition=definicion, name=nombre, type="vectorSearch"))
        print(f"[+] {col}.{nombre} creado (Atlas tarda unos segundos en dejarlo READY)")
    client.close()


if __name__ == "__main__":
    main()
