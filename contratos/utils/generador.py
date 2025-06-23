from typing import Optional, Dict, Any, List, Tuple
from pathlib import Path
import yaml
import requests
import json
from sentence_transformers import SentenceTransformer, util
import numpy as np
import re
import spacy
from unidecode import unidecode
from genson import SchemaBuilder

OLLAMA_API_URL = "http://localhost:11434/api/generate"
LLM_MODEL = "mistral:7b"

try:
    nlp = spacy.load('es_core_news_sm')
except OSError:
    print("Modelo de spaCy 'es_core_news_sm' no encontrado. Ejecuta: python -m spacy download es_core_news_sm")
    nlp = None
modelo = SentenceTransformer('all-MiniLM-L6-v2')
HTTP_METHOD_MAP = {
    'get': ['consultar', 'obtener', 'buscar', 'recuperar', 'leer', 'listar'],
    'post': ['crear', 'agregar', 'registrar', 'insertar', 'generar', 'alta'],
    'put': ['actualizar', 'modificar', 'editar', 'cambiar'],
    'delete': ['eliminar', 'borrar', 'quitar', 'remover', 'baja']
}


def _sanitize_for_path(text: str, use_dashes_for_spaces: bool = True) -> str:
    if not isinstance(text, str): return ""
    text_con_ni = text.replace('ñ', 'ni').replace('Ñ', 'Ni')
    text_sin_acentos = unidecode(text_con_ni)
    lower_text = text_sin_acentos.lower()
    text_sin_especiales = re.sub(r'[^a-z0-9\s-]', '', lower_text)
    if use_dashes_for_spaces:
        final_text = text_sin_especiales.replace(' ', '-')
    else:
        final_text = text_sin_especiales.replace(' ', '')
    final_text = re.sub(r'-+', '-', final_text)
    return final_text


