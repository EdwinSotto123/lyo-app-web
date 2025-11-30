import os
import json
import psycopg2
from psycopg2.extras import RealDictCursor
import google.generativeai as genai
from dotenv import load_dotenv
import time

# Cargar variables de entorno
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(BASE_DIR, '.env'))

# Configuración de Base de Datos
DB_CONFIG = {
    "dbname": "mi_db",
    "user": "admin",
    "password": "admin123",
    "host": "localhost",
    "port": "5432"
}

# Configuración de Gemini
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
if not GEMINI_API_KEY:
    raise ValueError("❌ Error: GEMINI_API_KEY no encontrada en .env")

genai.configure(api_key=GEMINI_API_KEY)

# Usamos 1.5 Flash (2.5 aún no es público estándar, ajusta si tienes acceso beta)
MODEL_NAME = "gemini-2.5-flash" 

PROMPT_FILE = os.path.join(os.path.dirname(__file__), "prompt.txt")
try:
    with open(PROMPT_FILE, "r", encoding="utf-8") as f:
        SYSTEM_PROMPT = f.read()
except FileNotFoundError:
    print(f"⚠️ Advertencia: No se encontró {PROMPT_FILE}.")
    SYSTEM_PROMPT = "Eres un clasificador. Devuelve JSON."

def get_db_connection():
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        return conn
    except Exception as e:
        print(f"❌ Error DB: {e}")
        return None

def get_contact_info(conn, user_id):
    """Busca información extendida del contacto en la tabla contactos"""
    if not user_id: return None
    try:
        cur = conn.cursor(cursor_factory=RealDictCursor)
        # Intentar coincidencia exacta o con prefijo +
        # Buscamos dentro de los valores del JSONB identifiers
        query = """
            SELECT nombre, identifiers, notas 
            FROM contactos 
            WHERE EXISTS (
                SELECT 1 FROM jsonb_each_text(identifiers) 
                WHERE value = %s OR value = %s
            )
        """
        cur.execute(query, (str(user_id), f"+{user_id}"))
        row = cur.fetchone()
        
        if not row:
            # Intento fallback: búsqueda parcial (útil si el formato varía)
            cur.execute("SELECT nombre, identifiers, notas FROM contactos WHERE identifiers::text LIKE %s", (f'%{user_id}%',))
            row = cur.fetchone()
            
        return row
    except Exception as e:
        print(f"⚠️ Error buscando contacto {user_id}: {e}")
        return None

def classify_interaction(content, context, source):
    """Clasifica el texto usando Gemini y el System Prompt"""
    model = genai.GenerativeModel(MODEL_NAME)
    
    user_message = f"""
    ANALIZA ESTO:
    FUENTE: {source}
    CONTEXTO TÉCNICO: {context}
    CONTENIDO:
    {content}
    """
    
    # Combinar System Prompt + User Message
    full_prompt = f"{SYSTEM_PROMPT}\n\n{user_message}"
    
    try:
        response = model.generate_content(full_prompt)
        text_response = response.text.strip()
        
        # Limpieza básica de Markdown
        if text_response.startswith("```json"):
            text_response = text_response[7:]
        if text_response.endswith("```"):
            text_response = text_response[:-3]
            
        return json.loads(text_response.strip())
        
    except Exception as e:
        print(f"❌ Error Gemini: {e}")
        return None

