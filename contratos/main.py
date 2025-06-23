import traceback
from typing import Optional, Dict, Any, List
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from fastapi import FastAPI, HTTPException
import yaml
import re

from utils.generador import rag_generator, generar_endpoints, _sanitize_for_path

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

class RequestData(BaseModel):
    prompt: str
    model: Optional[str] = "mistral:7b"
    temperature: Optional[float] = 0.5
    input_json: Optional[Dict[str, Any]] = None
    output_json: Optional[Dict[str, Any]] = None
    area: Optional[str] = None
    unidad: Optional[str] = None
    subarea: Optional[str] = None
    proyecto: Optional[str] = None
    folio: Optional[str] = None
    operaciones: Optional[List[str]] = []

def construir_encabezado_con_rag(request: RequestData) -> dict:
    try:
        contrato = rag_generator.generate_from_rag(request.prompt)
        partes_path = [
            _sanitize_for_path(request.area or ""),
            _sanitize_for_path(request.unidad or ""),
            _sanitize_for_path(request.subarea or ""),
            _sanitize_for_path(request.proyecto or "", use_dashes_for_spaces=False)
        ]
        titulo_api = contrato.get("info", {}).get("title", "")
        titulo_limpio = re.sub(r'api', '', titulo_api, flags=re.IGNORECASE).strip()
        partes_path.append(_sanitize_for_path(titulo_limpio))
        base_path_final = "/" + "/".join(filter(None, partes_path)) + "/v1"
        contrato["basePath"] = base_path_final
        return contrato
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Error en construir_encabezado_con_rag: {str(e)}")

@app.post("/generar-yaml/")
async def generar_yaml(request: RequestData):
    try:
        encabezado = construir_encabezado_con_rag(request)

        base_path_para_info = encabezado.get("basePath", "").strip('/v1').strip('/')

        path_con_guiones = base_path_para_info.replace('/', '-')

        partes = path_con_guiones.split('-')
        partes_capitalizadas = [parte.capitalize() for parte in partes]
        info_path_dinamico = "-".join(partes_capitalizadas)

        paths_generados, definitions_generadas = generar_endpoints(
            request.input_json or {},
            request.output_json or {},
            request.operaciones or [],
            info_path=info_path_dinamico
        )

        contrato = {
            "swagger": encabezado.get("swagger"),
            "info": encabezado.get("info"),
            "host": encabezado.get("host"),
            "basePath": encabezado.get("basePath"),
            "schemes": encabezado.get("schemes"),
            "produces": encabezado.get("produces"),
            "consumes": encabezado.get("consumes"),
            "securityDefinitions": encabezado.get("securityDefinitions"),
            "security": encabezado.get("security"),
            "paths": paths_generados,
            "definitions": definitions_generadas
        }
        contrato_limpio = {k: v for k, v in contrato.items() if v is not None}

        return {"yaml": yaml.dump(contrato_limpio, sort_keys=False, allow_unicode=True)}

    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Error interno al generar YAML: {str(e)}")
