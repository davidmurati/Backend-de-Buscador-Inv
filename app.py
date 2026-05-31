from flask import Flask, request, jsonify
from flask_cors import CORS
import os
from scraper import AcademicScraper
from ai_model import OpenRouterAI
from dotenv import load_dotenv

# Cargar variables de entorno locales de .env si existe
load_dotenv()

app = Flask(__name__)
CORS(app)  # Habilitar CORS para recibir llamadas del frontend

scraper = AcademicScraper()

@app.route('/health', methods=['GET'])
def health():
    return jsonify({
        "status": "ok", 
        "api_key_configured": bool(os.environ.get("OPENROUTER_API_KEY"))
    })

@app.route('/api/search', methods=['POST'])
def api_search():
    data = request.json or {}
    query = data.get('query', '').strip()
    if not query:
        return jsonify({"success": False, "error": "El campo 'query' (tema) es obligatorio."}), 400

    sources = data.get('sources', [])
    if not sources:
        return jsonify({"success": False, "error": "Debe seleccionar al menos una fuente académica."}), 400

    year = data.get('year', None)
    limit = data.get('limit', 20)
    langs = data.get('langs', ['es'])
    sort_by = data.get('sort_by', 'relevance')
    include_patents = data.get('include_patents', False)
    include_citations = data.get('include_citations', True)
    model_name = data.get('model_name', 'deepseek/deepseek-v4-flash')

    # Instanciar el modelo de IA
    ai_client = OpenRouterAI(model_name=model_name)

    # 1. Traducir el término de búsqueda si se solicitan múltiples idiomas
    combined_query = query
    if ai_client.api_key and len(langs) > 0:
        if not (len(langs) == 1 and langs[0] == "es"):
            translations = ai_client.translate_query(query, langs)
            if translations:
                parts = []
                for lang_key, val in translations.items():
                    val = val.strip()
                    if val:
                        if val.endswith('.'):
                            val = val[:-1]
                        if ' ' in val:
                            parts.append(f"({val})")
                        else:
                            parts.append(val)
                unique_parts = list(dict.fromkeys(parts))
                combined_query = " OR ".join(unique_parts)

    # 2. Realizar la búsqueda orquestada en las fuentes
    try:
        results = scraper.search_all(
            query=combined_query,
            sources=sources,
            year=year,
            sort_by=sort_by,
            include_patents=include_patents,
            include_citations=include_citations,
            limit=limit
        )

        # 3. Traducir los títulos al español por lote si hay clave de IA
        if ai_client.api_key and results:
            results = ai_client.batch_translate_titles(results)

        return jsonify({"success": True, "results": results})
    except Exception as e:
        return jsonify({"success": False, "error": f"Error al realizar la búsqueda: {str(e)}"}), 500

@app.route('/api/analyze', methods=['POST'])
def api_analyze():
    data = request.json or {}
    research_question = data.get('research_question', '').strip()
    articles = data.get('articles', [])
    model_name = data.get('model_name', 'deepseek/deepseek-v4-flash')

    if not research_question:
        return jsonify({"success": False, "error": "La pregunta de investigación es obligatoria."}), 400
    if not articles:
        return jsonify({"success": False, "error": "Se requiere una lista de artículos para evaluar."}), 400

    ai_client = OpenRouterAI(model_name=model_name)
    try:
        report = ai_client.analyze_relevance(research_question, articles)
        return jsonify({"success": True, "report": report})
    except Exception as e:
        return jsonify({"success": False, "error": f"Error en el análisis de relevancia: {str(e)}"}), 500

@app.route('/api/cluster', methods=['POST'])
def api_cluster():
    data = request.json or {}
    articles = data.get('articles', [])
    model_name = data.get('model_name', 'deepseek/deepseek-v4-flash')

    if not articles:
        return jsonify({"success": False, "error": "Se requiere una lista de artículos para agrupar."}), 400

    ai_client = OpenRouterAI(model_name=model_name)
    try:
        cluster_data = ai_client.cluster_articles(articles)
        return jsonify({"success": True, "data": cluster_data})
    except Exception as e:
        return jsonify({"success": False, "error": f"Error al generar los clusters: {str(e)}"}), 500

if __name__ == '__main__':
    port = int(os.environ.get("PORT", 5000))
    app.run(host='0.0.0.0', port=port, debug=True)
