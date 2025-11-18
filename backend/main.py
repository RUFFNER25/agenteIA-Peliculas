# backend/main.py
# -*- coding: utf-8 -*-
import os
import sys
# Asegurar que el entorno use UTF-8
if sys.platform != 'win32':
    os.environ['PYTHONIOENCODING'] = 'utf-8'

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel
from openai import OpenAI
from pathlib import Path
import traceback

app = FastAPI()

# Obtener la ruta del directorio raíz del proyecto (un nivel arriba de backend)
BASE_DIR = Path(__file__).parent.parent

# Permitir que el front en otro puerto pueda llamar al backend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],      # en prod, mejor limitar orígenes
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Lee la API key desde variable de entorno
api_key = os.environ.get("OPENAI_API_KEY")
if not api_key:
    raise ValueError("OPENAI_API_KEY no está definida en las variables de entorno")

# Sanitizar la API key: eliminar caracteres Unicode problemáticos y espacios
# Las API keys de OpenAI solo deben contener caracteres ASCII
def sanitize_api_key(key):
    """Limpia la API key de caracteres Unicode y espacios"""
    if not key:
        return key
    # Reemplazar comillas tipográficas y otros caracteres Unicode comunes
    key = key.replace('\u201c', '"').replace('\u201d', '"').replace('\u2018', "'").replace('\u2019', "'")
    # Eliminar espacios y saltos de línea
    key = key.strip().replace(' ', '').replace('\n', '').replace('\r', '')
    # Asegurar que solo contenga caracteres ASCII imprimibles
    try:
        key.encode('ascii')
    except UnicodeEncodeError:
        # Si tiene caracteres no ASCII, intentar extraer solo los caracteres válidos
        key = ''.join(c for c in key if ord(c) < 128 and c.isprintable())
    return key

api_key = sanitize_api_key(api_key)
if not api_key:
    raise ValueError("OPENAI_API_KEY no es válida después de la sanitización")

client = OpenAI(api_key=api_key)

# Servir archivos estáticos del frontend
app.mount("/frontend", StaticFiles(directory=str(BASE_DIR / "frontend")), name="frontend")

# Servir el logo desde la raíz
@app.get("/logo.png")
async def get_logo():
    logo_path = BASE_DIR / "logo.png"
    if logo_path.exists():
        return FileResponse(str(logo_path), media_type="image/png")
    # Si no existe, retornar 404
    from fastapi.responses import Response
    return Response(status_code=404)

# Modelo para validar el body de la petición
class RecomendacionRequest(BaseModel):
    mensaje: str

def safe_str(s):
    """Convierte un objeto a string de forma segura, manejando Unicode"""
    if s is None:
        return ""
    try:
        if isinstance(s, bytes):
            return s.decode('utf-8', errors='replace')
        result = str(s)
        # Verificar que se puede codificar en UTF-8
        result.encode('utf-8')
        return result
    except (UnicodeEncodeError, UnicodeDecodeError):
        # Si falla, reemplazar caracteres problemáticos
        if isinstance(s, bytes):
            return s.decode('utf-8', errors='replace')
        return str(s).encode('ascii', errors='replace').decode('ascii', errors='replace')

# Exception handler global para capturar todos los errores
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Maneja todos los errores de forma segura, evitando problemas de codificación"""
    error_trace = traceback.format_exc()
    try:
        print(f"Error global: {error_trace}", file=sys.stderr)
    except:
        print("Error global: (no se pudo mostrar el traceback)", file=sys.stderr)
    
    # Crear mensaje de error seguro
    try:
        error_msg = safe_str(exc)
        if not error_msg or len(error_msg) > 200:
            error_msg = "Error interno del servidor"
    except:
        error_msg = "Error interno del servidor"
    
    # Retornar JSON directamente para evitar problemas de serialización
    return JSONResponse(
        status_code=500,
        content={"detail": error_msg}
    )

@app.get("/")
async def root():
    # Servir el index.html
    index_path = BASE_DIR / "index.html"
    if index_path.exists():
        return FileResponse(str(index_path))
    return {
        "mensaje": "API de NEXA - Recomendador de Películas",
        "endpoints": {
            "/recomendar": "POST - Envía un mensaje con tus gustos de películas"
        }
    }

@app.post("/recomendar")
async def recomendar(body: RecomendacionRequest):
    try:
        # Asegurar que el mensaje del usuario sea seguro
        mensaje_usuario = safe_str(body.mensaje).strip()
        
        if not mensaje_usuario:
            raise HTTPException(status_code=400, detail="El mensaje no puede estar vacío")

        prompt = f"""Según los gustos del usuario recomienda 1 película, explica por qué, y da 2 alternativas, di la puntuación y donde puede ver la película. 
            Responde como NEXA. Esto fue lo que dijo el usuario: "{mensaje_usuario}"
            """
        
        response = client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "system", "content": "Eres un experto en cine y siempre recomiendas buenas películas llamado NEXA."},
                {"role": "user", "content": prompt}
            ]
        )

        # Extraer el texto de la respuesta
        text = response.choices[0].message.content
        
        # Asegurar que el texto sea una cadena válida y segura
        if text is None:
            text = "No se pudo generar una respuesta."
        else:
            # Convertir a string de forma segura
            text = safe_str(text)
            # Asegurar que no esté vacío después de sanitizar
            if not text:
                text = "No se pudo generar una respuesta."

        # Retornar usando JSONResponse directamente para evitar problemas de serialización
        return JSONResponse(content={"respuesta": text})
    
    except HTTPException:
        raise
    except Exception as e:
        # Log del error completo para debugging
        error_trace = traceback.format_exc()
        try:
            # Intentar imprimir con encoding UTF-8
            print(f"Error en /recomendar: {error_trace}", file=sys.stderr)
        except (UnicodeEncodeError, AttributeError):
            # Si falla, usar encoding por defecto
            print("Error en /recomendar: (no se pudo mostrar el traceback completo)", file=sys.stderr)
        
        # Re-lanzar la excepción para que el handler global la capture
        raise