def _generar_respuestas_estandar(method: str, resource_name: str, info_path: str) -> Dict[str, Dict]:
    """Genera las respuestas estándar según el método HTTP."""

    # --- (Las definiciones de los "examples" que hicimos antes no cambian) ---
    error_400_example = {
        "codigo": f"400.{info_path}.400001",
        "mensaje": "El servidor no pudo interpretar la solicitud dada una sintaxis inválida.",
        "folio": "202406232439576fd108c10Z05NOG",
        "info": f"https://baz-developer.bancoazteca.com.mx/info#400.{info_path}.400001",
        "detalles": ["Parametros incorrectos."]
    }
    error_401_example = {
        "codigo": f"401.{info_path}.401001",
        "mensaje": "No estas autorizado, favor de validar",
        "folio": "202406232439576fd108c10Z05NOG",
        "info": f"https://baz-developer.bancoazteca.com.mx/info#401.{info_path}.401001",
        "detalles": ["El x-id-acceso está expirado o no es válido, favor de solicitar uno nuevo"]
    }
    error_500_example = {
        "codigo": f"500.{info_path}.500001",
        "mensaje": "Ocurrio algo inesperado.",
        "folio": "202406232439576fd108c10Z05NOG",
        "info": f"https://baz-developer.bancoazteca.com.mx/info#500.{info_path}.500001",
        "detalles": ["Error interno del servidor."]
    }
    success_no_result_example = {"mensaje": "Operación exitosa", "folio": "202406232439576fd108c10Z05NOG"}
    success_with_result_example = {"mensaje": "Operación exitosa", "resultados": [],
                                   "folio": "202406232439576fd108c10Z05NOG"}
    error_404_not_found_example = {"codigo": f"404.{info_path}.404001", "mensaje": "Recurso no encontrado.",
                                   "folio": "202406232439576fd108c10Z05NOG",
                                   "info": f"https://baz-developer.bancoazteca.com.mx/info#404.{info_path}.404001",
                                   "detalles": ["El recurso solicitado no existe."]}
    error_404_no_results_example = {"codigo": f"404.{info_path}.404001", "mensaje": "No se encontraron resultados.",
                                    "folio": "202406232439576fd108c10Z05NOG",
                                    "info": f"https://baz-developer.bancoazteca.com.mx/info#404.{info_path}.404001",
                                    "detalles": ["No se encontraron elementos que coincidan con los criterios."]}

    base_responses = {
        "400": {
            "description": "Solicitud incorrecta.",
            "schema": {"$ref": "#/definitions/error400"},
            "examples": {"application/json": json.dumps(error_400_example, indent=2, ensure_ascii=False)}
        },
        "500": {
            "description": "Error interno de servidor.",
            "schema": {"$ref": "#/definitions/error500"},
            "examples": {"application/json": json.dumps(error_500_example, indent=2, ensure_ascii=False)}
        }
    }

    response_401 = {
        "description": "Sin Autorización.",
        "schema": {"$ref": "#/definitions/error401"},
        "examples": {"application/json": json.dumps(error_401_example, indent=2, ensure_ascii=False)}
    }

    method_specific = {}

    if method == "post":
        method_specific = {
            "201": {"description": "Elemento creado.", "schema": {"$ref": "#/definitions/response"},
                    "examples": {
                        "application/json": json.dumps(success_no_result_example, indent=2, ensure_ascii=False)}},
            "404": {"description": "Recurso no encontrado.", "schema": {"$ref": "#/definitions/error404"}, "examples": {
                "application/json": json.dumps(error_404_not_found_example, indent=2,
                                               ensure_ascii=False)}} if "busquedas" in resource_name.lower() else None,
            "401": response_401  # <-- CAMBIO: Se añade 401 explícitamente a POST
        }
    elif method == "put":
        method_specific = {
            "200": {"description": "Operación exitosa.", "schema": {"$ref": "#/definitions/response"},
                    "examples": {
                        "application/json": json.dumps(success_no_result_example, indent=2, ensure_ascii=False)}},
            "401": response_401  # <-- CAMBIO: Se añade 401 explícitamente a PUT
        }
    elif method == "get":
        method_specific = {
            "200": {"description": "Operación exitosa.",
                    "schema": {"$ref": "#/definitions/response" + resource_name.replace(" ", "") + "Get"}, "examples": {
                    "application/json": json.dumps(success_with_result_example, indent=2, ensure_ascii=False)}},
            "404": {"description": "No encontrado.", "schema": {"$ref": "#/definitions/error404"}, "examples": {
                "application/json": json.dumps(error_404_no_results_example, indent=2,
                                               ensure_ascii=False)}} if "busquedas" in resource_name.lower() else None
        }
    elif method == "delete":
        method_specific = {
            "200": {"description": "Operación exitosa.", "schema": {"$ref": "#/definitions/response"},
                    "examples": {
                        "application/json": json.dumps(success_no_result_example, indent=2, ensure_ascii=False)}}
        }

    method_specific = {k: v for k, v in method_specific.items() if v is not None}
    return {**method_specific, **base_responses}

