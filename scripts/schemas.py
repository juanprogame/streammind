"""Reglas de schema validation de las 10 colecciones (seccion 4.2 del documento)."""

NUM = ["double", "int", "long", "decimal"]


def vector(n):
    return {"bsonType": "array", "minItems": n, "maxItems": n, "items": {"bsonType": "double"}}


def schema(required, properties, extra=None):
    s = {"bsonType": "object", "required": required, "properties": properties}
    if extra:
        s.update(extra)
    return {"$jsonSchema": s}


ID = {"bsonType": "objectId"}
STR = {"bsonType": "string"}
DATE = {"bsonType": "date"}
INT0 = {"bsonType": "int", "minimum": 0}
IDIOMA = {"enum": ["es", "en"]}
UNIT = {"bsonType": NUM, "minimum": 0, "maximum": 1}

VALIDATORS = {
    "documentos": schema(
        ["tipo", "titulo", "idioma", "fecha", "fuente", "contenido_texto", "metadatos"],
        {
            "tipo": {"enum": ["vod", "clip", "articulo"]},
            "titulo": {"bsonType": "string", "minLength": 1, "maxLength": 200},
            "idioma": IDIOMA,
            "fecha": DATE,
            "fuente": STR,
            "duracion_seg": {"bsonType": "int", "minimum": 1},
            "contenido_texto": {"bsonType": "string", "minLength": 1},
            "metadatos": {
                "bsonType": "object",
                "required": ["autor", "categoria", "etiquetas"],
                "properties": {
                    "autor": STR,
                    "canal_id": ID,
                    "canal_nombre": STR,
                    "categoria": {
                        "bsonType": "object",
                        "required": ["categoria_id", "nombre"],
                        "properties": {"categoria_id": ID, "nombre": STR},
                    },
                    "etiquetas": {"bsonType": "array", "maxItems": 20, "items": STR},
                    "vod_origen": {
                        "bsonType": "object",
                        "required": ["doc_id", "ts_inicio_seg", "ts_fin_seg"],
                        "properties": {"doc_id": ID, "ts_inicio_seg": INT0, "ts_fin_seg": INT0},
                    },
                },
            },
            "eventos": {
                "bsonType": "array",
                "maxItems": 50,
                "items": {
                    "bsonType": "object",
                    "required": ["tipo", "ts_seg"],
                    "properties": {
                        "tipo": {"enum": ["raid", "encuesta", "prediccion"]},
                        "ts_seg": INT0,
                        "detalle": STR,
                    },
                },
            },
            "miniatura": {
                "bsonType": "object",
                "required": ["imagen_id", "ruta"],
                "properties": {"imagen_id": ID, "ruta": STR},
            },
            "imagenes": {"bsonType": "array", "maxItems": 12, "items": ID},
            "fecha_ingesta": DATE,
        },
    ),
    "chunks": schema(
        ["doc_id", "chunk_index", "estrategia_chunking", "chunk_texto", "embedding",
         "modelo", "idioma", "fecha", "tipo_doc"],
        {
            "doc_id": ID,
            "chunk_index": INT0,
            "estrategia_chunking": {"enum": ["fixed-size", "sentence-aware", "semantic"]},
            "chunk_texto": {"bsonType": "string", "minLength": 1},
            "ts_inicio_seg": INT0,
            "ts_fin_seg": INT0,
            "num_tokens": {"bsonType": "int", "minimum": 1},
            "embedding": vector(384),
            "modelo": STR,
            "idioma": IDIOMA,
            "fecha": DATE,
            "tipo_doc": {"enum": ["vod", "clip", "articulo"]},
            "canal_id": ID,
            "categoria_id": ID,
            "fecha_ingesta": DATE,
        },
    ),
    "imagenes": schema(
        ["tipo", "ruta_archivo", "embedding", "modelo", "fecha_ingesta"],
        {
            "doc_id": ID,
            "canal_id": ID,
            "tipo": {"enum": ["miniatura", "fotograma", "emote", "avatar", "banner"]},
            "ruta_archivo": STR,
            "ts_seg": INT0,
            "descripcion": STR,
            "etiquetas": {"bsonType": "array", "maxItems": 20, "items": STR},
            "fuente": STR,
            "licencia": STR,
            "embedding": vector(512),
            "modelo": STR,
            "fecha_ingesta": DATE,
        },
        {"anyOf": [{"required": ["doc_id"]}, {"required": ["canal_id"]}]},
    ),
    "canales": schema(
        ["slug", "nombre", "idioma", "propietario", "categoria_principal",
         "embedding_perfil", "modelo", "fecha_creacion"],
        {
            "slug": STR,
            "nombre": STR,
            "descripcion": STR,
            "idioma": IDIOMA,
            "etiquetas": {"bsonType": "array", "maxItems": 15, "items": STR},
            "propietario": {
                "bsonType": "object",
                "required": ["usuario_id", "username"],
                "properties": {"usuario_id": ID, "username": STR},
            },
            "categoria_principal": {
                "bsonType": "object",
                "required": ["categoria_id", "nombre"],
                "properties": {"categoria_id": ID, "nombre": STR},
            },
            "seguidores_total": {"bsonType": "int", "minimum": 0},
            "ultimos_documentos": {
                "bsonType": "array",
                "maxItems": 10,
                "items": {
                    "bsonType": "object",
                    "required": ["doc_id", "tipo", "titulo", "fecha"],
                    "properties": {"doc_id": ID, "tipo": STR, "titulo": STR, "fecha": DATE},
                },
            },
            "embedding_perfil": vector(384),
            "modelo": STR,
            "fecha_creacion": DATE,
        },
    ),
    "categorias": schema(
        ["slug", "nombre", "tipo", "activa"],
        {
            "slug": STR,
            "nombre": STR,
            "tipo": {"enum": ["juego", "tema", "ayuda"]},
            "descripcion": STR,
            "activa": {"bsonType": "bool"},
            "fecha_creacion": DATE,
        },
    ),
    "usuarios": schema(
        ["username", "correo", "rol", "idioma", "fecha_registro"],
        {
            "username": {"bsonType": "string", "pattern": "^[a-z0-9_]{3,25}$"},
            "correo": STR,
            "rol": {"enum": ["espectador", "streamer", "moderador"]},
            "idioma": IDIOMA,
            "fecha_registro": DATE,
            "preferencias": {
                "bsonType": "object",
                "properties": {
                    "categorias_favoritas": {"bsonType": "array", "items": ID},
                    "idioma_resultados": IDIOMA,
                    "notificaciones": {"bsonType": "bool"},
                },
            },
            "historial_consultas": {
                "bsonType": "array",
                "maxItems": 20,
                "items": {
                    "bsonType": "object",
                    "required": ["consulta_id", "texto", "modo", "fecha"],
                    "properties": {"consulta_id": ID, "texto": STR, "modo": STR, "fecha": DATE},
                },
            },
        },
    ),
    "mensajes_chat": schema(
        ["doc_id", "ts_seg", "autor", "texto", "tipo", "fecha"],
        {
            "doc_id": ID,
            "ts_seg": INT0,
            "autor": {
                "bsonType": "object",
                "required": ["usuario_id", "username"],
                "properties": {
                    "usuario_id": ID,
                    "username": STR,
                    "color": STR,
                    "insignias": {"bsonType": "array", "maxItems": 10, "items": STR},
                },
            },
            "texto": {"bsonType": "string", "minLength": 1, "maxLength": 500},
            "emotes": {"bsonType": "array", "maxItems": 20, "items": STR},
            "tipo": {"enum": ["mensaje", "suscripcion", "donacion", "sistema"]},
            "moderado": {"bsonType": "bool"},
            "fecha": DATE,
        },
    ),
    "seguimientos": schema(
        ["usuario_id", "canal_id", "desde", "tier", "notificaciones"],
        {
            "usuario_id": ID,
            "canal_id": ID,
            "desde": DATE,
            "tier": {"bsonType": "int", "minimum": 0, "maximum": 3},
            "notificaciones": {"bsonType": "bool"},
        },
    ),
    "consultas": schema(
        ["usuario_id", "texto", "modo", "fecha"],
        {
            "usuario_id": ID,
            "texto": STR,
            "modo": {"enum": ["vectorial", "texto", "imagen", "canales", "rag"]},
            "estrategia_chunking": STR,
            "k": {"bsonType": "int", "minimum": 1, "maximum": 10},
            "contexto_recuperado": {
                "bsonType": "array",
                "maxItems": 10,
                "items": {
                    "bsonType": "object",
                    "required": ["chunk_id", "doc_id", "score"],
                    "properties": {
                        "chunk_id": ID,
                        "doc_id": ID,
                        "score": {"bsonType": NUM, "minimum": 0, "maximum": 1},
                        "estrategia_chunking": STR,
                        "ts_inicio_seg": INT0,
                        "ts_fin_seg": INT0,
                    },
                },
            },
            "respuesta": STR,
            "latencia_ms": {"bsonType": "int", "minimum": 0},
            "fecha": DATE,
        },
    ),
    "evaluaciones": schema(
        ["id_consulta", "modelo_eval", "fecha"],
        {
            "id_consulta": ID,
            "estrategia_chunking": STR,
            "ground_truth": STR,
            "faithfulness": UNIT,
            "answer_relevancy": UNIT,
            "context_recall": UNIT,
            "modelo_eval": STR,
            "fecha": DATE,
        },
    ),
}

