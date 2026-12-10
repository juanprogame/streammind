"""Carga datos de PRUEBA en las 10 colecciones de StreamMind para poder practicar consultas.

Uso:
    py scripts/seed.py            (falla si las colecciones ya tienen datos)
    py scripts/seed.py --reset    (borra el contenido de las colecciones y vuelve a cargar)

Los embeddings NO vienen de un modelo real: se generan con una funcion hash de palabras
(embed_texto) para que las busquedas vectoriales de prueba den resultados coherentes.
Para la ingesta real se reemplazan por sentence-transformers / CLIP.
"""
import hashlib
import math
import re
import sys
import unicodedata
from datetime import datetime, timedelta

from bson import ObjectId

from _conexion import get_db

MODELO_TXT = "seed-hash-384 (datos de prueba)"
MODELO_IMG = "seed-hash-512 (datos de prueba)"
UMBRAL_SEMANTICO = 0.05
STOP = set("el la los las un una unos unas de del al y o en con por para que se es su sus a lo como mas pero muy ya".split())


def embed_texto(texto, dim=384):
    """Vector normalizado a partir de las palabras del texto (solo para pruebas)."""
    t = unicodedata.normalize("NFKD", texto.lower())
    t = "".join(c for c in t if not unicodedata.combining(c))
    v = [0.0] * dim
    for w in re.findall(r"[a-z0-9]+", t):
        if w in STOP or len(w) < 3:
            continue
        h = int(hashlib.md5(w.encode()).hexdigest(), 16)
        v[h % dim] += 1.0 if (h >> 20) % 2 == 0 else -1.0
    n = math.sqrt(sum(x * x for x in v)) or 1.0
    return [round(x / n, 6) for x in v]


def coseno(a, b):
    return sum(x * y for x, y in zip(a, b))


def d(y, m, dia, h=0, mi=0):
    return datetime(y, m, dia, h, mi)


