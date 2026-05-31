import os
import requests
import json
import re

class OpenRouterAI:
    def __init__(self, api_key=None, model_name="deepseek/deepseek-v4-flash"):
        # Intenta leer la clave del parámetro y, de lo contrario, del entorno de forma 100% segura
        self.api_key = api_key or os.environ.get("OPENROUTER_API_KEY")
        self.model_name = model_name or "deepseek/deepseek-v4-flash"
        self.endpoint = "https://openrouter.ai/api/v1/chat/completions"

    def translate_query(self, query, target_langs):
        """Traduce el tema de búsqueda científica únicamente a los idiomas seleccionados."""
        if not target_langs:
            return {"es": query}

        if not self.api_key:
            print("Error: OPENROUTER_API_KEY no configurado. No se puede traducir la consulta.")
            return {"es": query}

        lang_names = {
            "es": "español",
            "en": "inglés",
            "ja": "japonés",
            "de": "alemán",
            "fr": "francés",
            "pt": "portugués"
        }
        
        selected_names = [lang_names[l] for l in target_langs if l in lang_names]
        
        system_message = (
            "Eres un traductor académico experto en múltiples idiomas. Traduce el término de búsqueda proporcionado "
            f"estrictamente a los siguientes idiomas: {', '.join(selected_names)}.\n"
            "Tu respuesta debe ser exclusivamente un objeto JSON válido, sin bloques de código markdown ni texto adicional, "
            f"con las claves exactas para los idiomas solicitados (de la siguiente lista: {', '.join(target_langs)})."
        )

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://github.com/google/antigravity",
            "X-Title": "Buscador Academico Inteligente"
        }

        payload = {
            "model": self.model_name,
            "messages": [
                {"role": "system", "content": system_message},
                {"role": "user", "content": f"Tema a traducir: '{query}'"}
            ],
            "response_format": {"type": "json_object"},
            "temperature": 0.1
        }

        try:
            response = requests.post(self.endpoint, headers=headers, data=json.dumps(payload), timeout=15)
            if response.status_code == 200:
                result = response.json()
                content = result['choices'][0]['message']['content'].strip()
                if content.startswith("```"):
                    content = re.sub(r'^```(?:json)?\n|```$', '', content, flags=re.MULTILINE)
                return json.loads(content)
        except Exception as e:
            print(f"Error al traducir tema con IA: {e}")
        return None

    def analyze_relevance(self, research_question, articles):
        """Envía el listado de artículos y la pregunta de investigación a la IA para evaluar su relevancia."""
        if not articles:
            return "No hay artículos cargados para analizar."
        if not research_question.strip():
            return "Por favor ingresa una línea o pregunta de investigación en la caja correspondiente."

        if not self.api_key:
            return "Error de Configuración: La variable de entorno `OPENROUTER_API_KEY` no está configurada en el servidor backend."

        # Preparar el contenido de los artículos para el prompt
        articles_context = ""
        for index, art in enumerate(articles, start=1):
            articles_context += f"Articulo #{index}\n"
            articles_context += f"Título: {art['title']}\n"
            articles_context += f"Fuente: {art['source']} | Año: {art['year']}\n"
            articles_context += f"Enlace: {art['link']}\n"
            articles_context += f"Resumen: {art['abstract']}\n"
            articles_context += "-" * 50 + "\n\n"

        system_message = (
            "Eres un asistente científico de inteligencia artificial de nivel senior. Tu tarea es analizar "
            "una lista de artículos de investigación recuperados y evaluar cuán relevantes son con respecto "
            "a la línea o pregunta de investigación proporcionada por el usuario."
        )

        user_prompt = f"""Línea o Pregunta de Investigación del Usuario:
"{research_question}"

Artículos a evaluar (título, fuente y resumen):
{articles_context}

Por favor, realiza un análisis exhaustivo y estructurado en ESPAÑOL. Tu respuesta debe incluir:
1. **Resumen de la Cobertura**: Una breve introducción de 3 a 4 líneas evaluando el nivel general de coincidencia del grupo de artículos con la línea de investigación.
2. **Podio de Relevancia (Top 3)**: Identifica los 3 artículos más relevantes. Para cada uno, provee:
   - El número del artículo y su título.
   - Una justificación rigurosa (2-3 oraciones) de por qué es crucial para la investigación del usuario.
3. **Puntuación y Breve Comentario de Todos los Artículos**: Presenta una lista organizada de TODOS los artículos, asignándole a cada uno una puntuación del 0 al 10 en base a su nivel de alineación y una breve frase explicativa de su utilidad potencial o falta de ella.
4. **Sugerencias de Búsqueda Futura**: Propón 3 términos de búsqueda o palabras clave adicionales que el usuario podría usar para expandir y refinar su investigación.

Usa formato markdown profesional con negritas, listas y secciones bien delimitadas. Sé directo y de alto rigor académico."""

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://github.com/google/antigravity",
            "X-Title": "Buscador Academico Inteligente"
        }

        payload = {
            "model": self.model_name,
            "messages": [
                {"role": "system", "content": system_message},
                {"role": "user", "content": user_prompt}
            ],
            "temperature": 0.3
        }

        try:
            response = requests.post(self.endpoint, headers=headers, data=json.dumps(payload), timeout=45)
            if response.status_code == 200:
                result = response.json()
                choices = result.get('choices', [])
                if choices:
                    return choices[0].get('message', {}).get('content', "No se pudo obtener el contenido del modelo.")
                return "La API devolvió una respuesta vacía o con formato inesperado."
            else:
                try:
                    error_msg = response.json().get('error', {}).get('message', '')
                except:
                    error_msg = response.text
                return f"Error de la API de OpenRouter (Código {response.status_code}):\n{error_msg or 'Sin mensaje de error disponible.'}"
        except requests.exceptions.Timeout:
            return "Error de Conexión: La solicitud a OpenRouter excedió el tiempo de espera (timeout de 45s)."
        except Exception as e:
            return f"Error al conectar con la Inteligencia Artificial:\n{str(e)}"

    def batch_translate_titles(self, articles):
        """Traduce por lote los títulos de los artículos al español y detecta el idioma original."""
        if not articles:
            return articles

        if not self.api_key:
            print("Error: OPENROUTER_API_KEY no configurado. Omitiendo traducción de títulos.")
            for art in articles:
                if "original_title" not in art:
                    art["original_title"] = art["title"]
                    art["detected_lang"] = "Desconocido"
            return articles

        titles_list = []
        for index, art in enumerate(articles):
            titles_list.append({
                "index": index,
                "title": art["title"]
            })

        system_message = (
            "Eres un traductor académico experto en múltiples idiomas. Se te proporcionará una lista de títulos de artículos de investigación en formato JSON. "
            "Tu tarea es:\n"
            "1. Detectar el idioma original de cada título (ej. 'Inglés', 'Portugués', 'Japonés', 'Alemán', 'Francés', 'Español').\n"
            "2. Si el idioma original NO es 'Español', traduce el título con precisión académica al español.\n"
            "3. Si el idioma original ya es 'Español', deja la traducción idéntica al título original.\n"
            "Devuelve estrictamente un objeto JSON válido con la clave 'translations', que contenga una lista de objetos, "
            "cada uno con las claves exactas: 'index' (número de índice correspondiente), 'detected_lang' (idioma detectado), y 'translated_title' (título en español).\n"
            "No incluyas explicaciones ni bloques de código markdown."
        )

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://github.com/google/antigravity",
            "X-Title": "Buscador Academico Inteligente"
        }

        payload = {
            "model": self.model_name,
            "messages": [
                {"role": "system", "content": system_message},
                {"role": "user", "content": json.dumps({"titles": titles_list}, ensure_ascii=False)}
            ],
            "response_format": {"type": "json_object"},
            "temperature": 0.1
        }

        try:
            response = requests.post(self.endpoint, headers=headers, data=json.dumps(payload), timeout=25)
            if response.status_code == 200:
                result = response.json()
                content = result['choices'][0]['message']['content'].strip()
                if content.startswith("```"):
                    content = re.sub(r'^```(?:json)?\n|```$', '', content, flags=re.MULTILINE)
                
                data = json.loads(content)
                translations = data.get("translations", [])
                
                for item in translations:
                    idx = item.get("index")
                    if idx is not None and 0 <= idx < len(articles):
                        orig_lang = item.get("detected_lang", "Desconocido")
                        trans_title = item.get("translated_title", articles[idx]["title"])
                        
                        articles[idx]["original_title"] = articles[idx]["title"]
                        articles[idx]["detected_lang"] = orig_lang
                        articles[idx]["title"] = trans_title
            else:
                print(f"Error de OpenRouter en traducción por lote: {response.text}")
        except Exception as e:
            print(f"Error al traducir títulos en lote: {e}")
            
        for art in articles:
            if "original_title" not in art:
                art["original_title"] = art["title"]
                art["detected_lang"] = "Español"

        return articles

    def cluster_articles(self, articles):
        """Agrupa los artículos en clusters temáticos por similitud de contenido semántico mediante análisis por lotes."""
        if not articles:
            return {"clusters": [], "connections": []}

        if not self.api_key:
            # Fallback local
            print("Advertencia: OPENROUTER_API_KEY no configurado. Usando fallback de clustering local.")
            c1 = []
            c2 = []
            for idx, art in enumerate(articles):
                if idx % 2 == 0:
                    c1.append(idx)
                else:
                    c2.append(idx)
            return {
                "clusters": [
                    {
                        "id": 1,
                        "name": "Enfoques Metodológicos",
                        "description": "Artículos agrupados de forma estructural por el sistema local debido a la falta de API Key.",
                        "color": "#0ea5e9",
                        "article_indices": c1
                    },
                    {
                        "id": 2,
                        "name": "Aplicaciones Prácticas",
                        "description": "Artículos con clasificación complementaria debido a la falta de API Key.",
                        "color": "#a855f7",
                        "article_indices": c2
                    }
                ],
                "connections": [
                    {"source": i, "target": (i+1)%len(articles), "reason": "Relación secuencial local"} for i in range(min(5, len(articles)))
                ] if len(articles) > 1 else []
            }

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://github.com/google/antigravity",
            "X-Title": "Buscador Academico Inteligente"
        }

        # -------------------------------------------------------------
        # FASE 1: Extracción de Conceptos Clave por Lotes (máx 5 por lote)
        # -------------------------------------------------------------
        batch_size = 5
        article_keywords = {}
        all_unique_keywords = set()

        for i in range(0, len(articles), batch_size):
            batch = articles[i:i+batch_size]
            batch_context = []
            for sub_idx, art in enumerate(batch):
                global_idx = i + sub_idx
                batch_context.append({
                    "index": global_idx,
                    "title": art["title"],
                    "abstract": art.get("abstract", "")[:300] + "..." if len(art.get("abstract", "")) > 300 else art.get("abstract", "")
                })

            system_message_f1 = (
                "Eres un extractor de conceptos clave de literatura científica. Se te proporcionará una lista de artículos académicos (títulos y resúmenes) en formato JSON.\n"
                "Tu tarea es extraer para cada artículo exactamente de 2 a 3 etiquetas conceptuales o palabras clave muy breves (de 1 a 3 palabras cada una) en ESPAÑOL que describan el tema principal o metodología.\n"
                "Tu respuesta debe ser estrictamente un objeto JSON válido, sin bloques de código markdown, con la clave 'keywords_mapping' conteniendo una lista de objetos con las claves exactas: 'index' (el número entero del artículo) y 'keywords' (lista de cadenas de texto)."
            )

            payload_f1 = {
                "model": self.model_name,
                "messages": [
                    {"role": "system", "content": system_message_f1},
                    {"role": "user", "content": json.dumps({"articles": batch_context}, ensure_ascii=False)}
                ],
                "response_format": {"type": "json_object"},
                "temperature": 0.2
            }

            try:
                response = requests.post(self.endpoint, headers=headers, data=json.dumps(payload_f1), timeout=25)
                if response.status_code == 200:
                    res_data = response.json()
                    content = res_data['choices'][0]['message']['content'].strip()
                    if content.startswith("```"):
                        content = re.sub(r'^```(?:json)?\n|```$', '', content, flags=re.MULTILINE)
                    
                    mapping_data = json.loads(content)
                    mappings = mapping_data.get("keywords_mapping", [])
                    for m in mappings:
                        idx = m.get("index")
                        kws = m.get("keywords", [])
                        if idx is not None:
                            cleaned_kws = []
                            for kw in kws:
                                cleaned = re.sub(r'[^\w\s-]', '', kw).strip().title()
                                if cleaned:
                                    cleaned_kws.append(cleaned)
                                    all_unique_keywords.add(cleaned)
                            article_keywords[idx] = cleaned_kws
                else:
                    print(f"Error en Fase 1 de Clustering (Lote {i}): {response.text}")
            except Exception as e:
                print(f"Excepción en Fase 1 de Clustering (Lote {i}): {e}")

        # Garantizar cobertura de todos los artículos
        for idx in range(len(articles)):
            if idx not in article_keywords or not article_keywords[idx]:
                title_words = [w.title() for w in re.sub(r'[^\w\s]', '', articles[idx]["title"]).split() if len(w) > 4][:2]
                article_keywords[idx] = title_words if title_words else ["General"]
                for w in title_words:
                    all_unique_keywords.add(w)

        # -------------------------------------------------------------
        # FASE 2: Unificación en Categorías Coherentes (Clusters Globales)
        # -------------------------------------------------------------
        unique_kws_list = list(all_unique_keywords)
        if len(unique_kws_list) < 2:
            unique_kws_list = ["Metodología", "Aplicación", "General", "Teoría"]

        system_message_f2 = (
            "Eres un organizador bibliográfico experto en estructuración de conocimiento.\n"
            "Se te proporcionará una lista de palabras clave y conceptos identificados en un grupo de papers científicos.\n"
            "Tu tarea es unificar y agrupar estas palabras clave en un conjunto de 3 a 5 categorías temáticas o 'clusters' globales coherentes.\n"
            "Instrucciones:\n"
            "1. Define de 3 a 5 categorías en total.\n"
            "2. Para cada categoría asigna:\n"
            "   - Un 'id' entero consecutivo.\n"
            "   - Un 'name' (nombre corto y representativo en ESPAÑOL).\n"
            "   - Una 'description' (breve frase en español resumiendo el enfoque científico).\n"
            "   - Un 'color' hexadecimal representativo de esta lista: Celeste (#0ea5e9), Púrpura (#a855f7), Esmeralda (#10b981), Ámbar (#f59e0b), Rosa (#ec4899).\n"
            "   - La lista de las palabras clave de entrada ('keywords') que corresponden o se asocian mejor a esta categoría.\n"
            "3. Cada una de las palabras clave proporcionadas en la lista de entrada debe asignarse a al menos una categoría.\n"
            "Tu respuesta debe ser exclusivamente un objeto JSON válido, sin bloques de código markdown, con la clave 'categories' conteniendo la lista de categorías."
        )

        payload_f2 = {
            "model": self.model_name,
            "messages": [
                {"role": "system", "content": system_message_f2},
                {"role": "user", "content": json.dumps({"unique_keywords": unique_kws_list}, ensure_ascii=False)}
            ],
            "response_format": {"type": "json_object"},
            "temperature": 0.2
        }

        clusters_result = []
        try:
            response = requests.post(self.endpoint, headers=headers, data=json.dumps(payload_f2), timeout=25)
            if response.status_code == 200:
                res_data = response.json()
                content = res_data['choices'][0]['message']['content'].strip()
                if content.startswith("```"):
                    content = re.sub(r'^```(?:json)?\n|```$', '', content, flags=re.MULTILINE)
                
                categories_data = json.loads(content)
                clusters_result = categories_data.get("categories", [])
            else:
                print(f"Error en Fase 2 de Clustering: {response.text}")
        except Exception as e:
            print(f"Excepción en Fase 2 de Clustering: {e}")

        if not clusters_result:
            clusters_result = [
                {"id": 1, "name": "Tecnología e IA", "description": "Papers enfocados en metodologías de IA y modelos.", "color": "#0ea5e9", "keywords": []},
                {"id": 2, "name": "Aplicaciones Prácticas", "description": "Estudios empíricos y casos prácticos.", "color": "#a855f7", "keywords": []},
                {"id": 3, "name": "Investigación General", "description": "Otros temas científicos complementarios.", "color": "#10b981", "keywords": []}
            ]

        # -------------------------------------------------------------
        # FASE 3: Mapeo Local Semántico y Conexiones
        # -------------------------------------------------------------
        for c in clusters_result:
            c["article_indices"] = []
            if "keywords" not in c or not isinstance(c["keywords"], list):
                c["keywords"] = []
            c["keywords"] = [k.lower().strip() for k in c["keywords"]]

        for idx in range(len(articles)):
            art_kws = [k.lower().strip() for k in article_keywords.get(idx, [])]
            
            best_cluster = None
            max_matches = -1
            
            for c in clusters_result:
                matches = sum(1 for kw in art_kws if kw in c["keywords"])
                if matches > max_matches:
                    max_matches = matches
                    best_cluster = c
                    
            if best_cluster:
                best_cluster["article_indices"].append(idx)
            else:
                clusters_result[0]["article_indices"].append(idx)

        # Diccionario local de sinónimos científicos para comparación flexible (Fase 3)
        synonym_groups = [
            {"redes neuronales", "red neuronal", "deep learning", "aprendizaje profundo", "artificial neural network", "ann", "cnn", "redes convolucionales", "neural network", "neural networks"},
            {"imágenes médicas", "imagen medica", "imagenes medicas", "radiologia", "radiología", "resonancia", "medical imaging", "ultrasonido", "mri", "rayos x", "diagnóstico por imagen", "tomografía"},
            {"procesamiento de lenguaje", "procesamiento del lenguaje", "nlp", "pln", "modelos de lenguaje", "llm", "transformers", "procesamiento de lenguaje natural"},
            {"cáncer", "cancer", "tumor", "tumores", "oncologia", "oncología", "cáncer de mama", "diagnóstico de tumores"},
            {"inteligencia artificial", "artificial intelligence", "ia", "ai", "machine learning", "aprendizaje automatico", "aprendizaje automático"}
        ]

        def are_keywords_similar(kw1, kw2):
            k1_clean = kw1.lower().strip()
            k2_clean = kw2.lower().strip()
            if k1_clean == k2_clean:
                return True, kw1
            for group in synonym_groups:
                if k1_clean in group and k2_clean in group:
                    # Usar el primer elemento capitalizado como el representante unificado del grupo
                    representative = list(group)[0].title()
                    return True, representative
            return False, None

        connections_result = []
        for i in range(len(articles)):
            kws_i = article_keywords.get(i, [])
            for j in range(i + 1, len(articles)):
                kws_j = article_keywords.get(j, [])
                
                # Identificar conceptos afines compartidos
                shared_concepts = []
                for kw_a in kws_i:
                    for kw_b in kws_j:
                        similar, concept = are_keywords_similar(kw_a, kw_b)
                        if similar and concept not in shared_concepts:
                            shared_concepts.append(concept)
                            
                if shared_concepts:
                    reason_kws = ", ".join(shared_concepts)
                    connections_result.append({
                        "source": i,
                        "target": j,
                        "reason": f"Ambos tratan sobre {reason_kws}",
                        "weight": len(shared_concepts)
                    })
                    if len(connections_result) >= 20:
                        break
            if len(connections_result) >= 20:
                break

        return {
            "clusters": clusters_result,
            "connections": connections_result
        }
