"""Crea las 10 colecciones con schema validation estricta y los 17 indices clasicos.
Es idempotente: se puede ejecutar varias veces."""
from _conexion import get_db
from schemas import VALIDATORS, INDEXES


def main():
    client, db = get_db()
    existentes = set(db.list_collection_names())
    for nombre, validator in VALIDATORS.items():
        if nombre in existentes:
            db.command("collMod", nombre, validator=validator,
                       validationLevel="strict", validationAction="error")
            print(f"[=] {nombre}: validador actualizado")
        else:
            db.create_collection(nombre, validator=validator,
                                 validationLevel="strict", validationAction="error")
            print(f"[+] {nombre}: coleccion creada")
    for col, nombre, claves, opciones in INDEXES:
        db[col].create_index(claves, name=nombre, **opciones)
        print(f"[i] {col}.{nombre}")
    print(f"Listo: {len(VALIDATORS)} colecciones y {len(INDEXES)} indices clasicos.")
    client.close()


if __name__ == "__main__":
    main()