# 17 indices clasicos (seccion 4.1): (coleccion, nombre, claves, opciones)
INDEXES = [
    ("documentos", "idx_fecha_idioma", [("fecha", 1), ("idioma", 1)], {}),
    ("documentos", "idx_texto", [("contenido_texto", "text")],
     {"default_language": "spanish", "language_override": "idioma"}),
    ("documentos", "idx_canal_fecha", [("metadatos.canal_id", 1), ("fecha", -1)], {}),
    ("documentos", "idx_categoria_fecha", [("metadatos.categoria.categoria_id", 1), ("fecha", -1)], {}),
    ("chunks", "idx_doc_estrategia_chunk",
     [("doc_id", 1), ("estrategia_chunking", 1), ("chunk_index", 1)], {"unique": True}),
    ("imagenes", "idx_doc", [("doc_id", 1)],
     {"partialFilterExpression": {"doc_id": {"$exists": True}}}),
    ("imagenes", "idx_canal_tipo", [("canal_id", 1), ("tipo", 1)],
     {"partialFilterExpression": {"canal_id": {"$exists": True}}}),
    ("canales", "idx_slug", [("slug", 1)], {"unique": True}),
    ("canales", "idx_propietario", [("propietario.usuario_id", 1)], {"unique": True}),
    ("categorias", "idx_slug", [("slug", 1)], {"unique": True}),
    ("usuarios", "idx_username", [("username", 1)], {"unique": True}),
    ("usuarios", "idx_correo", [("correo", 1)], {"unique": True}),
    ("mensajes_chat", "idx_doc_ts", [("doc_id", 1), ("ts_seg", 1)], {}),
    ("seguimientos", "idx_usuario_canal", [("usuario_id", 1), ("canal_id", 1)], {"unique": True}),
    ("seguimientos", "idx_canal_desde", [("canal_id", 1), ("desde", -1)], {}),
    ("consultas", "idx_usuario_fecha", [("usuario_id", 1), ("fecha", -1)], {}),
    ("evaluaciones", "idx_consulta", [("id_consulta", 1)], {"unique": True}),
]

# 3 indices de Atlas Vector Search (seccion 4.1)
VECTOR_INDEXES = [
    ("chunks", "vector_index", {"fields": [
        {"type": "vector", "path": "embedding", "numDimensions": 384, "similarity": "cosine"},
        {"type": "filter", "path": "estrategia_chunking"},
        {"type": "filter", "path": "idioma"},
        {"type": "filter", "path": "fecha"},
        {"type": "filter", "path": "tipo_doc"},
        {"type": "filter", "path": "canal_id"},
        {"type": "filter", "path": "categoria_id"},
    ]}),
    ("imagenes", "vector_index_img", {"fields": [
        {"type": "vector", "path": "embedding", "numDimensions": 512, "similarity": "cosine"},
        {"type": "filter", "path": "tipo"},
        {"type": "filter", "path": "doc_id"},
        {"type": "filter", "path": "canal_id"},
    ]}),
    ("canales", "vector_index_canales", {"fields": [
        {"type": "vector", "path": "embedding_perfil", "numDimensions": 384, "similarity": "cosine"},
        {"type": "filter", "path": "idioma"},
        {"type": "filter", "path": "categoria_principal.categoria_id"},
    ]}),
]
