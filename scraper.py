import random
import time
import re
import requests
from bs4 import BeautifulSoup
from bs4 import XMLParsedAsHTMLWarning
import warnings
from urllib.parse import urlencode

# Importaciones de Selenium para el buscador RefSeek
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.common.exceptions import TimeoutException

# Ignorar la advertencia de BS4 al parsear XML de arXiv
warnings.filterwarnings("ignore", category=XMLParsedAsHTMLWarning)

# Lista de User-Agents de navegadores modernos y populares
USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:122.0) Gecko/20100101 Firefox/122.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.2 Safari/605.1.15",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36 Edg/121.0.0.0",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
]

def get_random_headers():
    """Genera cabeceras HTTP aleatorias pero coherentes para imitar a un navegador real."""
    ua = random.choice(USER_AGENTS)
    headers = {
        'User-Agent': ua,
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,image/apng,*/*;q=0.8',
        'Accept-Language': 'es-ES,es;q=0.9,en;q=0.8,en-US;q=0.7',
        'Connection': 'keep-alive',
        'Upgrade-Insecure-Requests': '1',
        'Sec-Ch-Ua': '"Not A(Brand";v="99", "Google Chrome";v="121", "Chromium";v="121"',
        'Sec-Ch-Ua-Mobile': '?0',
        'Sec-Ch-Ua-Platform': '"Windows"' if "Windows" in ua else '"macOS"' if "Macintosh" in ua else '"Linux"',
        'Sec-Fetch-Dest': 'document',
        'Sec-Fetch-Mode': 'navigate',
        'Sec-Fetch-Site': 'none',
        'Sec-Fetch-User': '?1',
        'DNT': '1',
    }
    return headers

class AcademicScraper:
    def __init__(self):
        # Usamos una sesión para persistir cookies y simular comportamiento humano de navegación
        self.session = requests.Session()
        self.session.headers.update(get_random_headers())

    def search_google_scholar(self, query, year=None, sort_by="relevance", lang="any", include_patents=False, include_citations=True, limit=20):
        """Scrapea Google Académico aplicando técnicas anti-detección."""
        articles = []
        start = 0
        results_per_page = 10  # Google Scholar suele mostrar 10 por página por defecto

        while len(articles) < limit and start < 100:
            # 1. Construir URL
            base_url = "https://scholar.google.com/scholar"
            params = {
                'q': query,
                'hl': 'es',
                'as_sdt': '0,5',
                'as_vis': '0' if include_citations else '1',
                'start': start
            }
            if year and str(year).isdigit():
                params['as_ylo'] = year
            if sort_by == 'date':
                params['scisbd'] = '1'
            if lang == 'es':
                params['lr'] = 'lang_es'
            if include_patents:
                params['as_sdt'] = '2007'

            url = base_url + '?' + urlencode(params)
            
            # 2. Rotar cabeceras en la sesión para simular frescura
            self.session.headers.update(get_random_headers())
            # Simular referer
            self.session.headers['Referer'] = 'https://scholar.google.com/'

            try:
                # Retraso aleatorio corto antes de la petición para evitar ser detectado como bot veloz
                if start > 0:
                    time.sleep(random.uniform(2.0, 4.5))

                response = self.session.get(url, timeout=15)
                
                # Si nos bloquean o devuelven 429
                if response.status_code == 429:
                    print("Google Scholar detectó peticiones rápidas (429).")
                    break
                response.raise_for_status()
            except requests.exceptions.RequestException as e:
                print(f"Error en Google Scholar Scrape: {e}")
                break

            soup = BeautifulSoup(response.text, 'html.parser')
            results = soup.find_all('div', class_='gs_r')
            
            if not results:
                break  # No hay más resultados

            for result in results:
                if len(articles) >= limit:
                    break
                
                title_elem = result.find('h3', class_='gs_rt')
                if not title_elem:
                    continue
                
                link_elem = title_elem.find('a')
                if link_elem:
                    title = link_elem.get_text(strip=True)
                    link = link_elem.get('href')
                else:
                    title = title_elem.get_text(strip=True)
                    link = None
                
                # Extraer año de los metadatos (gs_a) si es posible
                year_val = "N/D"
                meta_elem = result.find('div', class_='gs_a')
                if meta_elem:
                    meta_text = meta_elem.get_text(strip=True)
                    year_match = re.search(r'\b(19|20)\d{2}\b', meta_text)
                    if year_match:
                        year_val = year_match.group(0)

                abstract_elem = result.find('div', class_='gs_rs')
                abstract = abstract_elem.get_text(strip=True) if abstract_elem else "No disponible"
                abstract = re.sub(r'\s+', ' ', abstract)

                articles.append({
                    'title': title,
                    'abstract': abstract,
                    'link': link or "No disponible",
                    'year': year_val,
                    'source': 'Google Scholar'
                })

            # Siguiente página
            next_button = soup.find('a', string='Siguiente')
            if not next_button:
                break
            start += results_per_page
            
        return articles

    def search_semantic_scholar(self, query, year=None, limit=20):
        """Consulta la API pública oficial de Semantic Scholar (libre de bloqueos)."""
        articles = []
        base_url = "https://api.semanticscholar.org/graph/v1/paper/search"
        fields = "title,abstract,url,year,authors"
        params = {
            'query': query,
            'limit': min(limit, 100),
            'fields': fields
        }
        if year and str(year).isdigit():
            params['year'] = f"{year}-" # desde ese año en adelante

        try:
            headers = get_random_headers()
            response = requests.get(base_url, params=params, headers=headers, timeout=12)
            if response.status_code == 200:
                data = response.json()
                papers = data.get('data', [])
                for paper in papers:
                    authors_list = [a.get('name') for a in paper.get('authors', [])]
                    authors_str = ", ".join(authors_list[:3])
                    if len(authors_list) > 3:
                        authors_str += " et al."
                    
                    abstract = paper.get('abstract') or "Sin resumen disponible."
                    year_val = str(paper.get('year')) if paper.get('year') else "N/D"
                    
                    articles.append({
                        'title': paper.get('title', 'Sin título'),
                        'abstract': abstract,
                        'link': paper.get('url') or "No disponible",
                        'year': year_val,
                        'source': 'Semantic Scholar'
                    })
        except Exception as e:
            print(f"Error consultando Semantic Scholar: {e}")
        
        return articles

    def search_arxiv(self, query, year=None, limit=20):
        """Consulta la API XML oficial y pública de arXiv."""
        articles = []
        safe_query = query.replace(' ', '+')
        url = f"http://export.arxiv.org/api/query?search_query=all:{safe_query}&max_results={limit}"
        
        try:
            response = requests.get(url, timeout=12)
            if response.status_code == 200:
                soup = BeautifulSoup(response.text, 'html.parser')
                entries = soup.find_all('entry')
                for entry in entries:
                    title = entry.title.get_text(strip=True) if entry.title else "Sin título"
                    title = re.sub(r'\s+', ' ', title)
                    
                    summary = entry.summary.get_text(strip=True) if entry.summary else "Sin resumen disponible."
                    summary = re.sub(r'\s+', ' ', summary)
                    
                    link = entry.id.get_text(strip=True) if entry.id else "No disponible"
                    
                    published = entry.published.get_text(strip=True) if entry.published else ""
                    year_val = published[:4] if len(published) >= 4 else "N/D"
                    
                    # Filtrar por año si el usuario especificó uno
                    if year and str(year).isdigit():
                        if year_val != "N/D" and int(year_val) < int(year):
                            continue

                    articles.append({
                        'title': title,
                        'abstract': summary,
                        'link': link,
                        'year': year_val,
                        'source': 'arXiv'
                    })
        except Exception as e:
            print(f"Error consultando arXiv: {e}")
            
        return articles[:limit]

    def search_pubmed(self, query, year=None, limit=20):
        """Consulta la API de PubMed (Entrez) buscando artículos biomédicos."""
        articles = []
        search_url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi"
        summary_url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi"
        
        term = query
        if year and str(year).isdigit():
            term = f"({query}) AND {year}[DP]"

        search_params = {
            'db': 'pubmed',
            'term': term,
            'retmode': 'json',
            'retmax': limit
        }
        
        try:
            # 1. Buscar IDs
            response = requests.get(search_url, params=search_params, timeout=12)
            if response.status_code == 200:
                search_data = response.json()
                id_list = search_data.get('esearchresult', {}).get('idlist', [])
                
                if not id_list:
                    return articles
                
                # 2. Obtener resúmenes/detalles para esos IDs
                summary_params = {
                    'db': 'pubmed',
                    'id': ",".join(id_list),
                    'retmode': 'json'
                }
                summary_response = requests.get(summary_url, params=summary_params, timeout=12)
                if summary_response.status_code == 200:
                    summary_data = summary_response.json()
                    results_dict = summary_data.get('result', {})
                    
                    for uid in id_list:
                        paper_info = results_dict.get(uid, {})
                        if not paper_info:
                            continue
                        
                        title = paper_info.get('title', 'Sin título')
                        title = re.sub(r'\s+', ' ', title)
                        
                        # Extraer año de pubdate (ej: "2020 Dec 01" -> "2020")
                        pubdate = paper_info.get('pubdate', '')
                        year_match = re.search(r'\b\d{4}\b', pubdate)
                        year_val = year_match.group(0) if year_match else "N/D"
                        
                        source = paper_info.get('source', '')
                        authors_list = [a.get('name') for a in paper_info.get('authors', [])]
                        authors_str = ", ".join(authors_list[:3])
                        if len(authors_list) > 3:
                            authors_str += " et al."
                        
                        abstract = f"Revista: {source}. Autores: {authors_str}."
                        
                        articles.append({
                            'title': title,
                            'abstract': abstract,
                            'link': f"https://pubmed.ncbi.nlm.nih.gov/{uid}/",
                            'year': year_val,
                            'source': 'PubMed'
                        })
        except Exception as e:
            print(f"Error consultando PubMed: {e}")
            
        return articles

    def search_scielo(self, query, year=None, limit=20):
        """Consulta la base de datos científica iberoamericana SciELO."""
        articles = []
        base_url = "https://search.scielo.org/"
        params = {
            'q': query,
            'lang': 'en',
            'count': limit,
            'from': 0,
            'sort': 'RELEVANCE',
            'output': 'site',
            'format': 'summary'
        }
        if year and str(year).isdigit():
            params['filter[year_cluster][]'] = str(year)

        try:
            headers = get_random_headers()
            response = self.session.get(base_url, params=params, headers=headers, timeout=15)
            if response.status_code == 200:
                soup = BeautifulSoup(response.text, 'html.parser')
                items = soup.find_all('div', class_='item')
                for item in items:
                    title_elem = item.find('strong', class_='title')
                    if not title_elem:
                        continue
                    link_elem = title_elem.find('a')
                    if link_elem:
                        title = link_elem.get_text(strip=True)
                        link = link_elem.get('href')
                    else:
                        title = title_elem.get_text(strip=True)
                        link = "No disponible"

                    # Extraer año
                    year_val = "N/D"
                    meta_elem = item.find('span', class_='source')
                    if meta_elem:
                        meta_text = meta_elem.get_text(strip=True)
                        year_match = re.search(r'\b(19|20)\d{2}\b', meta_text)
                        if year_match:
                            year_val = year_match.group(0)

                    # Resumen: español, inglés o portugués
                    abstract_text = "Resumen no disponible"
                    abstract_es = item.find('div', id=lambda x: x and x.endswith('_es'))
                    if abstract_es:
                        abstract_text = abstract_es.get_text(strip=True)
                    else:
                        abstract_en = item.find('div', id=lambda x: x and x.endswith('_en'))
                        if abstract_en:
                            abstract_text = abstract_en.get_text(strip=True)
                        else:
                            abstract_pt = item.find('div', id=lambda x: x and x.endswith('_pt'))
                            if abstract_pt:
                                abstract_text = abstract_pt.get_text(strip=True)

                    abstract_text = ' '.join(abstract_text.split())

                    articles.append({
                        'title': title,
                        'abstract': abstract_text,
                        'link': link or "No disponible",
                        'year': year_val,
                        'source': 'SciELO'
                    })
                    if len(articles) >= limit:
                        break
        except Exception as e:
            print(f"Error consultando SciELO: {e}")

        return articles

    def search_refseek(self, query, year=None, limit=20):
        """Consulta el buscador académico RefSeek utilizando Selenium en modo headless."""
        articles = []
        search_query = query
        if year and str(year).isdigit():
            search_query += f" year:{year}"

        chrome_options = Options()
        chrome_options.add_argument("--headless")
        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-dev-shm-usage")
        chrome_options.add_argument("--window-size=1920,1080")
        prefs = {"profile.managed_default_content_settings.images": 2}
        chrome_options.add_experimental_option("prefs", prefs)

        driver = None
        try:
            driver = webdriver.Chrome(options=chrome_options)
            base_url = "https://www.refseek.com/search"
            results_per_page = 10
            start = 0
            seen_links = set()
            
            max_pages = 5
            for page in range(max_pages):
                if len(articles) >= limit:
                    break
                
                params = {
                    'q': search_query,
                    'start': start
                }
                url = base_url + '?' + urlencode(params)
                
                driver.get(url)
                
                try:
                    wait = WebDriverWait(driver, 10)
                    wait.until(EC.presence_of_all_elements_located((By.CSS_SELECTOR, ".gsc-webResult")))
                except TimeoutException:
                    break
                
                soup = BeautifulSoup(driver.page_source, 'html.parser')
                result_blocks = soup.select(".gsc-webResult")
                
                if not result_blocks:
                    break
                
                page_added = 0
                for block in result_blocks:
                    if len(articles) >= limit:
                        break
                    
                    title_elem = block.select_one("a.gs-title")
                    if not title_elem:
                        continue
                    
                    title = title_elem.get_text(strip=True)
                    link = title_elem.get("href")
                    
                    if not title or not link:
                        continue
                    
                    if link in seen_links:
                        continue
                    seen_links.add(link)
                    
                    snippet_elem = block.select_one(".gs-snippet")
                    snippet = snippet_elem.get_text(strip=True) if snippet_elem else "Resumen no disponible"
                    
                    year_val = "N/D"
                    year_match = re.search(r'\b(19|20)\d{2}\b', title + " " + snippet)
                    if year_match:
                        year_val = year_match.group(0)
                        
                    articles.append({
                        'title': title,
                        'abstract': snippet,
                        'link': link,
                        'year': year_val,
                        'source': 'RefSeek'
                    })
                    page_added += 1
                
                if page_added == 0:
                    break
                
                start += results_per_page
                time.sleep(random.uniform(1.0, 2.0))
                
        except Exception as e:
            print(f"Error consultando RefSeek: {e}")
        finally:
            if driver:
                try:
                    driver.quit()
                except Exception:
                    pass
                    
        return articles

    def search_all(self, query, sources, year=None, sort_by="relevance", lang="any", include_patents=False, include_citations=True, limit=20):
        """Orquesta la búsqueda llamando a cada fuente seleccionada de manera balanceada."""
        all_results = []
        if not sources:
            return all_results
        
        limit_per_source = max(limit // len(sources), 5)
        
        for source in sources:
            if source == "Google Scholar":
                results = self.search_google_scholar(
                    query, year=year, sort_by=sort_by, lang=lang, 
                    include_patents=include_patents, include_citations=include_citations, 
                    limit=limit_per_source
                )
                all_results.extend(results)
            elif source == "Semantic Scholar":
                results = self.search_semantic_scholar(query, year=year, limit=limit_per_source)
                all_results.extend(results)
            elif source == "arXiv":
                results = self.search_arxiv(query, year=year, limit=limit_per_source)
                all_results.extend(results)
            elif source == "PubMed":
                results = self.search_pubmed(query, year=year, limit=limit_per_source)
                all_results.extend(results)
            elif source == "SciELO":
                results = self.search_scielo(query, year=year, limit=limit_per_source)
                all_results.extend(results)
            elif source == "RefSeek":
                results = self.search_refseek(query, year=year, limit=limit_per_source)
                all_results.extend(results)
                
        return all_results[:limit]
