"""
LYO Agent Services Launcher
Inicia todos los servicios de agentes en paralelo
"""
import asyncio
import signal
import sys
from datetime import datetime

# Import agents
from TASK_AGENT.agent import create_task_agent
from AGENT_ALERT.agent import create_alert_agent


class ServiceManager:
    """Gestiona múltiples servicios de agentes"""
    
    def __init__(self):
        self.agents = []
        self.running = True
    
    def add_agent(self, agent):
        self.agents.append(agent)
    
    async def start_all(self):
        """Inicia todos los agentes"""
        print("=" * 60)
        print("🚀 LYO AGENT SERVICES")
        print(f"   Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("=" * 60)
        
        # Crear tareas para cada servicio
        tasks = []
        
        # Task Agent
        try:
            task_agent = await create_task_agent()
            self.add_agent(task_agent)
            tasks.append(asyncio.create_task(
                self._run_service(task_agent, "Task Agent")
            ))
            print("✅ Task Agent started")
        except Exception as e:
            print(f"❌ Task Agent failed: {e}")
        
        # Alert Agent
        try:
            alert_agent = await create_alert_agent()
            self.add_agent(alert_agent)
            tasks.append(asyncio.create_task(
                self._run_service(alert_agent, "Alert Agent")
            ))
            print("✅ Alert Agent started")
        except Exception as e:
            print(f"❌ Alert Agent failed: {e}")
        
        print("=" * 60)
        print("🟢 All services running. Press Ctrl+C to stop.")
        print("=" * 60)
        
        # Esperar a que todos terminen
        await asyncio.gather(*tasks, return_exceptions=True)
    
    async def _run_service(self, agent, name: str):
        """Ejecuta un servicio individual"""
        try:
            await agent.process()
        except asyncio.CancelledError:
            print(f"⏹️ {name} cancelled")
        except Exception as e:
            print(f"❌ {name} error: {e}")
    
    async def stop_all(self):
        """Detiene todos los agentes"""
        self.running = False
        print("\n⏹️ Stopping all services...")
        
        for agent in self.agents:
            try:
                await agent.stop()
            except Exception as e:
                print(f"⚠️ Error stopping {agent.name}: {e}")
        
        print("✅ All services stopped")


async def main():
    manager = ServiceManager()
    
    # Manejar Ctrl+C
    loop = asyncio.get_event_loop()
    
    def signal_handler():
        asyncio.create_task(manager.stop_all())
    
    if sys.platform != 'win32':
        loop.add_signal_handler(signal.SIGINT, signal_handler)
        loop.add_signal_handler(signal.SIGTERM, signal_handler)
    
    try:
        await manager.start_all()
    except KeyboardInterrupt:
        await manager.stop_all()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n👋 Goodbye!")