def build():
    oid = ObjectId
    ingesta = d(2026, 12, 9, 10)

    # ---------- categorias ----------
    cat = {}
    categorias = []
    for slug, nombre, tipo, desc in [
        ("valorant", "Valorant", "juego", "Shooter táctico 5 contra 5"),
        ("minecraft", "Minecraft", "juego", "Construcción y supervivencia"),
        ("cocina", "Cocina", "tema", "Recetas y cocina en vivo"),
        ("musica", "Música", "tema", "Covers, sesiones y producción"),
        ("charlas", "Charlas", "tema", "Conversaciones con la comunidad"),
        ("speedrun", "Speedrun", "tema", "Carreras contra reloj en videojuegos"),
        ("centro-de-ayuda", "Centro de ayuda", "ayuda", "Artículos de soporte de la plataforma"),
    ]:
        cat[slug] = oid()
        categorias.append({"_id": cat[slug], "slug": slug, "nombre": nombre, "tipo": tipo,
                           "descripcion": desc, "activa": True, "fecha_creacion": d(2025, 6, 1)})
    cnom = {c["_id"]: c["nombre"] for c in categorias}

    # ---------- usuarios ----------
    usr = {}
    usuarios = []
    for k, rol, idioma, dia in [
        ("ana_gamer", "streamer", "es", 2), ("carlos_cocina", "streamer", "es", 3),
        ("luisa_music", "streamer", "es", 4), ("mateo_mc", "streamer", "es", 5),
        ("leo_speed", "streamer", "es", 6), ("nico_fps", "streamer", "es", 7),
        ("jules_en", "streamer", "en", 8),
        ("sofia_v", "espectador", "es", 9), ("juan_dev", "espectador", "es", 10),
        ("camila_r", "espectador", "es", 11), ("diego_01", "espectador", "en", 12),
        ("mod_laura", "moderador", "es", 13),
    ]:
        usr[k] = oid()
        usuarios.append({"_id": usr[k], "username": k, "correo": f"{k}@ejemplo.com", "rol": rol,
                         "idioma": idioma, "fecha_registro": d(2025, 7, dia),
                         "preferencias": {"categorias_favoritas": [cat["valorant"], cat["musica"]],
                                          "idioma_resultados": idioma, "notificaciones": True},
                         "historial_consultas": []})
    uidx = {u["username"]: u for u in usuarios}

    # ---------- canales ----------
    can = {}
    canales = []
    for k, nombre, owner, catk, idioma, desc, tags in [
        ("anaplays", "AnaPlays", "ana_gamer", "valorant", "es", "Partidas competitivas de Valorant y tutoriales de agentes", ["valorant", "competitivo", "tutoriales"]),
        ("cocina_carlos", "Cocina con Carlos", "carlos_cocina", "cocina", "es", "Recetas colombianas y técnicas de cocina en directo", ["cocina", "recetas", "colombiana"]),
        ("luisa_live", "Luisa Live", "luisa_music", "musica", "es", "Covers acústicos, sesiones de música en vivo y charla sobre equipo de audio", ["música", "acústico", "covers", "audio"]),
        ("mateo_builds", "Mateo Builds", "mateo_mc", "minecraft", "es", "Granjas, redstone y construcciones en Minecraft", ["minecraft", "redstone", "construcción"]),
        ("leo_speedruns", "Leo Speedruns", "leo_speed", "speedrun", "es", "Speedruns de juegos de aventura y estrategias de jefes finales", ["speedrun", "aventura", "jefes"]),
        ("nico_fps", "Nico FPS", "nico_fps", "valorant", "es", "Consejos de puntería y entrenamiento para shooters competitivos", ["shooter", "puntería", "entrenamiento"]),
        ("jules_en", "Jules Plays", "jules_en", "valorant", "en", "English streams about Valorant patches, agents and ranked play", ["valorant", "patch", "ranked"]),
    ]:
        can[k] = oid()
        canales.append({"_id": can[k], "slug": k.replace("_", "-"), "nombre": nombre, "descripcion": desc,
                        "idioma": idioma, "etiquetas": tags,
                        "propietario": {"usuario_id": usr[owner], "username": owner},
                        "categoria_principal": {"categoria_id": cat[catk], "nombre": cnom[cat[catk]]},
                        "seguidores_total": 0, "ultimos_documentos": [],
                        "embedding_perfil": embed_texto(desc + " " + " ".join(tags)),
                        "modelo": MODELO_TXT, "fecha_creacion": d(2025, 6, 15)})
    cidx = {c["_id"]: c for c in canales}

    # ---------- documentos ----------
    defs = [
        ("v1", "vod", "Ranked hasta Inmortal: noche de clutch", "es", "anaplays", "valorant", d(2026, 10, 20, 21), "whisper-audio-propio", 7200, ["valorant", "ranked", "clutch"],
         "Hoy empezamos la clasificatoria en Valorant con el objetivo de llegar a Inmortal. En la segunda partida en Haven logramos un clutch uno contra cuatro con Jett. Hablamos de la economía de la ronda y de cuándo conviene hacer eco. También repasamos un consejo de puntería: mantener la mira a la altura de la cabeza y disparar en ráfagas cortas. Cerramos la noche con una racha de cinco victorias seguidas."),
        ("v2", "vod", "Aprendiendo a jugar Jett desde cero", "es", "anaplays", "valorant", d(2026, 10, 27, 20), "whisper-audio-propio", 5400, ["valorant", "jett", "tutorial"],
         "En este directo explico las habilidades de Jett una por una. El impulso aéreo sirve para escapar y tomar ángulos agresivos. Practicamos el control de retroceso del arma en el campo de tiro y damos consejos para mejorar la puntería: bajar la sensibilidad y apuntar siempre a la altura de la cabeza. Respondo preguntas del chat sobre la mira y la sensibilidad."),
        ("v3", "vod", "Receta de bandeja paisa en vivo", "es", "cocina_carlos", "cocina", d(2026, 11, 3, 18), "whisper-audio-propio", 6300, ["cocina", "bandeja paisa", "receta"],
         "Preparamos una bandeja paisa completa con frijoles, arroz, chicharrón y arepa. El truco para el chicharrón crocante es secar bien la panceta antes de freírla. Mostramos cómo cocinar los frijoles con plátano verde y hogao. Al final servimos el plato y probamos todo con el chat."),
        ("v4", "vod", "Sesión acústica de covers", "es", "luisa_live", "musica", d(2026, 11, 10, 19), "sintetico", 4800, ["música", "acústico", "covers"],
         "Esta noche tocamos covers acústicos pedidos por la comunidad. Comenzamos con una balada tranquila en guitarra. Después hicimos un cover improvisado de una canción pop en versión bossa nova. Agradecemos las donaciones y las canciones sugeridas en el chat."),
        ("v5", "vod", "Construyendo una granja automática en Minecraft", "es", "mateo_builds", "minecraft", d(2026, 11, 17, 17), "whisper-audio-propio", 6900, ["minecraft", "redstone", "granja"],
         "Construimos una granja automática de hierro usando redstone y golems. Explicamos cómo funcionan los observadores y los pistones. Tuvimos un fallo con el circuito de la tolva y lo depuramos en directo. Terminamos la granja y contamos cuánto hierro produce por hora."),
        ("v6", "vod", "Speedrun any% de aventura: jefe final sin daño", "es", "leo_speedruns", "speedrun", d(2026, 10, 29, 16), "whisper-audio-propio", 5400, ["speedrun", "jefe final", "aventura"],
         "Empezamos el speedrun any% de un juego de aventura con el objetivo de bajar de la hora y media. En el primer tramo seguimos la ruta clásica y saltamos los diálogos para ahorrar tiempo. En el segundo tramo usamos un atajo por las cuevas que evita dos combates opcionales. La estrategia del segundo tramo es acumular velocidad con saltos encadenados y guardar la habilidad de impulso para la última sala. Llegamos al jefe final con la vida completa. Para vencer al jefe final sin recibir daño hay que respetar la fase de fuego: el jefe lanza tres oleadas y se esquivan moviéndose hacia el lado opuesto al brazo que brilla. Luego viene la fase del escudo, donde solo se le puede golpear cuando baja la guardia después de cada embestida. Si se repite el patrón de la embestida cuatro veces, el escudo se rompe y se puede terminar el combate rápido. Terminamos la carrera con un tiempo de una hora y veintiocho minutos. Revisamos el vídeo para ver dónde se perdieron segundos."),
        ("v7", "vod", "Calentamiento de puntería antes de ranked", "es", "anaplays", "valorant", d(2026, 11, 5, 20), "whisper-audio-propio", 3600, ["valorant", "puntería", "calentamiento"],
         "Antes de entrar a partidas competitivas hacemos un calentamiento de puntería de quince minutos. Los consejos para mejorar la puntería son mantener la mira a la altura de la cabeza y no perseguir al enemigo con el ratón. También ayuda practicar el control de ráfagas cortas en el campo de tiro. Un consejo más para la puntería: no cambiar de sensibilidad cada semana."),
        ("v8", "vod", "Cómo mejorar la puntería en shooters competitivos", "es", "nico_fps", "valorant", d(2026, 11, 12, 19), "whisper-audio-propio", 5100, ["shooter", "puntería", "entrenamiento"],
         "Hoy damos consejos para mejorar la puntería en partidas competitivas de cualquier shooter. Primero, ajusta la sensibilidad para que un giro completo del cuerpo ocupe media alfombrilla. Segundo, entrena el seguimiento de objetivos en mapas de práctica durante diez minutos diarios. Tercero, calibra la mira con una posición neutra y deja de mirar el suelo. Con estos consejos de puntería se mejora la precisión en partidas competitivas en pocas semanas."),
        ("v9", "vod", "Aniversario del canal: sorteo de suscripciones regaladas", "es", "luisa_live", "charlas", d(2026, 11, 19, 19), "whisper-audio-propio", 7200, ["aniversario", "sorteo", "suscripciones"],
         "Celebramos el aniversario del canal con una charla con la comunidad. Repasamos los mejores momentos del año y agradecemos a los suscriptores. A mitad del directo anunciamos el sorteo de suscripciones regaladas para quienes llevan más tiempo en el chat. Para participar había que escribir la palabra clave en el chat antes de que terminara la cuenta regresiva. El sorteo de las suscripciones regaladas lo ganaron tres personas elegidas al azar. Después de entregar los premios volvimos a tocar canciones pedidas."),
        ("v10", "vod", "New patch breakdown: agent changes and economy", "en", "jules_en", "valorant", d(2026, 11, 26, 22), "whisper-audio-propio", 4200, ["valorant", "patch", "ranked"],
         "Today we break down the new patch and what it changes for ranked play. The streamer explains that the new patch nerfs the dash ability of two agents. The new patch changes also rework the economy, making the second round cheaper. We test the patch changes in a custom game to see how they feel. Overall the streamer thinks the new patch makes the game more tactical. Chat asks about the map rotation and we cover that at the end."),
        ("v11", "vod", "Charla con la comunidad: sanción a un espectador", "es", "anaplays", "charlas", d(2026, 12, 1, 20), "whisper-audio-propio", 5400, ["charla", "sanción", "moderación"],
         "Hoy hicimos un directo de charla con la comunidad antes de jugar. A mitad del directo la moderadora sancionó a un espectador por enviar spam y mensajes repetidos en el chat. La sanción fue un tiempo de espera de diez minutos según las normas de la comunidad. Explicamos por qué se sancionó al espectador y recordamos las reglas del chat. Después respondimos preguntas sobre el siguiente torneo y cerramos el directo."),
        ("v12", "vod", "Música en vivo y charla sobre mi equipo de audio", "es", "luisa_live", "musica", d(2026, 12, 3, 21), "whisper-audio-propio", 6000, ["música", "equipo de audio", "donaciones"],
         "Arrancamos el directo saludando al chat y contando cómo nos fue en la semana. Después vino la pregunta más repetida de la noche, el equipo de audio. Mi equipo de audio es una interfaz de audio de dos canales y un micrófono condensador. El micrófono condensador va con filtro antipop y brazo articulado para evitar ruidos. Para monitorear uso unos audífonos cerrados conectados a la interfaz de audio. El equipo de audio completo costó menos de lo que la gente cree. Luego pasamos a las donaciones y agradecimos a quienes apoyaron el canal. Las donaciones de esta noche se usarán para comprar cuerdas nuevas. Por último tocamos tres canciones acústicas pedidas por el chat. La primera canción fue una balada y la segunda una versión lenta de un tema pop."),
        ("v13", "vod", "Torneo universitario de Valorant: la gran final", "es", "anaplays", "valorant", d(2026, 11, 24, 18), "whisper-audio-propio", 9000, ["valorant", "torneo", "final"],
         "Hoy jugamos la gran final del torneo universitario de Valorant. Empezamos perdiendo la primera serie por poco. Cambiamos la estrategia en el mapa Haven y remontamos la ronda de desempate. Ganamos el torneo en la última ronda y el equipo celebra la victoria. Cerramos con la entrega del trofeo."),
        ("c1", "clip", "Clutch 1v4 en Haven", "es", "anaplays", "valorant", d(2026, 10, 20, 23), "whisper-audio-propio", 45, ["valorant", "clutch", "haven"],
         "Quedamos solos contra cuatro en Haven. Usamos el impulso de Jett para flanquear al equipo rival. Eliminamos a los cuatro y ganamos la ronda. El chat explota de emoción."),
        ("c2", "clip", "El truco para el chicharrón crocante", "es", "cocina_carlos", "cocina", d(2026, 11, 3, 21), "whisper-audio-propio", 50, ["cocina", "chicharrón", "truco"],
         "Para un chicharrón bien crocante hay que secar la panceta con papel. Después se fríe primero a fuego bajo y luego se sube la temperatura. El secreto es no mover la panceta durante los primeros minutos. Queda dorado y crujiente."),
        ("c3", "clip", "Cover improvisado en vivo", "es", "luisa_live", "musica", d(2026, 11, 10, 21), "whisper-audio-propio", 55, ["música", "cover", "bossa nova"],
         "Un espectador pidió una canción pop y la convertimos en bossa nova. Cambiamos los acordes sobre la marcha. El resultado sorprendió a todos en el chat."),
        ("c4", "clip", "Fallo épico con la redstone", "es", "mateo_builds", "minecraft", d(2026, 11, 17, 20), "whisper-audio-propio", 40, ["minecraft", "redstone", "fail"],
         "El circuito de redstone se rompe y la tolva se llena de objetos. Los golems quedan atrapados en la granja. Nos reímos y arreglamos el fallo."),
        ("c5", "clip", "Celebramos la victoria en el torneo universitario", "es", "anaplays", "valorant", d(2026, 11, 24, 20), "whisper-audio-propio", 50, ["valorant", "torneo", "victoria"],
         "Ganamos la final del torneo y todo el equipo celebra la victoria. El chat explota de emoción y los compañeros se abrazan. Levantamos el trofeo del torneo en directo."),
        ("c6", "clip", "El equipo celebra el título del torneo", "es", "nico_fps", "valorant", d(2026, 12, 2, 20), "whisper-audio-propio", 45, ["shooter", "torneo", "celebración"],
         "Ganamos el torneo regional y el equipo celebra la victoria a gritos. Subimos al podio y recibimos el premio del torneo."),
        ("c7", "clip", "Celebración de victoria en un torneo local", "es", "anaplays", "valorant", d(2025, 12, 20, 20), "whisper-audio-propio", 40, ["valorant", "torneo", "victoria"],
         "Este clip es de un torneo local de hace un año. Ganamos la final y celebramos la victoria con el chat."),
        ("a1", "articulo", "Cómo activar las notificaciones de un canal", "es", None, "centro-de-ayuda", d(2026, 9, 20), "manual", None, ["ayuda", "notificaciones", "seguir"],
         "Para recibir avisos cuando un canal inicia directo debes seguirlo. Entra al canal y pulsa el botón de seguir. Luego activa la campana de notificaciones. Puedes elegir recibir avisos solo de directos o también de clips nuevos."),
        ("a2", "articulo", "Cómo crear un clip de tu directo", "es", None, "centro-de-ayuda", d(2026, 9, 22), "manual", None, ["ayuda", "clips", "streamer"],
         "Los clips guardan un momento de entre treinta y sesenta segundos de un directo. Durante la emisión pulsa el botón de clip para marcar el momento. El clip queda asociado al directo original con su minuto exacto. Puedes compartirlo desde la página de tu canal."),
        ("a3", "articulo", "Normas de la comunidad: spam y moderación del chat", "es", None, "centro-de-ayuda", d(2026, 9, 25), "manual", None, ["ayuda", "moderación", "chat", "spam"],
         "Las normas del chat existen para mantener un trato respetuoso entre espectadores. Regla 1: no se permite el spam ni enviar mensajes repetidos más de tres veces seguidas. Regla 2: no se permiten enlaces sospechosos ni publicidad sin autorización. Regla 3: se prohíbe el acoso, los insultos y la discriminación hacia otros espectadores. Regla 4: no se permite escribir todo en mayúsculas de forma repetida. Los moderadores pueden eliminar mensajes, aplicar un tiempo de espera o expulsar usuarios. Las faltas repetidas pueden llevar a una suspensión temporal de la cuenta. Puedes reportar un mensaje desde el menú del chat."),
        ("a4", "articulo", "How to report a problem with a stream", "en", None, "centro-de-ayuda", d(2026, 9, 28), "manual", None, ["help", "report", "support"],
         "If a stream has a technical problem you can report it from the player. Open the menu and choose report a problem. Describe the issue, for example audio out of sync or low quality. Our team reviews every report within two days."),
        ("a5", "articulo", "Cómo activar el modo solo suscriptores en tu chat", "es", None, "centro-de-ayuda", d(2026, 9, 30), "manual", None, ["ayuda", "chat", "suscriptores", "configuración"],
         "El modo solo suscriptores limita quién puede escribir en tu chat durante el directo. Paso 1: abre el panel de control de tu canal. Paso 2: entra en la sección de configuración del chat. Paso 3: activa la opción modo solo suscriptores. Paso 4: guarda los cambios con el botón confirmar. Paso 5: verifica que el chat muestre el aviso de modo solo suscriptores. Para desactivarlo repite los mismos pasos y apaga la opción."),
    ]
    doc = {x[0]: oid() for x in defs}
    documentos = []
    imagen_miniatura = {}
    for key, tipo, titulo, idioma, ck, catk, fecha, fuente, dur, tags, texto in defs:
        autor = cidx[can[ck]]["propietario"]["username"] if ck else "equipo-streammind"
        meta = {"autor": autor, "categoria": {"categoria_id": cat[catk], "nombre": cnom[cat[catk]]}, "etiquetas": tags}
        if ck:
            meta["canal_id"] = can[ck]
            meta["canal_nombre"] = cidx[can[ck]]["nombre"]
        dd = {"_id": doc[key], "tipo": tipo, "titulo": titulo, "idioma": idioma, "fecha": fecha, "fuente": fuente,
              "contenido_texto": texto, "metadatos": meta, "fecha_ingesta": ingesta}
        if dur:
            dd["duracion_seg"] = dur
        if tipo == "vod":
            imagen_miniatura[key] = oid()
            dd["eventos"] = [{"tipo": "raid", "ts_seg": int(dur * 0.4), "detalle": "Raid de un canal amigo"},
                             {"tipo": "encuesta", "ts_seg": int(dur * 0.7), "detalle": "Encuesta del chat"}]
        documentos.append(dd)
    didx = {x["_id"]: x for x in documentos}
    for k, vk, a, b in [("c1", "v1", 3120, 3165), ("c2", "v3", 2210, 2260), ("c3", "v4", 1500, 1555),
                        ("c4", "v5", 4020, 4060), ("c5", "v13", 8200, 8250)]:
        didx[doc[k]]["metadatos"]["vod_origen"] = {"doc_id": doc[vk], "ts_inicio_seg": a, "ts_fin_seg": b}

    # ---------- imagenes ----------
    imagenes = []
    for vk, imid in imagen_miniatura.items():
        x = didx[doc[vk]]
        desc = "Miniatura de " + x["titulo"]
        imagenes.append({"_id": imid, "doc_id": doc[vk], "canal_id": x["metadatos"]["canal_id"], "tipo": "miniatura",
                         "ruta_archivo": f"imagenes/miniaturas/{vk}.jpg", "descripcion": desc,
                         "etiquetas": x["metadatos"]["etiquetas"], "fuente": "propia", "licencia": "uso académico",
                         "embedding": embed_texto(desc + " " + " ".join(x["metadatos"]["etiquetas"]), 512),
                         "modelo": MODELO_IMG, "fecha_ingesta": ingesta})
        x["miniatura"] = {"imagen_id": imid, "ruta": f"imagenes/miniaturas/{vk}.jpg"}
        x["imagenes"] = [imid]
    for ck, c in can.items():
        desc = f"Avatar del canal {cidx[c]['nombre']}"
        imagenes.append({"_id": oid(), "canal_id": c, "tipo": "avatar", "ruta_archivo": f"imagenes/avatares/{ck}.png",
                         "descripcion": desc, "etiquetas": cidx[c]["etiquetas"], "fuente": "propia", "licencia": "uso académico",
                         "embedding": embed_texto(desc + " " + " ".join(cidx[c]["etiquetas"]), 512),
                         "modelo": MODELO_IMG, "fecha_ingesta": ingesta})
    for nombre, desc, ck in [("gg", "Emote de victoria gg para el chat de valorant", "anaplays"),
                             ("clutch", "Emote de clutch con un agente de valorant", "anaplays"),
                             ("hogao", "Banner con plato de bandeja paisa y hogao", "cocina_carlos")]:
        imagenes.append({"_id": oid(), "canal_id": can[ck], "tipo": "emote" if ck == "anaplays" else "banner",
                         "ruta_archivo": f"imagenes/{nombre}.png", "descripcion": desc, "etiquetas": [nombre],
                         "fuente": "propia", "licencia": "uso académico", "embedding": embed_texto(desc, 512),
                         "modelo": MODELO_IMG, "fecha_ingesta": ingesta})

    # ---------- chunks: 3 estrategias para TODOS los documentos ----------
    chunks = []

    def add_chunk(x, idx, estrategia, ini_c, fin_c):
        texto_doc = x["contenido_texto"]
        trozo = texto_doc[ini_c:fin_c].strip()
        c = {"_id": oid(), "doc_id": x["_id"], "chunk_index": idx, "estrategia_chunking": estrategia,
             "chunk_texto": trozo, "num_tokens": max(1, len(trozo.split())), "embedding": embed_texto(trozo),
             "modelo": MODELO_TXT, "idioma": x["idioma"], "fecha": x["fecha"], "tipo_doc": x["tipo"],
             "fecha_ingesta": ingesta}
        dur = x.get("duracion_seg")
        if dur:
            n = len(texto_doc)
            c["ts_inicio_seg"] = int(dur * ini_c / n)
            c["ts_fin_seg"] = max(c["ts_inicio_seg"] + 1, int(dur * fin_c / n))
        if "canal_id" in x["metadatos"]:
            c["canal_id"] = x["metadatos"]["canal_id"]
        c["categoria_id"] = x["metadatos"]["categoria"]["categoria_id"]
        chunks.append(c)

    def frases_span(t):
        return [(m.start(), m.end()) for m in re.finditer(r"[^.!?]+[.!?]+|[^.!?]+$", t) if m.group().strip()]

    for x in documentos:
        t = x["contenido_texto"]
        fr = frases_span(t)
        # fixed-size: ventanas de 140 caracteres (puede cortar frases)
        for i, ini in enumerate(range(0, len(t), 140)):
            add_chunk(x, i, "fixed-size", ini, min(len(t), ini + 140))
        # sentence-aware: junta frases completas hasta ~45 palabras
        grupo = []
        i = 0
        for sp in fr:
            palabras = len(t[grupo[0][0]:sp[1]].split()) if grupo else 0
            if grupo and palabras > 45:
                add_chunk(x, i, "sentence-aware", grupo[0][0], grupo[-1][1]); i += 1; grupo = []
            grupo.append(sp)
        if grupo:
            add_chunk(x, i, "sentence-aware", grupo[0][0], grupo[-1][1])
        # semantic: corta cuando la frase nueva se parece poco al chunk actual (cambio de tema)
        grupo = []
        i = 0
        for sp in fr:
            if grupo:
                actual = t[grupo[0][0]:grupo[-1][1]]
                sim = coseno(embed_texto(actual), embed_texto(t[sp[0]:sp[1]]))
                if sim < UMBRAL_SEMANTICO or len(actual.split()) > 60:
                    add_chunk(x, i, "semantic", grupo[0][0], grupo[-1][1]); i += 1; grupo = []
            grupo.append(sp)
        if grupo:
            add_chunk(x, i, "semantic", grupo[0][0], grupo[-1][1])

    # ---------- mensajes_chat ----------
    chat_def = {
        "v1": [(60, "sofia_v", "Vamos Ana que hoy sí llegamos a Inmortal"), (900, "juan_dev", "Esa economía de ronda estuvo perfecta"),
               (3125, "diego_01", "CLUTCH CLUTCH CLUTCH"), (3140, "camila_r", "No puede ser, 1v4 en Haven"),
               (3150, "sofia_v", "Clipeen eso ya"), (5200, "mod_laura", "Recuerden mantener el respeto en el chat"),
               (6900, "juan_dev", "Cinco victorias seguidas, qué nivel"), (7100, "camila_r", "Gran directo, nos vemos mañana")],
        "v3": [(120, "camila_r", "Hoy toca bandeja paisa, qué hambre"), (1800, "sofia_v", "El hogao huele hasta acá"),
               (2215, "diego_01", "Anota el truco del chicharrón"), (2240, "juan_dev", "Se ve crocantísimo"),
               (4000, "camila_r", "Yo le pongo plátano verde a los frijoles también"), (5400, "mod_laura", "Pregunten la receta al final del directo"),
               (6000, "sofia_v", "Quiero probarlo, qué delicia"), (6250, "diego_01", "Gracias Carlos, gran receta")],
        "v9": [(3300, "sofia_v", "¡Yo participo en el sorteo de suscripciones!"), (3400, "camila_r", "Palabra clave enviada, suerte a todos")],
        "v11": [(2400, "mod_laura", "Se aplicó un tiempo de espera de diez minutos por spam y mensajes repetidos"),
                (2450, "juan_dev", "Las reglas del chat están claras, gracias por explicarlo")],
    }
    mensajes = []
    colores = {"sofia_v": "#E91E63", "juan_dev": "#2196F3", "camila_r": "#4CAF50", "diego_01": "#FF9800", "mod_laura": "#9C27B0"}
    for vk, msgs in chat_def.items():
        x = didx[doc[vk]]
        for ts, u, t in msgs:
            mensajes.append({"doc_id": x["_id"], "ts_seg": ts,
                             "autor": {"usuario_id": usr[u], "username": u, "color": colores[u],
                                       "insignias": ["moderador"] if u == "mod_laura" else []},
                             "texto": t, "emotes": [], "tipo": "sistema" if u == "mod_laura" else "mensaje",
                             "moderado": False, "fecha": x["fecha"] + timedelta(seconds=ts)})

    # ---------- seguimientos ----------
    segs = [("sofia_v", "anaplays", 1), ("sofia_v", "cocina_carlos", 0), ("sofia_v", "luisa_live", 2),
            ("sofia_v", "nico_fps", 1), ("juan_dev", "anaplays", 3), ("juan_dev", "mateo_builds", 1),
            ("juan_dev", "leo_speedruns", 2), ("camila_r", "cocina_carlos", 2), ("camila_r", "luisa_live", 0),
            ("camila_r", "mateo_builds", 1), ("camila_r", "anaplays", 1), ("diego_01", "anaplays", 1),
            ("diego_01", "mateo_builds", 0), ("diego_01", "cocina_carlos", 1), ("diego_01", "jules_en", 3),
            ("mod_laura", "anaplays", 0), ("mod_laura", "luisa_live", 0)]
    seguimientos = []
    for i, (u, c, tier) in enumerate(segs):
        seguimientos.append({"usuario_id": usr[u], "canal_id": can[c], "desde": d(2026, 10, 1 + i), "tier": tier,
                             "notificaciones": tier != 0})
        cidx[can[c]]["seguidores_total"] += 1

    for c in canales:
        mios = sorted([x for x in documentos if x["metadatos"].get("canal_id") == c["_id"]], key=lambda z: z["fecha"], reverse=True)[:10]
        c["ultimos_documentos"] = [{"doc_id": x["_id"], "tipo": x["tipo"], "titulo": x["titulo"], "fecha": x["fecha"]} for x in mios]

    # ---------- consultas y evaluaciones ----------
    sa = [c for c in chunks if c["estrategia_chunking"] == "sentence-aware"]

    def top(texto, k):
        q = embed_texto(texto)
        r = sorted(((max(0.0, min(1.0, coseno(q, c["embedding"]))), c) for c in sa), key=lambda z: -z[0])[:k]
        return [{"chunk_id": c["_id"], "doc_id": c["doc_id"], "score": round(s, 4), "estrategia_chunking": "sentence-aware",
                 **({"ts_inicio_seg": c["ts_inicio_seg"], "ts_fin_seg": c["ts_fin_seg"]} if "ts_inicio_seg" in c else {})}
                for s, c in r]

    consultas = []
    for i, (u, texto, modo, k, resp) in enumerate([
        ("sofia_v", "clutch en haven con jett", "vectorial", 3, None),
        ("juan_dev", "cómo cocinar frijoles con plátano verde", "vectorial", 3, None),
        ("camila_r", "granja de hierro redstone", "texto", None, None),
        ("diego_01", "canales de música acústica", "canales", None, None),
        ("sofia_v", "cómo activo las notificaciones de un canal", "rag", 3, "Sigue el canal y pulsa la campana de notificaciones; puedes elegir avisos de directos y clips."),
        ("juan_dev", "cómo se hace el chicharrón crocante", "rag", 3, "Seca bien la panceta, fríe primero a fuego bajo y sube la temperatura después sin moverla al inicio."),
    ]):
        cq = {"_id": oid(), "usuario_id": usr[u], "texto": texto, "modo": modo, "estrategia_chunking": "sentence-aware",
              "latencia_ms": 180 + 45 * i, "fecha": d(2026, 12, 1 + i, 15)}
        if k:
            cq["k"] = k
            cq["contexto_recuperado"] = top(texto, k)
        if resp:
            cq["respuesta"] = resp
        consultas.append(cq)
        uidx[u]["historial_consultas"].append({"consulta_id": cq["_id"], "texto": texto, "modo": modo, "fecha": cq["fecha"]})

    evaluaciones = []
    for cq, gt, f, a, r in [(consultas[4], "Seguir el canal y activar la campana de notificaciones", 0.92, 0.88, 0.85),
                            (consultas[5], "Secar la panceta y freír a fuego bajo antes de subir la temperatura", 0.9, 0.86, 0.8)]:
        evaluaciones.append({"id_consulta": cq["_id"], "estrategia_chunking": "sentence-aware", "ground_truth": gt,
                             "faithfulness": f, "answer_relevancy": a, "context_recall": r,
                             "modelo_eval": "juez-llm (datos de prueba)", "fecha": d(2026, 12, 8, 12)})

    return {"categorias": categorias, "usuarios": usuarios, "canales": canales, "documentos": documentos,
            "imagenes": imagenes, "chunks": chunks, "mensajes_chat": mensajes, "seguimientos": seguimientos,
            "consultas": consultas, "evaluaciones": evaluaciones}


def main():
    datos = build()
    client, db = get_db()
    ocupadas = [n for n in datos if db[n].count_documents({}) > 0]
    if ocupadas:
        if "--reset" not in sys.argv:
            raise SystemExit(f"Ya hay datos en: {', '.join(ocupadas)}. Usa --reset para borrarlos y recargar.")
        for n in datos:
            db[n].delete_many({})
    for nombre, docs in datos.items():
        db[nombre].insert_many(docs)
        print(f"[+] {nombre}: {len(docs)} documentos")
    client.close()


if __name__ == "__main__":
    main()
