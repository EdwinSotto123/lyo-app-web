"""
sync_tokens.py - Sincroniza el token.json maestro a todos los MCPs

Este script debe ejecutarse después de cada autenticación OAuth para 
mantener sincronizados los tokens en todas las ubicaciones que los MCPs esperan.

Uso:
    python sync_tokens.py

También es llamado automáticamente por server.py después de save_credentials()
"""
import json
import os
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MASTER_TOKEN = os.path.join(BASE_DIR, "token.json")

# Destinos donde copiar el token (en formato que cada MCP espera)
# format: "nodejs" usa access_token, "python" usa token (formato google-auth-oauthlib)
DESTINATIONS = [
    # Gmail MCP - espera credentials.json con formato google auth (nodejs)
    {"path": os.path.join(BASE_DIR, "MCP", "Gmail-MCP-Server", "credentials.json"), "format": "nodejs"},
    # Meet MCP - espera token.json con formato google auth (nodejs)
    {"path": os.path.join(BASE_DIR, "MCP", "cool-man-vk_google-meet-mcp-server", "token.json"), "format": "nodejs"},
    # Calendar MCP - espera tokens.json en ~/.config/google-calendar-mcp/ (nodejs)
    {"path": os.path.join(os.path.expanduser("~"), ".config", "google-calendar-mcp", "tokens.json"), "format": "nodejs"},
    # Contacts MCP - espera token.json en ~/.config/google-contacts-mcp/ (python - usa formato original)
    {"path": os.path.join(os.path.expanduser("~"), ".config", "google-contacts-mcp", "token.json"), "format": "python"},
]


def convert_token_format(master_data: dict) -> dict:
    """
    Convierte del formato de google-auth-oauthlib al formato que esperan los MCPs.
    
    Formato de entrada (token.json generado por server.py):
    {
        "token": "ya29.xxx",
        "refresh_token": "1//xxx",
        "token_uri": "https://oauth2.googleapis.com/token",
        "client_id": "xxx.apps.googleusercontent.com",
        "client_secret": "GOCSPX-xxx",
        "scopes": ["scope1", "scope2"],
        "expiry": "2025-11-29T20:59:40Z"
    }
    
    Formato de salida (para MCPs):
    {
        "access_token": "ya29.xxx",
        "refresh_token": "1//xxx",
        "scope": "scope1 scope2",
        "token_type": "Bearer",
        "expiry_date": 1732913980000
    }
    """
    # Parsear expiry a timestamp
    expiry_str = master_data.get("expiry", "")
    try:
        if expiry_str:
            # Manejar formato ISO con Z
            expiry_str = expiry_str.replace("Z", "+00:00")
            expiry_dt = datetime.fromisoformat(expiry_str)
            expiry_timestamp = int(expiry_dt.timestamp() * 1000)
        else:
            # Si no hay expiry, usar 1 hora desde ahora
            expiry_timestamp = int((datetime.now().timestamp() + 3600) * 1000)
    except Exception:
        expiry_timestamp = int((datetime.now().timestamp() + 3600) * 1000)
    
    # Convertir scopes de lista a string separado por espacios
    scopes = master_data.get("scopes", [])
    if isinstance(scopes, list):
        scope_str = " ".join(scopes)
    else:
        scope_str = scopes
    
    return {
        "access_token": master_data.get("token", ""),
        "refresh_token": master_data.get("refresh_token", ""),
        "scope": scope_str,
        "token_type": "Bearer",
        "expiry_date": expiry_timestamp,
        # También incluir client_id y client_secret por si el MCP los necesita para refresh
        "client_id": master_data.get("client_id", ""),
        "client_secret": master_data.get("client_secret", ""),
        "token_uri": master_data.get("token_uri", "https://oauth2.googleapis.com/token")
    }


