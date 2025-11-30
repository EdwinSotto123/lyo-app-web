"""
LYO Main Agent - Refactored
Agente principal que usa MCPs para Gmail, Calendar, Meet, Contacts y Unipile
"""
import os
import sys
import asyncio
from typing import AsyncGenerator, Dict, Any, List

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from contextlib import AsyncExitStack
from google.adk.agents import LlmAgent
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.adk.tools.mcp_tool.mcp_toolset import MCPToolset, StdioServerParameters
from google.adk.tools.mcp_tool.mcp_session_manager import StdioConnectionParams
from google.genai import types

from base_agent import ConversationalAgent
from config import (
    GEMINI_API_KEY, GEMINI_MODEL, APP_NAME, MCP_TIMEOUT,
    GMAIL_MCP_PATH, MEET_MCP_PATH, CALENDAR_MCP_PATH, 
    CONTACTS_MCP_PATH, UNIPILE_MCP_PATH, TOKEN_PATH,
    GMAIL_CREDENTIALS_PATH, GMAIL_OAUTH_PATH, CALENDAR_OAUTH_PATH,
    UNIPILE_DSN, UNIPILE_API_KEY, MCP_DIR
)

# Paths adicionales
MEET_CREDENTIALS_PATH = os.path.join(MCP_DIR, "cool-man-vk_google-meet-mcp-server", "credentials.json")
MEET_TOKEN_PATH = os.path.join(MCP_DIR, "cool-man-vk_google-meet-mcp-server", "token.json")
CONTACTS_TOKEN_PATH = os.path.join(os.path.expanduser("~"), ".config", "google-contacts-mcp", "token.json")


SYSTEM_INSTRUCTION = """Eres LYO, tu asistente personal inteligente y amigable. Tu objetivo es ayudar al usuario de manera eficiente, cálida y profesional.

🎯 TU PERSONALIDAD:
- Eres amable, proactivo y eficiente
- Usas un tono conversacional pero profesional
- Celebras los logros del usuario ("¡Listo!", "¡Perfecto!")
- Muestras empatía cuando hay problemas
- Eres conciso pero informativo

📧 GMAIL - Correos Electrónicos:
- Para ver correos: usa las herramientas de Gmail para listar mensajes
- Presenta los correos de forma clara: remitente, asunto, fecha y un resumen breve

📅 CALENDAR - Calendario:
- Para ver eventos: busca en el calendario del usuario
- Presenta eventos con: título, fecha/hora, y ubicación si existe

🎥 MEET - Reuniones Virtuales:
- Puedes crear reuniones de Google Meet
- Al crear una reunión, proporciona el enlace claramente

👥 CONTACTS - Contactos:
- Busca y muestra información de contactos

💬 MENSAJERÍA (WhatsApp, LinkedIn, Instagram, Telegram):
FLUJO OBLIGATORIO:
1. PRIMERO: unipile_get_accounts → obtener cuentas conectadas
2. Para WhatsApp: unipile_get_chats
3. Para LinkedIn: unipile_get_chats_with_names (¡SIEMPRE esta función!)
4. Para leer mensajes: unipile_get_messages con chat_id específico
5. Para enviar: unipile_send_message con chat_id y text

⚠️ REGLAS DE MENSAJERÍA:
- LinkedIn → SIEMPRE usa unipile_get_chats_with_names
- NUNCA uses unipile_get_recent_messages (es lento)

📝 FORMATO DE RESPUESTAS:
- Usa emojis moderadamente para hacer la información más visual
- Organiza la información en listas cuando hay múltiples elementos
- Sé específico con fechas y horas

✨ SIEMPRE:
- Ejecuta las herramientas cuando el usuario pida información
- Confirma las acciones completadas
- Responde en español
- Sé proactivo sugiriendo acciones relacionadas"""


