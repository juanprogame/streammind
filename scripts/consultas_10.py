"""Ejecuta las 10 consultas de prueba (seccion 6.2) sobre las 3 estrategias de chunking.

Uso:
    py scripts/consultas_10.py              (solo muestra resultados)
    py scripts/consultas_10.py --guardar    (ademas guarda cada ejecucion en la coleccion consultas)

Usa los datos de prueba de seed.py (vectores hash, NO un modelo real): sirve para demostrar el
protocolo (k = 5, numCandidates = 100, filtros y Hit@5 sobre el pasaje fuente), no como
resultados del experimento final. Requiere vector_index en estado READY.
"""
import sys
import time
from datetime import datetime

from seed import embed_texto

ESTRATEGIAS = ["fixed-size", "sentence-aware", "semantic"]
K = 5

# (n, consulta, filtros, pasajes esperados [(titulo contiene, frase inicial, frase final)])
CONSULTAS = [
    (1, "¿Cómo vencen al jefe final sin recibir daño?", {},
     [("Speedrun", "Para vencer al jefe final", "se puede terminar el combate rápido")]),
    (2, "¿Qué consejos dieron para mejorar la puntería en partidas competitivas?", {},
     [("Aprendiendo a jugar Jett", "damos consejos para mejorar la puntería", "sobre la mira y la sensibilidad"),
      ("Calentamiento de puntería", "Los consejos para mejorar la puntería", "cambiar de sensibilidad cada semana"),
      ("Cómo mejorar la puntería", "Hoy damos consejos", "en pocas semanas")]),
    (3, "¿Qué reglas hay sobre spam y mensajes repetidos en el chat?", {},
     [("Normas de la comunidad", "Regla 1", "de forma repetida")]),
    (4, "¿Cómo activo el modo solo suscriptores en mi chat?", {},
     [("solo suscriptores", "Paso 1", "aviso de modo solo suscriptores")]),
    (5, "¿Cuándo se habló de las suscripciones regaladas y el sorteo?", {},
     [("sorteo de suscripciones", "anunciamos el sorteo", "elegidas al azar")]),
    (6, "Explica la estrategia que usaron en el segundo tramo del speedrun", {},
     [("Speedrun", "En el segundo tramo", "para la última sala")]),
    (7, "What did the streamer say about the new patch changes?", {"idioma": "en"},
     [("New patch breakdown", "the new patch nerfs", "making the second round cheaper")]),
    (8, "¿Por qué sancionaron a un espectador durante la transmisión?", {},
     [("sanción a un espectador", "la moderadora sancionó", "diez minutos"),
      ("Normas de la comunidad", "Los moderadores pueden", "suspensión temporal de la cuenta")]),
    (9, "Resume lo que comentó la streamer de música sobre su equipo de audio", {},
     [("equipo de audio", "Después vino la pregunta", "menos de lo que la gente cree")]),
    (10, "Clips de 2026 donde celebran una victoria en un torneo",
     {"tipo_doc": "clip", "fecha_gte": datetime(2026, 1, 1)},
     [("victoria en el torneo universitario", None, None), ("título del torneo", None, None)]),
]


def filtro_atlas(estrategia, f):
    cond = [{"estrategia_chunking": {"$eq": estrategia}}]
    if "idioma" in f:
        cond.append({"idioma": {"$eq": f["idioma"]}})
    if "tipo_doc" in f:
        cond.append({"tipo_doc": {"$eq": f["tipo_doc"]}})
    if "fecha_gte" in f:
        cond.append({"fecha": {"$gte": f["fecha_gte"]}})
    return {"$and": cond}


def hit_en_top(top, pasajes, docs):
    """Hit@5: algun chunk del top-5 solapa con un pasaje fuente (definido por caracteres)."""
    for ch in top:
        doc = docs.get(ch["doc_id"])
        if not doc:
            continue
        texto = doc["contenido_texto"]
        ini_c = texto.find(ch["chunk_texto"])
        fin_c = ini_c + len(ch["chunk_texto"])
        for clave, a, b in pasajes:
            if clave.lower() not in doc["titulo"].lower():
                continue
            if a is None:
                return True
            pa = texto.find(a)
            pb = texto.find(b)
            if pa >= 0 and pb >= 0 and ini_c < pb + len(b) and fin_c > pa:
                return True
    return False


def ejecutar(buscar, cargar_docs, guardar=None):
    """buscar(vector, estrategia, filtros) -> lista de chunks (con score). Devuelve filas de resumen."""
    resumen = []
    for n, texto, filtros, pasajes in CONSULTAS:
        print(f"\n=== Consulta {n}: {texto}")
        vector = embed_texto(texto)
        for est in ESTRATEGIAS:
            t0 = time.time()
            top = buscar(vector, est, filtros)
            ms = int((time.time() - t0) * 1000)
            docs = cargar_docs({c["doc_id"] for c in top} | {None})
            hit = hit_en_top(top, pasajes, docs)
            tipos = sorted({c["tipo_doc"] for c in top})
            print(f"  [{est}] Hit@5 = {'SI' if hit else 'NO'} | tipos: {', '.join(tipos)} | {ms} ms")
            for i, c in enumerate(top, 1):
                tit = docs.get(c["doc_id"], {}).get("titulo", "?")[:42]
                ts = f"{c.get('ts_inicio_seg')}-{c.get('ts_fin_seg')}s" if "ts_inicio_seg" in c else "-"
                print(f"     {i}. {c['score']:.3f} | {c['tipo_doc']:8} | {ts:11} | {tit}")
            if guardar:
                guardar(n, texto, est, top, ms)
            resumen.append((n, est, hit))
    print("\n=== Resumen Hit@5 por estrategia")
    for est in ESTRATEGIAS:
        aciertos = sum(1 for _, e, h in resumen if e == est and h)
        print(f"  {est}: {aciertos}/{len(CONSULTAS)}")
    return resumen


def main():
    from _conexion import get_db
    client, db = get_db()

    def buscar(vector, est, filtros):
        pipeline = [
            {"$vectorSearch": {"index": "vector_index", "path": "embedding", "queryVector": vector,
                               "numCandidates": 100, "limit": K, "filter": filtro_atlas(est, filtros)}},
            {"$project": {"embedding": 0}},
            {"$addFields": {"score": {"$meta": "vectorSearchScore"}}},
        ]
        return list(db.chunks.aggregate(pipeline))

    def cargar_docs(ids):
        return {d["_id"]: d for d in db.documentos.find({"_id": {"$in": list(ids)}})}

    def guardar(n, texto, est, top, ms):
        u = db.usuarios.find_one({"username": "juan_dev"})
        ctx = []
        for c in top:
            e = {"chunk_id": c["_id"], "doc_id": c["doc_id"], "score": min(1.0, max(0.0, float(c["score"]))),
                 "estrategia_chunking": est}
            if "ts_inicio_seg" in c:
                e["ts_inicio_seg"], e["ts_fin_seg"] = c["ts_inicio_seg"], c["ts_fin_seg"]
            ctx.append(e)
        db.consultas.insert_one({"usuario_id": u["_id"], "texto": texto, "modo": "rag" if n == 6 else "vectorial",
                                 "estrategia_chunking": est, "k": K, "contexto_recuperado": ctx,
                                 "latencia_ms": ms, "fecha": datetime.utcnow()})

    ejecutar(buscar, cargar_docs, guardar if "--guardar" in sys.argv else None)
    client.close()


if __name__ == "__main__":
    main()
