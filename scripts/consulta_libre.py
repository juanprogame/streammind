
"""Realiza una consulta libre sobre los chunks de StreamMind.

Uso:
    py scripts/consulta_libre.py "Tu pregunta"
    py scripts/consulta_libre.py "Tu pregunta" --estrategia semantic
    py scripts/consulta_libre.py "Tu pregunta" --guardar
"""

import argparse
import time
from datetime import datetime

from _conexion import get_db
from seed import embed_texto

K = 5
ESTRATEGIAS = ["fixed-size", "sentence-aware", "semantic"]


def buscar(db, vector, estrategia):
    filtro = {
        "estrategia_chunking": {"$eq": estrategia}
    }

    pipeline = [
        {
            "$vectorSearch": {
                "index": "vector_index",
                "path": "embedding",
                "queryVector": vector,
                "numCandidates": 100,
                "limit": K,
                "filter": filtro
            }
        },
        {"$project": {"embedding": 0}},
        {
            "$addFields": {
                "score": {"$meta": "vectorSearchScore"}
            }
        }
    ]

    return list(db.chunks.aggregate(pipeline))


def mostrar_resultados(db, resultados):
    if not resultados:
        print("\nNo se encontraron resultados.")
        return

    ids = [c["doc_id"] for c in resultados]

    documentos = {
        d["_id"]: d
        for d in db.documentos.find({"_id": {"$in": ids}})
    }

    print("\nRESULTADOS DE LA BUSQUEDA")

    for i, chunk in enumerate(resultados, 1):
        documento = documentos.get(chunk["doc_id"], {})

        titulo = documento.get("titulo", "Sin titulo")
        texto = chunk.get("chunk_texto", "Sin texto")
        tipo = chunk.get("tipo_doc", "No definido")

        print(f"\n{i}. {titulo}")
        print(f"   Tipo: {tipo}")
        print(f"   Similitud: {chunk['score']:.4f}")

        if "ts_inicio_seg" in chunk:
            print(
                f"   Tiempo: {chunk['ts_inicio_seg']}"
                f" - {chunk.get('ts_fin_seg', '?')} segundos"
            )

        print(f"   Fragmento: {texto}")


def guardar_consulta(db, pregunta, estrategia, resultados, ms):
    usuario = db.usuarios.find_one({"username": "juan_dev"})

    if not usuario:
        print("\nNo se encontro el usuario juan_dev.")
        print("La consulta se ejecuto, pero no se guardo.")
        return

    contexto = []

    for c in resultados:
        elemento = {
            "chunk_id": c["_id"],
            "doc_id": c["doc_id"],
            "score": min(1.0, max(0.0, float(c["score"]))),
            "estrategia_chunking": estrategia
        }

        if "ts_inicio_seg" in c:
            elemento["ts_inicio_seg"] = c["ts_inicio_seg"]
            elemento["ts_fin_seg"] = c["ts_fin_seg"]

        contexto.append(elemento)

    registro = {
        "usuario_id": usuario["_id"],
        "texto": pregunta,
        "modo": "vectorial",
        "estrategia_chunking": estrategia,
        "k": K,
        "contexto_recuperado": contexto,
        "latencia_ms": ms,
        "fecha": datetime.utcnow()
    }

    db.consultas.insert_one(registro)

    print("\nConsulta guardada en MongoDB.")


def main():
    parser = argparse.ArgumentParser(
        description="Realizar consultas libres en StreamMind"
    )

    parser.add_argument(
        "pregunta",
        help="Pregunta que deseas buscar"
    )

    parser.add_argument(
        "--estrategia",
        choices=ESTRATEGIAS,
        default="semantic"
    )

    parser.add_argument(
        "--guardar",
        action="store_true"
    )

    args = parser.parse_args()

    client, db = get_db()

    try:
        print("Pregunta:", args.pregunta)
        print("Estrategia:", args.estrategia)

        vector = embed_texto(args.pregunta)

        inicio = time.time()

        resultados = buscar(
            db,
            vector,
            args.estrategia
        )

        ms = int((time.time() - inicio) * 1000)

        mostrar_resultados(db, resultados)

        print(f"\nTiempo de busqueda: {ms} ms")

        if args.guardar:
            guardar_consulta(
                db,
                args.pregunta,
                args.estrategia,
                resultados,
                ms
            )

    finally:
        client.close()


if __name__ == "__main__":
    main()
