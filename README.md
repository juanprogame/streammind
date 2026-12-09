# StreamMind

Sistema RAG NoSQL sobre MongoDB Atlas (M0). Base de datos: `streammind`.

## Configuracion del entorno
1. `python -m venv .venv` y activarlo; luego `pip install -r requirements.txt`
2. Copiar `.env.example` a `.env` y completar `MONGODB_URI` y `GROQ_API_KEY`
3. `python scripts/check_connection.py`   (verifica la conexion)
4. `python scripts/init_db.py`            (colecciones, validators e indices clasicos)
5. `python scripts/create_search_indexes.py`  (3 indices vectoriales)
6. `python scripts/check_connection.py`   (de nuevo: lista colecciones e indices)