class RAGGenerator:
    def __init__(self, datasets_dir: str = "datasets", knowledge_base_dir: str = "knowledge_base"):
        self.datasets_dir = Path(datasets_dir)
        self.examples = self._load_examples()
        if self.examples:
            self._prepare_embeddings()
        else:
            self.corpus_embeddings = None
        self.knowledge_base_dir = Path(knowledge_base_dir)
        self.resources_kb = self._load_resources_kb()
        if self.resources_kb:
            self._prepare_resource_embeddings()
        else:
            self.resource_embeddings = None

    def _load_resources_kb(self) -> Dict[str, List[str]]:
        resource_file = self.knowledge_base_dir / "resources.yaml"
        if not resource_file.exists():
            print(f"ADVERTENCIA: No se encontró la base de conocimiento de recursos en {resource_file}")
            return {}
        try:
            with open(resource_file, 'r', encoding='utf-8') as f:
                return yaml.safe_load(f)
        except Exception as e:
            print(f"Error al cargar la base de conocimiento de recursos: {e}")
            return {}

    def _prepare_resource_embeddings(self):
        self.resource_phrases, self.resource_map = [], []
        for resource_name, phrases in self.resources_kb.items():
            for phrase in phrases:
                self.resource_phrases.append(phrase)
                self.resource_map.append(resource_name)
        if self.resource_phrases: self.resource_embeddings = modelo.encode(self.resource_phrases,
                                                                           convert_to_tensor=True)

    def find_best_resource(self, query: str) -> Optional[str]:
        if self.resource_embeddings is None: return None
        query_embedding = modelo.encode(query, convert_to_tensor=True)
        cos_scores = util.cos_sim(query_embedding, self.resource_embeddings)[0]
        best_match_idx = np.argmax(cos_scores)
        if cos_scores[best_match_idx] > 0.4: return self.resource_map[best_match_idx]
        return None

    def _load_examples(self) -> List[Dict[str, Any]]:
        examples = []
        if not self.datasets_dir.exists(): return examples
        for yaml_file in self.datasets_dir.glob("*.yaml"):
            try:
                with open(yaml_file, 'r', encoding='utf-8') as f:
                    content = yaml.safe_load(f)
                examples.append({"description": content.get("info", {}).get("description", ""),
                                 "title": content.get("info", {}).get("title", ""), "content": content,
                                 "file": yaml_file.name})
            except Exception as e:
                print(f"Error al cargar {yaml_file}: {str(e)}")
        return examples

    def _prepare_embeddings(self):
        self.corpus = [ex["description"] for ex in self.examples]
        if self.corpus: self.corpus_embeddings = modelo.encode(self.corpus, convert_to_tensor=True)

    def find_similar_examples(self, query: str, top_k: int = 3) -> List[Dict[str, Any]]:
        if self.corpus_embeddings is None or not self.examples: return []
        query_embedding = modelo.encode(query, convert_to_tensor=True)
        cos_scores = util.cos_sim(query_embedding, self.corpus_embeddings)[0]
        top_indices = np.argsort(-cos_scores.cpu())[:top_k]
        return [{**self.examples[idx], "score": float(cos_scores[idx])} for idx in top_indices if cos_scores[idx] > 0.5]

    def generate_from_rag(self, prompt: str, top_k: int = 3) -> Dict[str, Any]:
        similar_examples = self.find_similar_examples(prompt, top_k)
        if similar_examples:
            best_example = similar_examples[0]
            titulo, descripcion = best_example["title"], best_example["description"]
        else:
            titulo, _ = generar_titulo_descripcion_inteligente(prompt)
            descripcion = prompt
        base_contract = {
            "swagger": "2.0", "info": {"version": "1.0", "title": titulo, "description": descripcion},
            "host": "dev-api.bancoazteca.com.mx:8080", "basePath": "/api/v1", "schemes": ["https"],
            "produces": ["application/json"], "consumes": ["application/json"],
            "securityDefinitions": {"Bearer": {"description": (
                "Para acceder a la API se debe pasar un token válido en todas las consultas. La siguiente sintaxis se debe utilizar en el encabezado 'Authorization' : Bearer: 2zzLJmBAtTNIU8nF8e8XbmDvaNGs"),
                                               "type": "apiKey", "name": "Authorization", "in": "header"}},
            "security": [{"Bearer": []}]
        }
        if similar_examples:
            best_example = similar_examples[0]
            base_contract["basePath"] = best_example["content"].get("basePath", base_contract["basePath"])
        return base_contract


def generar_titulo_descripcion_inteligente(texto: str) -> Tuple[str, str]:
    if not nlp:
        match = re.search(r'gestionar ([\w\s]+)', texto, re.IGNORECASE)
        entidad = match.group(1).strip().title() if match else 'Recurso'
        return f"API Gestión {entidad}", f"API para la gestión de {entidad}"
    doc = nlp(texto.lower())
    verbos_clave = ["gestionar", "administrar", "consultar", "crear", "obtener", "manejar"]
    entidad = "Recurso"
    for token in doc:
        if token.lemma_ in verbos_clave:
            for child in token.rights:
                if child.pos_ in ["NOUN", "PROPN"]:
                    entidad = " ".join([t.text for t in child.subtree]).title()
                    return f"API Gestión {entidad}", texto
    if doc.noun_chunks:
        entidad = max([chunk.text for chunk in doc.noun_chunks], key=len).title()
    palabras_a_quitar = ["El ", "La ", "Los ", "Las ", "Un ", "Una "]
    for p in palabras_a_quitar:
        if entidad.startswith(p): entidad = entidad[len(p):]
    return f"API Gestión {entidad}", texto


