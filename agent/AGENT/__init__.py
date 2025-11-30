"""
LYO Agent System
================

Sistema de agentes inteligentes para LYO.

Agentes disponibles:
- MainAgent: Agente conversacional principal con acceso a MCPs
- ClassifyAgent: Clasifica interacciones entrantes
- TaskAgent: Procesa tareas pendientes de la cola
- AlertAgent: Envía alertas y notificaciones proactivas

Uso básico:
    from AGENT import create_main_agent, create_alert_agent
    
    # Crear agente principal
    agent = await create_main_agent()
    
    # Procesar mensaje
    async for chunk in agent.process_message("user1", "session1", "Hola"):
        print(chunk["text"])
"""

from .config import GEMINI_API_KEY, GEMINI_MODEL, DATABASE_URL
from .base_agent import BaseAgent, ServiceAgent, ConversationalAgent
from .database import (
    get_db, 
    get_tasks_queue, 
    get_alerts, 
    get_contacts,
    setup_database
)

# Lazy imports para evitar circular dependencies
def _get_main_agent_factory():
    from .MAIN_AGENT.agent import create_main_agent
    return create_main_agent

def _get_classify_agent_factory():
    from .CLASSIFY_AGENT.agent import create_classify_agent
    return create_classify_agent

def _get_task_agent_factory():
    from .TASK_AGENT.agent import create_task_agent
    return create_task_agent

def _get_alert_agent_factory():
    from .AGENT_ALERT.agent import create_alert_agent
    return create_alert_agent

# Public API
async def create_main_agent(gemini_api_key: str = None):
    """Crea el agente principal con MCPs"""
    factory = _get_main_agent_factory()
    return await factory(gemini_api_key)

async def create_classify_agent():
    """Crea el agente clasificador"""
    factory = _get_classify_agent_factory()
    return await factory()

async def create_task_agent():
    """Crea el agente de tareas"""
    factory = _get_task_agent_factory()
    return await factory()

async def create_alert_agent():
    """Crea el agente de alertas"""
    factory = _get_alert_agent_factory()
    return await factory()

__all__ = [
    # Config
    'GEMINI_API_KEY',
    'GEMINI_MODEL', 
    'DATABASE_URL',
    # Base classes
    'BaseAgent',
    'ServiceAgent',
    'ConversationalAgent',
    # Database
    'get_db',
    'get_tasks_queue',
    'get_alerts',
    'get_contacts',
    'setup_database',
    # Agent factories
    'create_main_agent',
    'create_classify_agent',
    'create_task_agent',
    'create_alert_agent',
]
