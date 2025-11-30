"""
LYO Task Agent (Task Resolver)
Agente de servicio que procesa tareas pendientes de la cola
"""
import os
import sys
import json
import asyncio
from typing import Dict, Any
from datetime import datetime

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from base_agent import ServiceAgent
from database import get_tasks_queue, TasksQueue
from config import TASK_CHECK_INTERVAL, GEMINI_API_KEY


class TaskAgent(ServiceAgent):
    """
    Agente que procesa tareas pendientes de la cola usando el MainAgent.
    
    Flujo:
    1. Lee tareas con estado PENDIENTE de tasks_queue
    2. Para cada tarea, ejecuta la instrucción usando MainAgent
    3. Guarda el resultado y actualiza el estado
    """
    
    def __init__(self):
        super().__init__("TaskAgent", interval_seconds=TASK_CHECK_INTERVAL)
        self.tasks_service: TasksQueue = None
        self.main_agent = None
    
    async def initialize(self) -> bool:
        """Inicializa el servicio de tareas"""
        try:
            self.tasks_service = get_tasks_queue()
            
            # Inicializar MainAgent para ejecutar tareas
            from MAIN_AGENT.agent import create_main_agent
            self.main_agent = await create_main_agent()
            
            self.logger.info("✅ Task Agent initialized")
            return True
        except Exception as e:
            self.logger.error(f"❌ Failed to initialize: {e}")
            return False
    
    async def run_cycle(self) -> Dict[str, Any]:
        """Ejecuta un ciclo de procesamiento de tareas"""
        stats = {
            "checked_at": datetime.utcnow().isoformat(),
            "pending_tasks": 0,
            "processed_tasks": 0,
            "failed_tasks": 0
        }
        
        try:
            # Obtener tareas pendientes
            pending = self.tasks_service.get_pending_tasks()
            stats["pending_tasks"] = len(pending)
            
            if not pending:
                return stats
            
            self.logger.info(f"📋 Processing {len(pending)} pending tasks...")
            
            for task in pending:
                try:
                    success, result = await self._process_task(task)
                    
                    status = "COMPLETADO" if success else "ERROR"
                    self.tasks_service.update_task_status(
                        task['id'],
                        status,
                        result
                    )
                    
                    if success:
                        stats["processed_tasks"] += 1
                    else:
                        stats["failed_tasks"] += 1
                        
                except Exception as e:
                    self.logger.error(f"Error processing task {task['id']}: {e}")
                    self.tasks_service.update_task_status(
                        task['id'],
                        "ERROR",
                        str(e)
                    )
                    stats["failed_tasks"] += 1
            
        except Exception as e:
            self.logger.error(f"Cycle error: {e}")
        
        return stats
    
    async def _process_task(self, task: Dict) -> tuple[bool, str]:
        """
        Procesa una tarea individual.
        
        Returns:
            Tuple (success: bool, result: str)
        """
        task_id = task['id']
        instruction = task['instruccion_natural']
        context_raw = task.get('contexto_operativo')
        
        # Parse context
        context = {}
        if isinstance(context_raw, str):
            try:
                context = json.loads(context_raw)
            except:
                context = {"raw": context_raw}
        elif isinstance(context_raw, dict):
            context = context_raw
        
        self.logger.info(f"⚡ Processing Task #{task_id}: {instruction[:50]}...")
        
        # Construir mensaje para el agente
        full_message = f"""
EJECUTA ESTA TAREA AUTOMÁTICAMENTE:

INSTRUCCIÓN:
{instruction}

CONTEXTO:
{json.dumps(context, ensure_ascii=False, indent=2)}

Ejecuta las acciones necesarias y responde con un resumen de lo que hiciste.
"""
        
        result_text = ""
        try:
            session_id = f"task_resolver_{task_id}"
            user_id = str(context.get("usuario_id", "system_task_resolver"))
            
            async for event in self.main_agent.process_message(
                user_id=user_id,
                session_id=session_id,
                message=full_message
            ):
                if event.get("text"):
                    result_text += event["text"]
            
            self.logger.info(f"✅ Task #{task_id} completed")
            return True, result_text
            
        except Exception as e:
            self.logger.error(f"❌ Task #{task_id} failed: {e}")
            return False, str(e)
    
    async def cleanup(self):
        """Limpia recursos"""
        await super().cleanup()
        if self.main_agent:
            await self.main_agent.stop()


# Factory function
async def create_task_agent() -> TaskAgent:
    """Crea e inicializa un TaskAgent"""
    agent = TaskAgent()
    await agent.start()
    return agent


# CLI runner
async def run_task_service():
    """Ejecuta el servicio de tareas en modo continuo"""
    print("🚀 Starting LYO Task Agent Service...")
    
    agent = await create_task_agent()
    
    try:
        await agent.process()
    except KeyboardInterrupt:
        print("\n⏹️ Stopping...")
    finally:
        await agent.stop()


if __name__ == "__main__":
    asyncio.run(run_task_service())