rag_generator = RAGGenerator()

def _build_llm_prompt(texto_operacion: str) -> str:
    """Construye el prompt de ingeniería para la extracción de entidades."""
    return f"""
Eres un experto diseñador de APIs que habla español. Tu tarea es analizar la descripción de un endpoint y extraer tres piezas clave de información: el Recurso Principal, el Verbo de Acción y un Resumen.

Reglas:
- El Recurso Principal debe ser el sustantivo más importante, siempre en plural y con la primera letra en mayúscula (ej. "Clientes", "Polizas").
- El Verbo de Acción debe ser el verbo principal en infinitivo (ej. "consultar", "crear", "eliminar").
- El Resumen debe ser una frase corta que describa la acción.
- Debes devolver tu respuesta ÚNICAMENTE en formato JSON, sin explicaciones.

Ejemplo 1:
Descripción: "Endpoint para dar de alta un nuevo cliente en el sistema de onboarding."
Respuesta JSON:
{{
  "recurso": "Clientes",
  "verbo": "alta",
  "resumen": "Alta de un nuevo cliente"
}}

Ejemplo 2:
Descripción: "Permite la consulta de las pólizas de un asegurado por su número de identificación."
Respuesta JSON:
{{
  "recurso": "Polizas",
  "verbo": "consultar",
  "resumen": "Consulta de pólizas por ID"
}}

Ahora, analiza la siguiente descripción:

Descripción: "{texto_operacion}"
Respuesta JSON:
"""


def analizar_operacion_con_llm(texto_operacion: str) -> Optional[Dict[str, Any]]:
    """Intenta analizar la operación usando un LLM."""
    prompt = _build_llm_prompt(texto_operacion)
    data = {
        "model": LLM_MODEL,
        "prompt": prompt,
        "stream": False,
        "format": "json"
    }
    try:
        response = requests.post(OLLAMA_API_URL, json=data, timeout=15)
        response.raise_for_status()

        print("Respuesta cruda del LLM:", response.text)

        response_text = response.text.strip().splitlines()[-1]
        extracted_data = json.loads(response_text)

        recurso = extracted_data.get("recurso", "Recurso")
        verbo = extracted_data.get("verbo", "accion")

        summary = extracted_data.get("resumen", texto_operacion)
        description = texto_operacion

        method = 'post'
        for http_method, verbos in HTTP_METHOD_MAP.items():
            if verbo in verbos:
                method = http_method
                break

        return {
            "method": method,
            "path": f"/{_sanitize_for_path(recurso)}",
            "summary": summary,
            "description": description,
            "tags": [recurso],
            "resource_name": recurso
        }
    except (requests.RequestException, json.JSONDecodeError, KeyError) as e:
        print(f"ADVERTENCIA: Falló la llamada al LLM ({e}). Usando método de fallback.")
        return None


