"""
LYO Agent Configuration
Configuración centralizada para todos los agentes
"""
import os
import urllib.parse
from dotenv import load_dotenv

# Cargar variables de entorno
load_dotenv()

# ============================================================================
# GEMINI API CONFIGURATION
# ============================================================================
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GEMINI_MODEL = "gemini-2.5-flash"

# ============================================================================
# SUPABASE / POSTGRESQL CONFIGURATION
# ============================================================================
SUPABASE_USER = os.getenv("SUPABASE_USER", "postgres.wrqiydsmboaliyymlwft")
SUPABASE_PASS = os.getenv("SUPABASE_PASS", "lyo$$db2025%hkia$$")
SUPABASE_HOST = os.getenv("SUPABASE_HOST", "aws-1-us-east-1.pooler.supabase.com")
SUPABASE_PORT = os.getenv("SUPABASE_PORT", "6543")
SUPABASE_DB = os.getenv("SUPABASE_DB", "postgres")

# Build Database URL
_encoded_pass = urllib.parse.quote_plus(SUPABASE_PASS)
DATABASE_URL = f"postgresql://{SUPABASE_USER}:{_encoded_pass}@{SUPABASE_HOST}:{SUPABASE_PORT}/{SUPABASE_DB}"

# ============================================================================
# MCP PATHS CONFIGURATION
# ============================================================================
AGENT_DIR = os.path.dirname(os.path.abspath(__file__))
MCP_DIR = os.path.join(os.path.dirname(AGENT_DIR), "MCP")

# MCP Server Paths
GMAIL_MCP_PATH = os.path.join(MCP_DIR, "Gmail-MCP-Server", "dist", "index.js")
MEET_MCP_PATH = os.path.join(MCP_DIR, "cool-man-vk_google-meet-mcp-server", "src", "index.js")
CALENDAR_MCP_PATH = os.path.join(MCP_DIR, "google-calendar-mcp", "build", "index.js")
CONTACTS_MCP_PATH = os.path.join(MCP_DIR, "mcp-google-contacts-server")
UNIPILE_MCP_PATH = os.path.join(MCP_DIR, "mcp-unipile", "src", "mcp_server_unipile")

# Credential Paths
TOKEN_PATH = os.path.join(AGENT_DIR, "..", "token.json")
GMAIL_CREDENTIALS_PATH = os.path.join(MCP_DIR, "Gmail-MCP-Server", "credentials.json")
GMAIL_OAUTH_PATH = os.path.join(MCP_DIR, "Gmail-MCP-Server", "gcp-oauth.keys.json")
CALENDAR_OAUTH_PATH = os.path.join(MCP_DIR, "google-calendar-mcp", "gcp-oauth.keys.json")

# ============================================================================
# UNIPILE CONFIGURATION (WhatsApp/LinkedIn)
# ============================================================================
UNIPILE_DSN = os.getenv('UNIPILE_DSN', 'api14.unipile.com:14498')
UNIPILE_API_KEY = os.getenv('UNIPILE_API_KEY', '')

# ============================================================================
# AGENT SETTINGS
# ============================================================================
APP_NAME = "lyo_assistant"
MCP_TIMEOUT = 30.0

# Alert Agent Settings
ALERT_CHECK_INTERVAL = 60  # seconds between checks
ALERT_CHANNELS = ["whatsapp", "email"]  # available notification channels

# Task Resolver Settings  
TASK_CHECK_INTERVAL = 10  # seconds between task checks

# ============================================================================
# VALIDATION
# ============================================================================
def validate_config():
    """Valida que las configuraciones críticas existan"""
    errors = []
    
    if not GEMINI_API_KEY:
        errors.append("GEMINI_API_KEY no configurada")
    
    if not os.path.exists(TOKEN_PATH):
        errors.append(f"Token no encontrado: {TOKEN_PATH}")
    
    return errors

if __name__ == "__main__":
    print("🔧 LYO Agent Configuration")
    print("=" * 50)
    print(f"GEMINI_API_KEY: {'✅ Set' if GEMINI_API_KEY else '❌ Missing'}")
    print(f"DATABASE_URL: {DATABASE_URL[:50]}...")
    print(f"MCP_DIR: {MCP_DIR}")
    print(f"TOKEN_PATH: {TOKEN_PATH} ({'✅' if os.path.exists(TOKEN_PATH) else '❌'})")
    
    errors = validate_config()
    if errors:
        print("\n⚠️ Errores de configuración:")
        for e in errors:
            print(f"   - {e}")
    else:
        print("\n✅ Configuración válida")