# Prompt para el Generador de Instrucciones
INSTRUCTION_SYSTEM_PROMPT = """
Eres un orquestador de tareas para un sistema de agentes IA.
Tu objetivo es convertir un análisis de clasificación en una instrucción accionable y precisa para un agente especializado.

ROLES DE AGENTES:
- AGENTE_CALENDARIO: Manejo de agenda, reuniones, disponibilidad.
- AGENTE_COMUNICACION: Redacción y envío de mensajes (Email, WhatsApp, LinkedIn).
- AGENTE_RAG: Búsqueda de información en base de conocimiento.
- AGENTE_SUPERVISOR: Casos complejos, quejas, escalamiento humano.

REGLAS DE ESTADO:
- "PENDIENTE": Acciones seguras (buscar, leer, agendar si está confirmado).
- "APROBACION": Acciones delicadas (enviar mensajes externos, compras).

REQUISITO CRÍTICO PARA 'instruccion_natural':
La instrucción debe ser AUTOCONTENIDA y EXHAUSTIVA. Debe incluir explícitamente:
1. IDENTIFICACIÓN COMPLETA: Extrae TODOS los datos disponibles del contexto técnico (Nombre real, Email, Teléfono, Cargo, Empresa). No uses solo el ID si hay más info.
2. CONTEXTO: Qué dijo exactamente o qué solicitó (Resumen completo del mensaje).
3. ACCIÓN: Qué debe hacer el agente paso a paso.
Ejemplo: "El usuario Juan Pérez (juan@email.com, +51999...) solicitó una reunión. Revisa disponibilidad..."

SALIDA JSON:
{
    "agente_asignado": "STRING",
    "estado": "PENDIENTE" | "APROBACION",
    "instruccion_natural": "Instrucción detallada con TODO el contexto...",
    "contexto_operativo": { "urgencia": 1-5, "datos_clave": {...} }
}
"""

def generate_agentic_instruction(ai_result, source, content, context_tecnico, user_id):
    """
    Genera una instrucción en lenguaje natural usando Gemini.
    """
    # 1. FILTRADO RÁPIDO
    categoria = ai_result.get("categoria_macro")
    accion = ai_result.get("accion_sugerida")
    if categoria == "IRRELEVANTE" or accion in ["IGNORAR", "ARCHIVAR"]:
        return None, None, None, None

    model = genai.GenerativeModel(MODEL_NAME)
    
    # Parsear contexto técnico si es string
    context_str = context_tecnico
    if isinstance(context_tecnico, dict):
        context_str = json.dumps(context_tecnico, ensure_ascii=False)
    
    # 2. PREPARAR PROMPT
    user_message = f"""
    GENERA LA INSTRUCCIÓN PARA ESTE CASO:
    
    METADATA:
    - Fuente: {source}
    - Usuario ID: {user_id}
    
    CONTEXTO TÉCNICO (DATOS DE CONTACTO, EMAILS, NOMBRES):
    {context_str}
    
    ANÁLISIS PREVIO (JSON):
    {json.dumps(ai_result, ensure_ascii=False)}
    
    CONTENIDO ORIGINAL:
    {content}
    """
    
    full_prompt = f"{INSTRUCTION_SYSTEM_PROMPT}\n\n{user_message}"
    
    try:
        # 3. LLAMADA A GEMINI
        response = model.generate_content(full_prompt)
        text_response = response.text.strip()
        
        # Limpieza de Markdown
        if text_response.startswith("```json"):
            text_response = text_response[7:]
        if text_response.endswith("```"):
            text_response = text_response[:-3]
            
        data = json.loads(text_response.strip())
        
        # 4. EXTRACCIÓN DE DATOS
        agente = data.get("agente_asignado", f"AGENTE_{categoria}")
        estado = data.get("estado", "PENDIENTE")
        instruccion = data.get("instruccion_natural", "Procesar interacción.")
        contexto = data.get("contexto_operativo", {})
        
        # Enriquecer contexto si falta info
        if "origen" not in contexto: contexto["origen"] = source
        if "usuario_id" not in contexto: contexto["usuario_id"] = user_id
        if "original_context" not in contexto: contexto["original_context"] = context_tecnico

        return agente, estado, instruccion, contexto

    except Exception as e:
        print(f"❌ Error en Generación de Instrucción: {e}")
        resumen = ai_result.get("resumen_corto", "Sin resumen")
        return "AGENTE_SUPERVISOR", "PENDIENTE", f"Error IA generando instrucción. Revisar: {resumen}", {"error": str(e)}