def analizar_operacion_con_rag_y_spacy(texto_operacion: str) -> Dict[str, Any]:
    """Fallback: Analiza usando RAG de recursos y, si falla, spaCy de forma mejorada."""
    recurso_canonico = rag_generator.find_best_resource(texto_operacion)

    if not recurso_canonico and nlp:
        doc_fallback = nlp(texto_operacion.lower())
        frases_nominales = list(doc_fallback.noun_chunks)
        if frases_nominales:
            frase_recurso = max(frases_nominales, key=len)
            recurso_canonico = frase_recurso.root.text.capitalize()
            if not recurso_canonico.lower().endswith('s'):
                recurso_canonico += 's'
        else:
            recurso_canonico = "RecursoGeneral"
    elif not recurso_canonico:
        recurso_canonico = "RecursoGeneral"

    doc = nlp(texto_operacion.lower()) if nlp else None
    method = 'post'
    verbo_lemma = 'Acción sobre'

    if doc:
        method_found = False
        for token in doc:
            if token.pos_ == "VERB":
                for http_method, verbos in HTTP_METHOD_MAP.items():
                    if token.lemma_ in verbos:
                        method = http_method
                        verbo_lemma = token.lemma_.capitalize()
                        method_found = True
                        break
                if method_found:
                    break

    summary_generado = f"{verbo_lemma} {recurso_canonico}"

    return {
        "method": method,
        "path": f"/{_sanitize_for_path(recurso_canonico)}",
        "summary": summary_generado,
        "description": texto_operacion,
        "tags": [recurso_canonico],
        "resource_name": recurso_canonico
    }


def analizar_operacion(texto_operacion: str) -> Dict[str, Any]:
    """
    Función principal que orquesta el análisis: intenta con LLM y si falla, usa RAG/spaCy.
    """
    resultado_llm = analizar_operacion_con_llm(texto_operacion)
    if resultado_llm:
        return resultado_llm
    else:
        return analizar_operacion_con_rag_y_spacy(texto_operacion)


def _generar_definicion_y_ref(json_data: Optional[Dict], resource_name: str, method: str, req_or_res: str) -> Tuple[
    Optional[Dict], Optional[Dict]]:
    # ... (sin cambios)
    if not json_data: return None, None
    definition_name = f"{req_or_res}{resource_name.replace(' ', '')}{method.capitalize()}"
    builder = SchemaBuilder()
    builder.add_object(json_data)
    schema = builder.to_schema()
    schema.pop('$schema', None)
    reference = {"schema": {"$ref": f"#/definitions/{definition_name}"}}
    return {definition_name: schema}, reference


