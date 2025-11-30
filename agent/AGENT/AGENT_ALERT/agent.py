"""
LYO Alert Agent
Agente de servicio que monitorea y envía alertas al usuario
"""
import os
import sys
import asyncio
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from base_agent import ServiceAgent
from database import get_db, get_alerts, Alerts
from config import ALERT_CHECK_INTERVAL, GEMINI_API_KEY


class AlertAgent(ServiceAgent):
    """
    Agente que monitorea eventos y envía alertas proactivas al usuario.
    
    Tipos de alertas:
    - calendar_reminder: Recordatorio de evento próximo
    - email_urgent: Correo urgente recibido
    - task_complete: Tarea completada
    - custom: Alerta personalizada
    """
    
    def __init__(self):
        super().__init__("AlertAgent", interval_seconds=ALERT_CHECK_INTERVAL)
        self.alerts_service: Alerts = None
        self.main_agent = None  # Referencia al MainAgent para usar MCPs
    
    async def initialize(self) -> bool:
        """Inicializa el servicio de alertas"""
        try:
            self.alerts_service = get_alerts()
            self.logger.info("✅ Alert Agent initialized")
            return True
        except Exception as e:
            self.logger.error(f"❌ Failed to initialize: {e}")
            return False
    
    async def run_cycle(self) -> Dict[str, Any]:
        """Ejecuta un ciclo de verificación y envío de alertas"""
        stats = {
            "checked_at": datetime.utcnow().isoformat(),
            "pending_alerts": 0,
            "sent_alerts": 0,
            "failed_alerts": 0
        }
        
        try:
            # Obtener alertas pendientes
            pending = self.alerts_service.get_pending_alerts()
            stats["pending_alerts"] = len(pending)
            
            if not pending:
                return stats
            
            self.logger.info(f"📬 Processing {len(pending)} pending alerts...")
            
            for alert in pending:
                try:
                    success = await self._send_alert(alert)
                    if success:
                        self.alerts_service.update_alert_status(
                            alert['id'], 
                            'SENT', 
                            sent_at=datetime.utcnow()
                        )
                        stats["sent_alerts"] += 1
                    else:
                        self.alerts_service.update_alert_status(
                            alert['id'], 
                            'FAILED'
                        )
                        stats["failed_alerts"] += 1
                except Exception as e:
                    self.logger.error(f"Error sending alert {alert['id']}: {e}")
                    stats["failed_alerts"] += 1
            
        except Exception as e:
            self.logger.error(f"Cycle error: {e}")
        
        return stats
    
    async def _send_alert(self, alert: Dict) -> bool:
        """Envía una alerta por el canal especificado"""
        channel = alert.get('channel', 'whatsapp')
        user_id = alert['user_id']
        message = alert['message']
        alert_type = alert.get('alert_type', 'custom')
        
        self.logger.info(f"📤 Sending {alert_type} alert to {user_id} via {channel}")
        
        # Formatear mensaje según el tipo
        formatted_message = self._format_alert_message(alert)
        
        if channel == 'whatsapp':
            return await self._send_whatsapp(user_id, formatted_message)
        elif channel == 'email':
            return await self._send_email(user_id, formatted_message, alert_type)
        else:
            self.logger.warning(f"Unknown channel: {channel}")
            return False
    
    def _format_alert_message(self, alert: Dict) -> str:
        """Formatea el mensaje de alerta según su tipo"""
        alert_type = alert.get('alert_type', 'custom')
        message = alert['message']
        
        prefixes = {
            'calendar_reminder': '📅 RECORDATORIO:',
            'email_urgent': '📧 CORREO URGENTE:',
            'task_complete': '✅ TAREA COMPLETADA:',
            'meeting_soon': '🎥 REUNIÓN EN BREVE:',
            'custom': '🔔'
        }
        
        prefix = prefixes.get(alert_type, '🔔')
        return f"{prefix} {message}"
    
    async def _send_whatsapp(self, phone: str, message: str) -> bool:
        """Envía mensaje por WhatsApp usando Unipile MCP"""
        try:
            if self.main_agent is None:
                # Importar dinámicamente para evitar circular imports
                from MAIN_AGENT.agent import create_main_agent
                self.main_agent = await create_main_agent()
            
            # Usar el MCP de Unipile para enviar
            # Primero obtener el chat_id del número
            # Luego enviar el mensaje
            
            # Por ahora, simulamos el envío
            self.logger.info(f"📱 WhatsApp → {phone}: {message[:50]}...")
            
            # TODO: Implementar envío real usando:
            # 1. unipile_get_accounts
            # 2. unipile_get_chats (buscar por número)
            # 3. unipile_send_message
            
            return True
            
        except Exception as e:
            self.logger.error(f"WhatsApp send error: {e}")
            return False
    
    async def _send_email(self, email: str, message: str, subject_type: str) -> bool:
        """Envía correo usando Gmail MCP"""
        try:
            if self.main_agent is None:
                from MAIN_AGENT.agent import create_main_agent
                self.main_agent = await create_main_agent()
            
            subjects = {
                'calendar_reminder': 'Recordatorio de evento - LYO',
                'email_urgent': 'Alerta de correo urgente - LYO',
                'task_complete': 'Tarea completada - LYO',
                'custom': 'Notificación de LYO'
            }
            
            subject = subjects.get(subject_type, 'Notificación de LYO')
            
            self.logger.info(f"📧 Email → {email}: {subject}")
            
            # TODO: Implementar envío real usando Gmail MCP
            # send_email tool
            
            return True
            
        except Exception as e:
            self.logger.error(f"Email send error: {e}")
            return False
    
    # =========================================================================
    # PUBLIC API - Crear alertas desde otros agentes
    # =========================================================================
    
    def create_calendar_reminder(
        self, 
        user_id: str, 
        event_title: str, 
        event_time: datetime,
        channel: str = "whatsapp"
    ) -> int:
        """Crea un recordatorio de calendario"""
        message = f"{event_title} - {event_time.strftime('%H:%M')}"
        return self.alerts_service.create_alert(
            user_id=user_id,
            alert_type="calendar_reminder",
            message=message,
            channel=channel,
            priority="normal",
            metadata={"event_title": event_title, "event_time": event_time.isoformat()}
        )
    
    def create_urgent_email_alert(
        self,
        user_id: str,
        sender: str,
        subject: str,
        channel: str = "whatsapp"
    ) -> int:
        """Crea una alerta de correo urgente"""
        message = f"Correo de {sender}: {subject}"
        return self.alerts_service.create_alert(
            user_id=user_id,
            alert_type="email_urgent",
            message=message,
            channel=channel,
            priority="high",
            metadata={"sender": sender, "subject": subject}
        )
    
    def create_meeting_reminder(
        self,
        user_id: str,
        meeting_title: str,
        meeting_link: str,
        starts_in_minutes: int,
        channel: str = "whatsapp"
    ) -> int:
        """Crea un recordatorio de reunión"""
        message = f"{meeting_title} comienza en {starts_in_minutes} minutos. Link: {meeting_link}"
        return self.alerts_service.create_alert(
            user_id=user_id,
            alert_type="meeting_soon",
            message=message,
            channel=channel,
            priority="high",
            metadata={
                "meeting_title": meeting_title,
                "meeting_link": meeting_link,
                "starts_in_minutes": starts_in_minutes
            }
        )
    
    def create_custom_alert(
        self,
        user_id: str,
        message: str,
        channel: str = "whatsapp",
        priority: str = "normal"
    ) -> int:
        """Crea una alerta personalizada"""
        return self.alerts_service.create_alert(
            user_id=user_id,
            alert_type="custom",
            message=message,
            channel=channel,
            priority=priority
        )


# Factory function
async def create_alert_agent() -> AlertAgent:
    """Crea e inicializa un AlertAgent"""
    agent = AlertAgent()
    await agent.start()
    return agent


# CLI runner
async def run_alert_service():
    """Ejecuta el servicio de alertas en modo continuo"""
    print("🚀 Starting LYO Alert Agent Service...")
    
    agent = await create_alert_agent()
    
    try:
        await agent.process()
    except KeyboardInterrupt:
        print("\n⏹️ Stopping...")
    finally:
        await agent.stop()


if __name__ == "__main__":
    asyncio.run(run_alert_service())