def process_pending_interactions():
    conn = get_db_connection()
    if not conn: return

    try:
        cur = conn.cursor(cursor_factory=RealDictCursor)
        
        print("🔍 Buscando interacciones PENDIENTES...")
        cur.execute("SELECT id, fuente, usuario_id, contenido_texto, contexto_tecnico FROM bitacora_universal WHERE estado_procesamiento = 'PENDIENTE'")
        rows = cur.fetchall()
        
        if not rows:
            print("✅ Nada pendiente.")
            return

        for row in rows:
            print(f"⚡ Procesando ID {row['id']}...")
            
            # 1. Clasificar
            ai_result = classify_interaction(row['contenido_texto'], row['contexto_tecnico'], row['fuente'])
            
            if ai_result:
                # 2. Generar Instrucción Agéntica
                agente, estado, instruccion, contexto = generate_agentic_instruction(
                    ai_result, row['fuente'], row['contenido_texto'], row['contexto_tecnico'], row['usuario_id']
                )
                
                # --- HARCODEAR DATOS DE CONTACTO EN LA INSTRUCCIÓN ---
                try:
                    # 1. Intentar buscar en DB Contactos (Fuente de Verdad)
                    contact_info = get_contact_info(conn, row['usuario_id'])
                    
                    c_name = "No especificado"
                    c_email = "No especificado"
                    c_phone = "No especificado"
                    c_notes = ""

                    if contact_info:
                        c_name = contact_info.get('nombre', 'Desconocido')
                        identifiers = contact_info.get('identifiers', {})
                        c_notes = contact_info.get('notas', '')
                        
                        # Extraer de identifiers
                        c_email = identifiers.get('email', 'No especificado')
                        c_phone = identifiers.get('whatsapp', identifiers.get('telefono', identifiers.get('phone', 'No especificado')))
                    else:
                        # 2. Fallback: Usar contexto técnico si no está en DB
                        ctx = row['contexto_tecnico']
                        if isinstance(ctx, str):
                            try: ctx = json.loads(ctx)
                            except: ctx = {}
                        
                        if isinstance(ctx, dict):
                            c_email = ctx.get('email', 'No especificado')
                            c_phone = ctx.get('whatsapp', ctx.get('phone', 'No especificado'))
                            c_name = ctx.get('contact_name', ctx.get('name', 'No especificado'))

                    header_contacto = (
                        f"DATOS DE CONTACTO (Verificados):\n"
                        f"- Nombre: {c_name}\n"
                        f"- Email: {c_email}\n"
                        f"- Teléfono: {c_phone}\n"
                        f"- Notas: {c_notes}\n"
                        f"----------------------------------------\n"
                    )
                    if instruccion:
                        instruccion = header_contacto + instruccion
                        
                except Exception as e:
                    print(f"⚠️ Error adjuntando datos de contacto: {e}")
                # -----------------------------------------------------

                # 3. Guardar en DB
                # 3a. Actualizar Bitácora
                cur.execute(
                    "UPDATE bitacora_universal SET ai_analisis = %s, estado_procesamiento = 'PROCESADO' WHERE id = %s",
                    (json.dumps(ai_result, ensure_ascii=False), row['id'])
                )
                
                # 3b. Insertar Tarea (si aplica)
                if agente and instruccion:
                    cur.execute(
                        """
                        INSERT INTO tasks_queue 
                        (bitacora_id, agente_asignado, estado, instruccion_natural, contexto_operativo)
                        VALUES (%s, %s, %s, %s, %s)
                        """,
                        (row['id'], agente, estado, instruccion, json.dumps(contexto, ensure_ascii=False))
                    )
                    print(f"  ↳ 📥 Tarea creada para {agente}: '{instruccion[:50]}...'")
                else:
                    print("  ↳ 🚫 Filtrado (Irrelevante)")
                
                conn.commit()
            
            time.sleep(1) # Rate limit friendly

    except Exception as e:
        print(f"❌ Error Loop: {e}")
        conn.rollback()
    finally:
        if conn: conn.close()

if __name__ == "__main__":
    process_pending_interactions()