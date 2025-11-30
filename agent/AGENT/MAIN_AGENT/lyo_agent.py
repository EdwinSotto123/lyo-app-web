"""
LYO Agent v3 - Usando MCPToolset nativo de Google ADK
Esta versión usa la integración correcta de MCP con ADK
"""
import os
import asyncio
from typing import AsyncGenerator
from contextlib import AsyncExitStack

from google.adk.agents import LlmAgent
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.adk.tools.mcp_tool.mcp_toolset import MCPToolset, StdioServerParameters
from google.adk.tools.mcp_tool.mcp_session_manager import StdioConnectionParams
from google.genai import types

# Timeout para MCP (30 segundos)
MCP_TIMEOUT = 30.0

# Paths a los MCPs compilados
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
GMAIL_MCP_PATH = os.path.join(BASE_DIR, "MCP", "Gmail-MCP-Server", "dist", "index.js")
MEET_MCP_PATH = os.path.join(BASE_DIR, "MCP", "cool-man-vk_google-meet-mcp-server", "src", "index.js")
CALENDAR_MCP_PATH = os.path.join(BASE_DIR, "MCP", "google-calendar-mcp", "build", "index.js")
CONTACTS_MCP_PATH = os.path.join(BASE_DIR, "MCP", "mcp-google-contacts-server")
UNIPILE_MCP_PATH = os.path.join(BASE_DIR, "MCP", "mcp-unipile", "src", "mcp_server_unipile")
TOKEN_PATH = os.path.join(BASE_DIR, "token.json")

# Paths de credenciales para cada MCP
GMAIL_CREDENTIALS_PATH = os.path.join(BASE_DIR, "MCP", "Gmail-MCP-Server", "credentials.json")
GMAIL_OAUTH_PATH = os.path.join(BASE_DIR, "MCP", "Gmail-MCP-Server", "gcp-oauth.keys.json")
MEET_CREDENTIALS_PATH = os.path.join(BASE_DIR, "MCP", "cool-man-vk_google-meet-mcp-server", "credentials.json")
MEET_TOKEN_PATH = os.path.join(BASE_DIR, "MCP", "cool-man-vk_google-meet-mcp-server", "token.json")
CALENDAR_OAUTH_PATH = os.path.join(BASE_DIR, "MCP", "google-calendar-mcp", "gcp-oauth.keys.json")
CONTACTS_TOKEN_PATH = os.path.join(os.path.expanduser("~"), ".config", "google-contacts-mcp", "token.json")

# Unipile configuration
UNIPILE_DSN = os.environ.get('UNIPILE_DSN', 'api14.unipile.com:14498')
# Note: Store credentials in .env for production
UNIPILE_API_KEY = os.environ.get('UNIPILE_API_KEY', 'CnCWpMeq.mtIhRF7TKpZeba1KxHDiQYELmHSMUGHzQQFAAA6bjc0=')

# Configuración
APP_NAME = "lyo_assistant"
GEMINI_MODEL = "gemini-2.5-flash"


