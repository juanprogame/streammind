"""Busqueda vectorial de ejemplo sobre chunks (usa los datos de prueba de seed.py).
Uso: py scripts/consulta_vectorial.py "clutch en haven con jett"
Requiere que el indice vector_index este en estado READY."""
import sys

from _conexion import get_db
from seed import embed_texto

texto = " ".join(sys.argv[1:]) or "clutch en haven con jett"
client, db = get_db()
pipeline = [
    {"$vectorSearch": {"index": "vector_index", "path": "embedding", "queryVector": embed_texto(texto),
                       "numCandidates": 100, "limit": 5,
                       "filter": {"estrategia_chunking": "sentence-aware"}}},
    {"$project": {"_id": 0, "chunk_texto": 1, "tipo_doc": 1, "ts_inicio_seg": 1, "ts_fin_seg": 1,
                  "score": {"$meta": "vectorSearchScore"}}},
]
print(f"Consulta: {texto}\n")
for r in db.chunks.aggregate(pipeline):
    print(f"{r['score']:.3f} | {r['tipo_doc']} | {r.get('ts_inicio_seg')}-{r.get('ts_fin_seg')} s | {r['chunk_texto'][:90]}")
client.close()
