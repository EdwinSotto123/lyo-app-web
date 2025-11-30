"""
LYO Base Agent
Clase base abstracta para todos los agentes de LYO
"""
import asyncio
from abc import ABC, abstractmethod
from typing import AsyncGenerator, Dict, Any, Optional
from datetime import datetime
import logging

from database import get_db, DatabaseService


class BaseAgent(ABC):
    """
    Clase base abstracta para todos los agentes de LYO.
    
    Todos los agentes heredan de esta clase e implementan:
    - initialize(): Configuración inicial del agente
    - process(): Lógica principal del agente
    - cleanup(): Limpieza de recursos
    """
    
    def __init__(self, name: str):
        self.name = name
        self.is_initialized = False
        self.is_running = False
        self.db: DatabaseService = get_db()
        self.logger = logging.getLogger(f"agent.{name}")
        self._setup_logging()
    
    def _setup_logging(self):
        """Configura el logging para el agente"""
        handler = logging.StreamHandler()
        handler.setFormatter(
            logging.Formatter(f'%(asctime)s | {self.name} | %(levelname)s | %(message)s')
        )
        self.logger.addHandler(handler)
        self.logger.setLevel(logging.INFO)
    
    @abstractmethod
    async def initialize(self) -> bool:
        """
        Inicializa el agente (conexiones, recursos, etc.)
        Returns: True si la inicialización fue exitosa
        """
        pass
    
    @abstractmethod
    async def process(self, **kwargs) -> Dict[str, Any]:
        """
        Ejecuta la lógica principal del agente
        Returns: Diccionario con el resultado de la operación
        """
        pass
    
    async def cleanup(self):
        """Limpia recursos del agente"""
        self.is_running = False
        self.logger.info("Agent cleanup completed")
    
    async def start(self):
        """Inicia el agente"""
        if not self.is_initialized:
            self.logger.info("Initializing agent...")
            success = await self.initialize()
            if not success:
                raise RuntimeError(f"Failed to initialize {self.name}")
            self.is_initialized = True
        
        self.is_running = True
        self.logger.info("Agent started")
    
    async def stop(self):
        """Detiene el agente"""
        self.logger.info("Stopping agent...")
        await self.cleanup()
        self.logger.info("Agent stopped")
    
    def log_action(self, action: str, details: Dict = None):
        """Registra una acción del agente"""
        self.logger.info(f"ACTION: {action} | Details: {details or {}}")


class ServiceAgent(BaseAgent):
    """
    Agente de servicio que corre continuamente en background.
    Ejemplo: AlertAgent, TaskResolver
    """
    
    def __init__(self, name: str, interval_seconds: int = 10):
        super().__init__(name)
        self.interval = interval_seconds
    
    @abstractmethod
    async def run_cycle(self) -> Dict[str, Any]:
        """
        Ejecuta un ciclo del servicio.
        Este método se llama repetidamente cada `interval` segundos.
        """
        pass
    
    async def process(self, **kwargs) -> Dict[str, Any]:
        """Ejecuta el loop principal del servicio"""
        self.logger.info(f"Starting service loop (interval: {self.interval}s)")
        
        while self.is_running:
            try:
                result = await self.run_cycle()
                self.log_action("cycle_complete", result)
            except Exception as e:
                self.logger.error(f"Error in cycle: {e}")
            
            await asyncio.sleep(self.interval)
        
        return {"status": "stopped"}
    
    async def run_once(self) -> Dict[str, Any]:
        """Ejecuta un solo ciclo (para testing)"""
        await self.start()
        result = await self.run_cycle()
        await self.stop()
        return result


class ConversationalAgent(BaseAgent):
    """
    Agente conversacional que procesa mensajes y genera respuestas.
    Ejemplo: MainAgent, LiveAgent
    """
    
    def __init__(self, name: str):
        super().__init__(name)
        self.sessions: Dict[str, Dict] = {}
    
    @abstractmethod
    async def process_message(
        self, 
        user_id: str, 
        session_id: str, 
        message: str
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """
        Procesa un mensaje del usuario y genera respuestas.
        Yields: Diccionarios con fragmentos de respuesta
        """
        pass
    
    async def process(self, **kwargs) -> Dict[str, Any]:
        """Procesa un mensaje (wrapper para process_message)"""
        user_id = kwargs.get("user_id", "anonymous")
        session_id = kwargs.get("session_id", "default")
        message = kwargs.get("message", "")
        
        full_response = ""
        async for chunk in self.process_message(user_id, session_id, message):
            if "text" in chunk:
                full_response += chunk["text"]
        
        return {"response": full_response}
    
    def get_session(self, session_id: str) -> Dict:
        """Obtiene o crea una sesión"""
        if session_id not in self.sessions:
            self.sessions[session_id] = {
                "created_at": datetime.utcnow(),
                "messages": []
            }
        return self.sessions[session_id]
    
    def clear_session(self, session_id: str):
        """Limpia una sesión"""
        if session_id in self.sessions:
            del self.sessions[session_id]