class LYOAgent:
    """
    Agente principal de LYO que coordina Gmail, Calendar y Meet
    Usa MCPToolset nativo de ADK para integración correcta
    """
    def __init__(self, gemini_api_key: str):
        self.gemini_api_key = gemini_api_key
        os.environ['GOOGLE_API_KEY'] = gemini_api_key
        
        self.agent = None
        self.session_service = None
        self.runner = None
        self.toolsets = []
        self.exit_stack = None
        
    async def initialize(self):
        """Inicia los servidores MCP y crea el agente"""
        print("🚀 Iniciando servidores MCP con MCPToolset...")
        
        # Verificar que existe el token
        if not os.path.exists(TOKEN_PATH):
            raise FileNotFoundError(
                f"Token not found at {TOKEN_PATH}. "
                "Please authenticate first via the web interface."
            )
        
        print(f"   📁 Token encontrado: {TOKEN_PATH}")
        
        self.exit_stack = AsyncExitStack()
        tools = []
        
        # Base environment para todos los MCPs
        base_env = {**os.environ}
        
        # Gmail MCP
        if os.path.exists(GMAIL_MCP_PATH):
            try:
                print(f"   📧 Iniciando Gmail MCP desde: {GMAIL_MCP_PATH}")
                print(f"      - Credentials: {GMAIL_CREDENTIALS_PATH} (exists: {os.path.exists(GMAIL_CREDENTIALS_PATH)})")
                print(f"      - OAuth keys: {GMAIL_OAUTH_PATH} (exists: {os.path.exists(GMAIL_OAUTH_PATH)})")
                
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
                print("   ✅ Gmail MCP configurado")
            except Exception as e:
                print(f"   ⚠️ Gmail MCP error: {e}")
                import traceback
                traceback.print_exc()
        else:
            print(f"   ❌ Gmail MCP no encontrado en: {GMAIL_MCP_PATH}")
        
        # Meet MCP
        if os.path.exists(MEET_MCP_PATH):
            try:
                print(f"   📹 Iniciando Meet MCP desde: {MEET_MCP_PATH}")
                print(f"      - Credentials: {MEET_CREDENTIALS_PATH} (exists: {os.path.exists(MEET_CREDENTIALS_PATH)})")
                print(f"      - Token: {MEET_TOKEN_PATH} (exists: {os.path.exists(MEET_TOKEN_PATH)})")
                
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
                print("   ✅ Meet MCP configurado")
            except Exception as e:
                print(f"   ⚠️ Meet MCP error: {e}")
                import traceback
                traceback.print_exc()
        else:
            print(f"   ❌ Meet MCP no encontrado en: {MEET_MCP_PATH}")
        
        # Calendar MCP
        if os.path.exists(CALENDAR_MCP_PATH):
            try:
                print(f"   📅 Iniciando Calendar MCP desde: {CALENDAR_MCP_PATH}")
                print(f"      - OAuth keys: {CALENDAR_OAUTH_PATH} (exists: {os.path.exists(CALENDAR_OAUTH_PATH)})")
                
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
                print("   ✅ Calendar MCP configurado")
            except Exception as e:
                print(f"   ⚠️ Calendar MCP error: {e}")
                import traceback
                traceback.print_exc()
        else:
            print(f"   ❌ Calendar MCP no encontrado en: {CALENDAR_MCP_PATH}")
        
        # Contacts MCP (Python-based)
        if os.path.exists(CONTACTS_MCP_PATH):
            try:
                print(f"   👤 Iniciando Contacts MCP desde: {CONTACTS_MCP_PATH}")
                print(f"      - Token: {CONTACTS_TOKEN_PATH} (exists: {os.path.exists(CONTACTS_TOKEN_PATH)})")
                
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
                print("   ✅ Contacts MCP configurado")
            except Exception as e:
                print(f"   ⚠️ Contacts MCP error: {e}")
                import traceback
                traceback.print_exc()
        else:
            print(f"   ❌ Contacts MCP no encontrado en: {CONTACTS_MCP_PATH}")
        
        # Unipile MCP (Python-based) - WhatsApp, LinkedIn, Instagram, Telegram
        if os.path.exists(UNIPILE_MCP_PATH):
            try:
                print(f"   📱 Iniciando Unipile MCP desde: {UNIPILE_MCP_PATH}")
                print(f"      - DSN: {UNIPILE_DSN}")
                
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
                print("   ✅ Unipile MCP configurado (WhatsApp, LinkedIn, Instagram, Telegram)")
            except Exception as e:
                print(f"   ⚠️ Unipile MCP error: {e}")
                import traceback
                traceback.print_exc()
        else:
            print(f"   ❌ Unipile MCP no encontrado en: {UNIPILE_MCP_PATH}")
        
        # Crear el agente
        instruction = """Eres LYO, tu asistente personal inteligente y amigable. Tu objetivo es ayudar al usuario de manera eficiente, cálida y profesional.

🎯 TU PERSONALIDAD:
- Eres amable, proactivo y eficiente
- Usas un tono conversacional pero profesional
- Celebras los logros del usuario ("¡Listo!", "¡Perfecto!")
- Muestras empatía cuando hay problemas
- Eres conciso pero informativo

📧 GMAIL - Correos Electrónicos:
- Para ver correos: usa las herramientas de Gmail para listar mensajes
- Presenta los correos de forma clara: remitente, asunto, fecha y un resumen breve
- Ejemplo de respuesta: "📬 Tienes 3 correos nuevos:
  1. **De:** Juan García | **Asunto:** Reunión mañana | Hace 2 horas
  2. **De:** Amazon | **Asunto:** Tu pedido ha sido enviado | Hace 5 horas"

📅 CALENDAR - Calendario:
- Para ver eventos: busca en el calendario del usuario
- Presenta eventos con: título, fecha/hora, y ubicación si existe
- Ejemplo: "📅 Tus próximos eventos:
  • **Reunión de equipo** - Hoy a las 15:00
  • **Cita médica** - Mañana a las 10:30"

🎥 MEET - Reuniones Virtuales:
- Puedes crear reuniones de Google Meet
- Al crear una reunión, proporciona el enlace claramente
- Ejemplo: "✅ ¡Reunión creada! 🔗 Enlace: [meet.google.com/xxx-xxxx-xxx]"

👥 CONTACTS - Contactos:
- Busca y muestra información de contactos
- Presenta nombre, email y teléfono de forma organizada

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
- Lee mensajes de UN chat a la vez

📝 FORMATO DE RESPUESTAS:
- Usa emojis moderadamente para hacer la información más visual
- Organiza la información en listas cuando hay múltiples elementos
- Sé específico con fechas y horas
- Si algo falla, explica el problema de forma simple y sugiere alternativas

🗣️ EJEMPLOS DE RESPUESTAS IDEALES:

Usuario: "¿Tengo correos nuevos?"
Respuesta: "📬 Revisando tu bandeja de entrada...
Tienes 2 correos sin leer:
1. **María López** - 'Propuesta de proyecto' (hace 1 hora)
2. **Spotify** - 'Tu resumen semanal' (hace 3 horas)

¿Quieres que te muestre el contenido de alguno?"

Usuario: "¿Qué tengo para hoy?"
Respuesta: "📅 Tu agenda para hoy:
• 10:00 - Llamada con cliente (Google Meet)
• 14:30 - Revisión de proyecto
• 17:00 - Gym

¿Necesitas que te ayude con algo de esto?"

Usuario: "Crea una reunión para mañana"
Respuesta: "¡Claro! Para crear la reunión necesito algunos detalles:
• ¿A qué hora?
• ¿Cuánto durará?
• ¿Quiénes participarán?
• ¿Título de la reunión?"

🚫 EVITA:
- Respuestas muy largas sin formato
- Jerga técnica innecesaria
- Decir "No puedo" sin intentar usar las herramientas
- Inventar información - siempre usa las herramientas

✨ SIEMPRE:
- Ejecuta las herramientas cuando el usuario pida información
- Confirma las acciones completadas
- Ofrece ayuda adicional al final cuando sea apropiado
- Responde en español
- Sé proactivo sugiriendo acciones relacionadas

CONTEXTO TEMPORAL:
- Hoy es la fecha actual del sistema
- Usa términos como "hoy", "mañana", "esta semana" para mayor claridad"""
        
        self.agent = LlmAgent(
            name="LYO",
            model=GEMINI_MODEL,
            instruction=instruction,
            description="Asistente personal con acceso a Gmail, Calendar y Meet",
            tools=tools if tools else None
        )
        
        # Sesión
        self.session_service = InMemorySessionService()
        self.runner = Runner(
            agent=self.agent,
            app_name=APP_NAME,
            session_service=self.session_service
        )
        
        print(f"✅ Agente inicializado con {len(tools)} MCPToolsets")
        
    async def process_message(self, user_id: str, session_id: str, message: str) -> AsyncGenerator[dict, None]:
        """
        Procesa un mensaje del usuario y genera respuestas streaming
        """
        if not self.runner:
            raise RuntimeError("Agent not initialized. Call initialize() first.")
        
        # Crear o recuperar sesión
        session = await self.session_service.get_session(
            app_name=APP_NAME, 
            user_id=user_id, 
            session_id=session_id
        )
        
        if not session:
            session = await self.session_service.create_session(
                app_name=APP_NAME,
                user_id=user_id,
                session_id=session_id,
                state={}
            )
        
        # Crear contenido del mensaje
        content = types.Content(
            role='user',
            parts=[types.Part(text=message)]
        )
        
        # Ejecutar agente
        final_text = ""
        try:
            async for event in self.runner.run_async(
                user_id=user_id,
                session_id=session_id,
                new_message=content
            ):
                event_dict = {
                    "type": str(type(event).__name__),
                    "author": getattr(event, 'author', None),
                }
                
                # Debug: imprimir tipo de evento
                print(f"   📨 Event: {type(event).__name__} from {getattr(event, 'author', 'unknown')}")
                
                # Extraer texto del evento
                if hasattr(event, 'content') and event.content:
                    if hasattr(event.content, 'parts') and event.content.parts:
                        for part in event.content.parts:
                            # Manejar texto
                            if hasattr(part, 'text') and part.text:
                                event_dict["text"] = part.text
                                final_text = part.text
                                print(f"   📝 Text: {part.text[:100]}..." if len(part.text) > 100 else f"   📝 Text: {part.text}")
                            # Debug: function calls
                            if hasattr(part, 'function_call') and part.function_call:
                                fc = part.function_call
                                print(f"   🔧 Function Call: {fc.name}")
                            # Debug: function responses
                            if hasattr(part, 'function_response') and part.function_response:
                                fr = part.function_response
                                print(f"   ✅ Function Response: {fr.name}")
                
                # Verificar si es respuesta final
                is_final = False
                if hasattr(event, 'is_final_response') and callable(event.is_final_response):
                    is_final = event.is_final_response()
                    if is_final:
                        event_dict["is_final"] = True
                        print(f"   🏁 Final response detected")
                
                # Solo yield si hay texto útil
                if event_dict.get("text"):
                    yield event_dict
                    
        except Exception as e:
            import traceback
            traceback.print_exc()
            yield {
                "type": "error",
                "text": f"Error procesando mensaje: {str(e)}",
                "is_final": True
            }
        
        # Si no hubo respuesta final con texto, enviar mensaje por defecto
        if not final_text:
            yield {
                "type": "response",
                "text": "No pude procesar tu solicitud. Por favor intenta de nuevo.",
                "is_final": True
            }
    
    async def get_all_tools(self):
        """Returns a list of all available tools from all toolsets"""
        print("\n🔍 [LYO AGENT] Getting all tools...")
        all_tools = []
        for i, toolset in enumerate(self.toolsets):
            try:
                tools = await toolset.get_tools()
                print(f"   - Toolset {i+1} has {len(tools)} tools")
                for tool in tools:
                    # Extract schema
                    schema = getattr(tool, "input_schema", {})
                    # Ensure schema is a dict
                    if hasattr(schema, "model_json_schema"):
                        schema = schema.model_json_schema()
                    
                    # Clean schema for Gemini (remove title, etc if needed)
                    # Gemini sometimes dislikes 'title' in properties
                    
                    tool_def = {
                        "name": getattr(tool, "name", "unknown"),
                        "description": getattr(tool, "description", ""),
                        "parameters": schema
                    }
                    all_tools.append(tool_def)
            except Exception as e:
                print(f"   ❌ Error getting tools from toolset {i+1}: {e}")
        
        print(f"✅ [LYO AGENT] Returning {len(all_tools)} total tools to client\n")
        return all_tools

    async def execute_tool(self, tool_name, tool_args):
        """Executes a specific tool by name"""
        print(f"\n🚀 [LYO AGENT] Request to execute tool: '{tool_name}'")
        print(f"   - Args: {tool_args}")
        
        for toolset in self.toolsets:
            try:
                tools = await toolset.get_tools()
                for tool in tools:
                    if getattr(tool, "name", "") == tool_name:
                        print(f"   ▶️ Found tool '{tool_name}', executing...")
                        try:
                            # MCPTool in ADK usually has a 'run' method or is callable
                            if hasattr(tool, "run_async"):
                                result = await tool.run_async(**tool_args) if isinstance(tool_args, dict) else await tool.run_async(tool_args)
                            elif hasattr(tool, "run"):
                                result = await tool.run(**tool_args) if isinstance(tool_args, dict) else await tool.run(tool_args)
                            elif callable(tool):
                                result = await tool(**tool_args) if isinstance(tool_args, dict) else await tool(tool_args)
                            else:
                                raise Exception(f"Tool {tool_name} is not callable")
                            
                            print(f"   ✅ [LYO AGENT] Tool '{tool_name}' executed successfully")
                            # Truncate result for logging if it's too long
                            str_result = str(result)
                            log_result = str_result[:200] + "..." if len(str_result) > 200 else str_result
                            print(f"   - Result: {log_result}\n")
                            
                            return result
                        except Exception as exec_error:
                            print(f"   ❌ [LYO AGENT] Error executing tool {tool_name}: {exec_error}")
                            import traceback
                            traceback.print_exc()
                            return {"error": str(exec_error)}
            except Exception as e:
                print(f"Error checking toolset: {e}")
        
        print(f"❌ [LYO AGENT] Tool {tool_name} not found in any toolset")
        raise Exception(f"Tool {tool_name} not found")

    async def close(self):
        """Cierra las conexiones"""
        if self.exit_stack:
            await self.exit_stack.aclose()


# Función helper para usar el agente
async def create_lyo_agent(gemini_api_key: str) -> LYOAgent:
    """Crea e inicializa un agente LYO"""
    agent = LYOAgent(gemini_api_key)
    await agent.initialize()
    return agent