def sync_tokens() -> bool:
    """
    Lee el token maestro y lo copia a todas las ubicaciones de los MCPs.
    
    Returns:
        True si la sincronización fue exitosa, False en caso contrario
    """
    print("🔄 Sincronizando tokens...")
    
    # Verificar que existe el token maestro
    if not os.path.exists(MASTER_TOKEN):
        print(f"❌ No existe el token maestro: {MASTER_TOKEN}")
        print("   Primero debes autenticarte en http://localhost:5000")
        return False
    
    # Leer token maestro
    try:
        with open(MASTER_TOKEN, 'r') as f:
            master_data = json.load(f)
        print(f"✅ Token maestro leído: {MASTER_TOKEN}")
    except Exception as e:
        print(f"❌ Error leyendo token maestro: {e}")
        return False
    
    # Convertir al formato de los MCPs Node.js
    nodejs_data = convert_token_format(master_data)
    
    # Información del token
    scopes = master_data.get("scopes", [])
    print(f"   📋 Scopes: {len(scopes)}")
    print(f"   ⏰ Expira: {master_data.get('expiry', 'N/A')}")
    
    # Copiar a cada destino
    success_count = 0
    for dest in DESTINATIONS:
        dest_path = dest["path"]
        dest_format = dest["format"]
        
        try:
            # Crear directorio si no existe
            dest_dir = os.path.dirname(dest_path)
            if not os.path.exists(dest_dir):
                os.makedirs(dest_dir, exist_ok=True)
                print(f"   📁 Directorio creado: {dest_dir}")
            
            # Seleccionar formato según el tipo de MCP
            if dest_format == "python":
                # Para Python MCPs, usar formato original de google-auth-oauthlib
                data_to_write = master_data
            else:
                # Para Node.js MCPs, usar formato convertido
                data_to_write = nodejs_data
            
            # Escribir el token
            with open(dest_path, 'w') as f:
                json.dump(data_to_write, f, indent=4)
            
            print(f"   ✅ Sincronizado ({dest_format}): {dest_path}")
            success_count += 1
            
        except Exception as e:
            print(f"   ❌ Error en {dest_path}: {e}")
    
    print(f"\n📊 Resultado: {success_count}/{len(DESTINATIONS)} tokens sincronizados")
    return success_count == len(DESTINATIONS)


def verify_tokens() -> dict:
    """
    Verifica el estado de todos los tokens.
    
    Returns:
        Diccionario con el estado de cada token
    """
    print("\n🔍 Verificando tokens...")
    
    status = {
        "master": {
            "path": MASTER_TOKEN,
            "exists": os.path.exists(MASTER_TOKEN),
            "valid": False
        },
        "destinations": []
    }
    
    # Verificar token maestro
    if status["master"]["exists"]:
        try:
            with open(MASTER_TOKEN, 'r') as f:
                data = json.load(f)
            status["master"]["valid"] = bool(data.get("token") or data.get("access_token"))
            status["master"]["has_refresh"] = bool(data.get("refresh_token"))
            print(f"   ✅ Token maestro: válido, refresh_token: {status['master']['has_refresh']}")
        except Exception as e:
            print(f"   ❌ Token maestro: error al leer - {e}")
    else:
        print(f"   ❌ Token maestro: no existe")
    
    # Verificar destinos
    for dest in DESTINATIONS:
        dest_path = dest["path"]
        dest_format = dest["format"]
        
        dest_status = {
            "path": dest_path,
            "format": dest_format,
            "exists": os.path.exists(dest_path),
            "valid": False
        }
        
        if dest_status["exists"]:
            try:
                with open(dest_path, 'r') as f:
                    data = json.load(f)
                # Python format uses "token", Node.js uses "access_token"
                dest_status["valid"] = bool(data.get("access_token") or data.get("token"))
                dest_status["has_refresh"] = bool(data.get("refresh_token"))
                print(f"   ✅ {os.path.basename(os.path.dirname(dest_path))}: válido ({dest_format})")
            except Exception as e:
                print(f"   ❌ {dest_path}: error - {e}")
        else:
            print(f"   ❌ {dest_path}: no existe")
        
        status["destinations"].append(dest_status)
    
    return status


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == "--verify":
        verify_tokens()
    else:
        success = sync_tokens()
        print()
        verify_tokens()
        sys.exit(0 if success else 1)
