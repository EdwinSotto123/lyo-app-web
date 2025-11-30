"""
LYO Classify Agent
Agente que clasifica interacciones entrantes usando Gemini
"""
import os
import sys
import json
from typing import Dict, Any, Optional
from datetime import datetime

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import google.generativeai as genai

from base_agent import BaseAgent
from database import get_db, get_contacts, get_tasks_queue, Contacts
from config import GEMINI_API_KEY, GEMINI_MODEL

# Cargar prompt del archivo
PROMPT_FILE = os.path.join(os.path.dirname(__file__), "prompt.txt")
try:
    with open(PROMPT_FILE, "r", encoding="utf-8") as f:
        SYSTEM_PROMPT = f.read()
except FileNotFoundError:
    SYSTEM_PROMPT = """Eres un clasificador de interacciones. Analiza el contenido y devuelve un JSON con:
{
    "categoria": "URGENTE|IMPORTANTE|NORMAL|SPAM",
    "tipo": "email|whatsapp|linkedin|calendar|other",
    "sentimiento": "positivo|negativo|neutro",
    "requiere_accion": true/false,
    "accion_sugerida": "descripción de la acción si aplica",
    "resumen": "resumen breve del contenido"
}"""


class ClassifyAgent(BaseAgent):
    """
    Agente clasificador que analiza interacciones entrantes.
    
    Clasifica por:
    - Categoría: URGENTE, IMPORTANTE, NORMAL, SPAM
    - Tipo: email, whatsapp, linkedin, calendar, etc.
    - Sentimiento: positivo, negativo, neutro
    - Requiere acción: sí/no
    """
    
    def __init__(self):
        super().__init__("ClassifyAgent")
        self.model = None
        self.contacts_service: Contacts = None
    
    async def initialize(self) -> bool:
        """Inicializa el modelo de Gemini"""
        try:
            genai.configure(api_key=GEMINI_API_KEY)
            self.model = genai.GenerativeModel(GEMINI_MODEL)
            self.contacts_service = get_contacts()
            self.logger.info("✅ Classify Agent initialized with Gemini")
            return True
        except Exception as e:
            self.logger.error(f"❌ Failed to initialize: {e}")
            return False
    
    async def process(self, **kwargs) -> Dict[str, Any]:
        """Clasifica una interacción"""
        content = kwargs.get("content", "")
        source = kwargs.get("source", "unknown")
        context = kwargs.get("context", {})
        user_id = kwargs.get("user_id", None)
        
        return await self.classify(content, source, context, user_id)
    
    async def classify(
        self, 
        content: str, 
        source: str, 
        context: Dict = None,
        user_id: str = None
    ) -> Dict[str, Any]:
        """
        Clasifica el contenido de una interacción.
        
        Args:
            content: Texto a clasificar
            source: Origen (email, whatsapp, linkedin, etc.)
            context: Contexto adicional (headers, metadata, etc.)
            user_id: ID del usuario que envía (para buscar contacto)
        
        Returns:
            Diccionario con la clasificación
        """
        self.logger.info(f"Classifying content from {source}...")
        
        # Enriquecer con información de contacto si existe
        contact_info = None
        if user_id:
            contact_info = self.contacts_service.find_by_identifier(user_id)
        
        # Construir prompt
        user_message = f"""
ANALIZA ESTA INTERACCIÓN:

FUENTE: {source}
CONTEXTO TÉCNICO: {json.dumps(context or {}, ensure_ascii=False)}
{"CONTACTO CONOCIDO: " + json.dumps(dict(contact_info), ensure_ascii=False) if contact_info else "CONTACTO: Desconocido"}

CONTENIDO:
{content}
"""
        
        full_prompt = f"{SYSTEM_PROMPT}\n\n{user_message}"
        
        try:
            response = self.model.generate_content(full_prompt)
            text_response = response.text.strip()
            
            # Limpiar markdown si existe
            if text_response.startswith("```json"):
                text_response = text_response[7:]
            if text_response.startswith("```"):
                text_response = text_response[3:]
            if text_response.endswith("```"):
                text_response = text_response[:-3]
            
            # Parsear JSON
            result = json.loads(text_response.strip())
            
            # Agregar metadata
            result["_meta"] = {
                "classified_at": datetime.utcnow().isoformat(),
                "source": source,
                "contact_known": contact_info is not None
            }
            
            self.log_action("classified", {
                "source": source,
                "category": result.get("categoria"),
                "requires_action": result.get("requiere_accion")
            })
            
            return result
            
        except json.JSONDecodeError as e:
            self.logger.error(f"Failed to parse Gemini response: {e}")
            return {
                "error": "parse_error",
                "raw_response": text_response if 'text_response' in locals() else None,
                "categoria": "ERROR",
                "requiere_accion": False
            }
        except Exception as e:
            self.logger.error(f"Classification error: {e}")
            return {
                "error": str(e),
                "categoria": "ERROR",
                "requiere_accion": False
            }
    
    async def classify_and_create_task(
        self,
        content: str,
        source: str,
        context: Dict = None,
        user_id: str = None
    ) -> Dict[str, Any]:
        """
        Clasifica y crea una tarea si requiere acción.
        
        Returns:
            Clasificación con task_id si se creó tarea
        """
        classification = await self.classify(content, source, context, user_id)
        
        if classification.get("requiere_accion") and classification.get("accion_sugerida"):
            tasks = get_tasks_queue()
            task_id = tasks.create_task(
                instruction=classification["accion_sugerida"],
                context={
                    "original_content": content[:500],  # Limitar tamaño
                    "source": source,
                    "classification": classification,
                    "user_id": user_id
                },
                source=f"classify_agent_{source}"
            )
            classification["task_created"] = True
            classification["task_id"] = task_id
            self.logger.info(f"📋 Created task {task_id}: {classification['accion_sugerida'][:50]}...")
        
        return classification


# Factory function
async def create_classify_agent() -> ClassifyAgent:
    """Crea e inicializa un ClassifyAgent"""
    agent = ClassifyAgent()
    await agent.start()
    return agent


if __name__ == "__main__":
    import asyncio
    
    async def test():
        agent = await create_classify_agent()
        
        # Test classification
        result = await agent.classify(
            content="Hola, necesito que me envíes el informe urgente para mañana a primera hora. Es crítico para la reunión.",
            source="email",
            context={"subject": "URGENTE: Informe necesario"},
            user_id="maria@empresa.com"
        )
        
        print("\n📊 Classification Result:")
        print(json.dumps(result, indent=2, ensure_ascii=False))
        
        await agent.stop()
    
    asyncio.run(test())