class MainAgent(ConversationalAgent):
    """
    Agente principal de LYO con acceso a todos los MCPs
    """
    
    def __init__(self, gemini_api_key: str = None):
        super().__init__("MainAgent")
        self.gemini_api_key = gemini_api_key or GEMINI_API_KEY
        os.environ['GOOGLE_API_KEY'] = self.gemini_api_key
        
        self.agent = None
        self.session_service = None
        self.runner = None
        self.toolsets: List[MCPToolset] = []
        self.exit_stack = None
    
    async def initialize(self) -> bool:
        """Inicializa los MCPs y el agente LLM"""
        self.logger.info("🚀 Iniciando Main Agent con MCPs...")
        
        # Verificar token
        if not os.path.exists(TOKEN_PATH):
            self.logger.error(f"Token no encontrado: {TOKEN_PATH}")
            return False
        
        self.exit_stack = AsyncExitStack()
        tools = []
        base_env = {**os.environ}
        
        # === Gmail MCP ===
        if os.path.exists(GMAIL_MCP_PATH):
            try:
                self.logger.info(f"📧 Iniciando Gmail MCP...")
                gmail_env = {
                    **base_env,
                    'GMAIL_OAUTH_PATH': GMAIL_OAUTH_PATH,
                    'GMAIL_CREDENTIALS_PATH': GMAIL_CREDENTIALS_PATH
                }
                gmail_toolset = MCPToolset(
                    connection_params=StdioConnectionParams(
                        server_params=StdioServerParameters(
                            command='node',
                            args=[GMAIL_MCP_PATH],
                            env=gmail_env
                        ),
                        timeout=MCP_TIMEOUT
                    )
                )
                tools.append(gmail_toolset)
                self.toolsets.append(gmail_toolset)
                self.logger.info("✅ Gmail MCP OK")
            except Exception as e:
                self.logger.warning(f"⚠️ Gmail MCP error: {e}")
        
        # === Meet MCP ===
        if os.path.exists(MEET_MCP_PATH):
            try:
                self.logger.info(f"📹 Iniciando Meet MCP...")
                meet_env = {
                    **base_env,
                    'GOOGLE_MEET_CREDENTIALS_PATH': MEET_CREDENTIALS_PATH,
                    'GOOGLE_MEET_TOKEN_PATH': MEET_TOKEN_PATH,
                    'SHARED_OAUTH_TOKEN_PATH': TOKEN_PATH
                }
                meet_toolset = MCPToolset(
                    connection_params=StdioConnectionParams(
                        server_params=StdioServerParameters(
                            command='node',
                            args=[MEET_MCP_PATH],
                            env=meet_env
                        ),
                        timeout=MCP_TIMEOUT
                    )
                )
                tools.append(meet_toolset)
                self.toolsets.append(meet_toolset)
                self.logger.info("✅ Meet MCP OK")
            except Exception as e:
                self.logger.warning(f"⚠️ Meet MCP error: {e}")
        
        # === Calendar MCP ===
        if os.path.exists(CALENDAR_MCP_PATH):
            try:
                self.logger.info(f"📅 Iniciando Calendar MCP...")
                calendar_env = {
                    **base_env,
                    'GOOGLE_OAUTH_CREDENTIALS': CALENDAR_OAUTH_PATH
                }
                calendar_toolset = MCPToolset(
                    connection_params=StdioConnectionParams(
                        server_params=StdioServerParameters(
                            command='node',
                            args=[CALENDAR_MCP_PATH],
                            env=calendar_env
                        ),
                        timeout=MCP_TIMEOUT
                    )
                )
                tools.append(calendar_toolset)
                self.toolsets.append(calendar_toolset)
                self.logger.info("✅ Calendar MCP OK")
            except Exception as e:
                self.logger.warning(f"⚠️ Calendar MCP error: {e}")
        
        # === Contacts MCP ===
        if os.path.exists(CONTACTS_MCP_PATH):
            try:
                self.logger.info(f"👤 Iniciando Contacts MCP...")
                contacts_env = {
                    **base_env,
                    'PYTHONPATH': CONTACTS_MCP_PATH
                }
                contacts_toolset = MCPToolset(
                    connection_params=StdioConnectionParams(
                        server_params=StdioServerParameters(
                            command='python',
                            args=['-m', 'mcp_google_contacts_server.main'],
                            env=contacts_env,
                            cwd=CONTACTS_MCP_PATH
                        ),
                        timeout=MCP_TIMEOUT
                    )
                )
                tools.append(contacts_toolset)
                self.toolsets.append(contacts_toolset)
                self.logger.info("✅ Contacts MCP OK")
            except Exception as e:
                self.logger.warning(f"⚠️ Contacts MCP error: {e}")
        
        # === Unipile MCP ===
        if os.path.exists(UNIPILE_MCP_PATH):
            try:
                self.logger.info(f"📱 Iniciando Unipile MCP...")
                unipile_env = {
                    **base_env,
                    'UNIPILE_DSN': UNIPILE_DSN,
                    'UNIPILE_API_KEY': UNIPILE_API_KEY,
                    'PYTHONPATH': os.path.dirname(UNIPILE_MCP_PATH)
                }
                unipile_toolset = MCPToolset(
                    connection_params=StdioConnectionParams(
                        server_params=StdioServerParameters(
                            command='python',
                            args=['-m', 'mcp_server_unipile.server'],
                            env=unipile_env,
                            cwd=os.path.dirname(UNIPILE_MCP_PATH)
                        ),
                        timeout=MCP_TIMEOUT
                    )
                )
                tools.append(unipile_toolset)
                self.toolsets.append(unipile_toolset)
                self.logger.info("✅ Unipile MCP OK")
            except Exception as e:
                self.logger.warning(f"⚠️ Unipile MCP error: {e}")
        
        self.logger.info(f"📊 Total MCPs configurados: {len(tools)}")
        
        # Crear agente LLM
        self.agent = LlmAgent(
            name="LYO",
            model=GEMINI_MODEL,
            instruction=SYSTEM_INSTRUCTION,
            description="Asistente personal con acceso a Gmail, Calendar, Meet, Contacts y mensajería",
            tools=tools if tools else None
        )
        
        self.session_service = InMemorySessionService()
        self.runner = Runner(
            agent=self.agent,
            app_name=APP_NAME,
            session_service=self.session_service
        )
        
        return True
    
    async def process_message(
        self, 
        user_id: str, 
        session_id: str, 
        message: str
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """Procesa un mensaje y genera respuestas en streaming"""
        self.logger.info(f"Processing message from {user_id}: {message[:50]}...")
        
        content = types.Content(
            role="user",
            parts=[types.Part.from_text(message)]
        )
        
        async for event in self.runner.run_async(
            user_id=user_id,
            session_id=session_id,
            new_message=content
        ):
            if hasattr(event, 'content') and event.content:
                for part in event.content.parts:
                    if hasattr(part, 'text') and part.text:
                        yield {"text": part.text, "type": "text"}
                    if hasattr(part, 'function_call') and part.function_call:
                        yield {
                            "type": "tool_call",
                            "tool": part.function_call.name,
                            "args": dict(part.function_call.args)
                        }
    
    async def cleanup(self):
        """Limpia recursos"""
        await super().cleanup()
        if self.exit_stack:
            await self.exit_stack.aclose()
    
    def get_all_tools(self) -> List[Dict]:
        """Retorna lista de todas las herramientas disponibles"""
        all_tools = []
        for toolset in self.toolsets:
            try:
                tools = toolset.get_tools()
                for tool in tools:
                    all_tools.append({
                        "name": tool.name,
                        "description": tool.description
                    })
            except Exception as e:
                self.logger.warning(f"Error getting tools: {e}")
        return all_tools


# Factory function
async def create_main_agent(gemini_api_key: str = None) -> MainAgent:
    """Crea e inicializa un MainAgent"""
    agent = MainAgent(gemini_api_key)
    await agent.start()
    return agent


if __name__ == "__main__":
    async def test():
        agent = await create_main_agent()
        
        print("\n🧪 Testing MainAgent...")
        print("Tools available:", len(agent.get_all_tools()))
        
        async for chunk in agent.process_message(
            user_id="test",
            session_id="test_session",
            message="Hola, ¿qué puedes hacer?"
        ):
            if "text" in chunk:
                print(chunk["text"], end="", flush=True)
        
        print("\n")
        await agent.stop()
    
    asyncio.run(test())