def generar_endpoints(input_json: Optional[Dict[str, Any]], output_json: Optional[Dict[str, Any]],
                      operaciones: List[str], info_path: str) -> Tuple[Dict, Dict]:
    paths, definitions = {}, {}
    if not operaciones: return {}, {}

    definitions.update({
        "error400": {
            "type": "object",
            "required": ["codigo", "mensaje", "folio", "info", "detalles"],
            "properties": {
                "codigo": {
                    "type": "string",
                    "description": "Código del error",
                    # Añadir f''
                    "example": f"400.{info_path}.400001"
                },
                "mensaje": {
                    "type": "string",
                    "description": "Descripción del error",
                    "example": "El servidor no pudo interpretar la solicitud dada una sintaxis inválida."
                },
                "folio": {
                    "type": "string",
                    "description": "Número de folio de la operación",
                    "example": "202406232439576fd108c10Z05NOG"
                },
                "info": {
                    "type": "string",
                    "description": "Rutas de ayuda para atender el error",
                     # Añadir f''
                    "example": f"https://baz-developer.bancoazteca.com.mx/info#400.{info_path}.400001"
                },
                "detalles": {
                    "type": "array",
                    "description": "Lista de errores",
                    "items": {
                        "type": "string",
                        "description": "Lista de detalles de errores.",
                        "example": "Parametros incorrectos."
                    }
                }
            }
        },
        "error401": {
            "type": "object",
            "required": ["codigo", "mensaje", "folio", "info", "detalles"],
            "properties": {
                "codigo": {
                    "type": "string",
                    "description": "Entrada incorrecta.",
                    # Añadir f''
                    "example": f"401.{info_path}.401001"
                },
                "mensaje": {
                    "type": "string",
                    "description": "Descripción del error.",
                    "example": "No estas autorizado, favor de validar"
                },
                "folio": {
                    "type": "string",
                    "description": "Número de folio de la operación.",
                    "example": "202406232439576fd108c10Z05NOG"
                },
                "info": {
                    "type": "string",
                    "description": "Rutas de ayuda para atender el error.",
                    # Añadir f''
                    "example": f"https://baz-developer.bancoazteca.com.mx/info#401.{info_path}.401001"
                },
                "detalles": {
                    "type": "array",
                    "description": "Lista de detalles de errores.",
                    "items": {
                        "type": "string",
                        "description": "Lista de detalles de errores.",
                        "example": "El x-id-acceso está expirado o no es válido, favor de solicitar uno nuevo"
                    }
                }
            }
        },
        "error404": {
            "type": "object",
            "required": ["codigo", "mensaje", "folio", "info", "detalles"],
            "properties": {
                "codigo": {
                    "type": "string",
                    "description": "Código del error",
                    # Añadir f''
                    "example": f"404.{info_path}.404002"
                },
                "mensaje": {
                    "type": "string",
                    "description": "Descripción del error",
                    "example": "Información no encontrada, favor de validar."
                },
                "folio": {
                    "type": "string",
                    "description": "Número de folio de la operación",
                    "example": "202406232439576fd108c10Z05NOG"
                },
                "info": {
                    "type": "string",
                    "description": "Rutas de ayuda para atender el error",
                    # Añadir f''
                    "example": f"https://baz-developer.bancoazteca.com.mx/info#404.{info_path}.404002"
                },
                "detalles": {
                    "type": "array",
                    "description": "Lista de errores",
                    "items": {
                        "type": "string",
                        "description": "Lista de detalles de errores.",
                        "example": "No se obtuvo información relacionada a la consulta."
                    }
                }
            }
        },
        "error500": {
            "type": "object",
            "required": ["codigo", "mensaje", "folio", "info", "detalles"],
            "properties": {
                "codigo": {
                    "type": "string",
                    "description": "Código del error",
                    # Añadir f''
                    "example": f"500.{info_path}.500001"
                },
                "mensaje": {
                    "type": "string",
                    "description": "Descripción del error",
                    "example": "Ocurrio algo inesperado."
                },
                "folio": {
                    "type": "string",
                    "description": "Número de folio de la operación",
                    "example": "202406232439576fd108c10Z05NOG"
                },
                "info": {
                    "type": "string",
                    "description": "Rutas de ayuda para atender el error",
                    # Añadir f''
                    "example": f"https://baz-developer.bancoazteca.com.mx/info#500.{info_path}.500001"
                },
                "detalles": {
                    "type": "array",
                    "description": "Lista de errores",
                    "items": {
                        "type": "string",
                        "description": "Lista de detalles de errores.",
                        "example": "Error interno del servidor."
                    }
                }
            }
        },
        "response": {
            "type": "object",
            "required": ["mensaje", "folio"],
            "properties": {
                "mensaje": {
                    "type": "string",
                    "description": "Mensaje de éxito de la operación.",
                    "example": "Operación exitosa"
                },
                "folio": {
                    "type": "string",
                    "description": "Número de folio de la operación.",
                    "example": "202406232439576fd108c10Z05NOG"
                }
            }
        }
    })


    for operacion_str in operaciones:
        endpoint_info = analizar_operacion(operacion_str)
        resource_name, method = endpoint_info.get("resource_name", "Default"), endpoint_info.get("method", "post")
        req_def, req_ref = _generar_definicion_y_ref(input_json, resource_name, method, "request")
        if req_def: definitions.update(req_def)
        res_def, res_ref = _generar_definicion_y_ref(output_json, resource_name, method, "response")
        if res_def: definitions.update(res_def)

        parameters = []
        if req_ref:
            parameters.append({
                "in": "body",
                "name": "body",
                "required": True,
                "description": "Información de entrada para la operación.",
                **req_ref
            })

        responses = _generar_respuestas_estandar(method, resource_name, info_path)

        path_item = {
            method: {
                "tags": endpoint_info["tags"],
                "summary": endpoint_info["summary"],
                "description": endpoint_info["description"],
                "produces": ["application/json"],
                "consumes": ["application/json"],
                "parameters": parameters,
                "responses": responses,
                "security": [{"Bearer": []}]
            }
        }
        paths[endpoint_info["path"]] = path_item
    return paths, definitions