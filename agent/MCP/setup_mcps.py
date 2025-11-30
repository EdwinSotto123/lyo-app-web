import os
import subprocess
import shutil
import sys

MCP_DIR = os.path.join(os.getcwd(), 'MCP')
GMAIL_SERVER_DIR = os.path.join(MCP_DIR, 'Gmail-MCP-Server')
MEET_SERVER_DIR = os.path.join(MCP_DIR, 'cool-man-vk_google-meet-mcp-server')
CALENDAR_SERVER_DIR = os.path.join(MCP_DIR, 'google-calendar-mcp')
CONTACTS_SERVER_DIR = os.path.join(MCP_DIR, 'mcp-google-contacts-server')
UNIPILE_SERVER_DIR = os.path.join(MCP_DIR, 'mcp-unipile')

def run_command(command, cwd):
    print(f"Running: {command} in {cwd}")
    try:
        subprocess.check_call(command, shell=True, cwd=cwd)
    except subprocess.CalledProcessError as e:

        print(f"Error running command: {e}")
        # Don't exit, try to continue
        
def setup_gmail():
    print("\n--- Setting up Gmail MCP Server ---")
    if os.path.exists(GMAIL_SERVER_DIR):
        run_command("npm install", GMAIL_SERVER_DIR)
        run_command("npm run build", GMAIL_SERVER_DIR)
        
        # Copy client secret if available
        secret_file = os.path.join(os.getcwd(), 'client_secret.json')
        if not os.path.exists(secret_file):
             # Try to find it in GMAIL_API
             gmail_api_dir = os.path.join(os.getcwd(), 'GMAIL_API')
             if os.path.exists(gmail_api_dir):
                for f in os.listdir(gmail_api_dir):
                    if f.startswith('client_secret') and f.endswith('.json'):
                        secret_file = os.path.join(gmail_api_dir, f)
                        break
        
        if os.path.exists(secret_file):
            target = os.path.join(GMAIL_SERVER_DIR, 'gcp-oauth.keys.json')
            shutil.copy(secret_file, target)
            print(f"Copied client secret to {target}")
    else:
        print("Gmail MCP directory not found")

def setup_meet():
    print("\n--- Setting up Meet MCP Server ---")
    if os.path.exists(MEET_SERVER_DIR):
        run_command("npm install", MEET_SERVER_DIR)
        # No build needed for this one usually, but let's check package.json
        # It has "start": "node src/index.js", no build script.
    else:
        print("Meet MCP directory not found")

def setup_calendar():
    print("\n--- Setting up Calendar MCP Server ---")
    if os.path.exists(CALENDAR_SERVER_DIR):
        run_command("npm install", CALENDAR_SERVER_DIR)
        run_command("npm run build", CALENDAR_SERVER_DIR)
    else:
        print("Calendar MCP directory not found")

def setup_contacts():
    print("\n--- Setting up Contacts MCP Server (Python) ---")
    if os.path.exists(CONTACTS_SERVER_DIR):
        # Install Python dependencies
        requirements_file = os.path.join(CONTACTS_SERVER_DIR, 'requirements.txt')
        if os.path.exists(requirements_file):
            run_command(f"pip install -r requirements.txt", CONTACTS_SERVER_DIR)
        
        # Copy client secret if available
        secret_file = None
        gmail_api_dir = os.path.join(os.getcwd(), 'GMAIL_API')
        if os.path.exists(gmail_api_dir):
            for f in os.listdir(gmail_api_dir):
                if f.startswith('client_secret') and f.endswith('.json'):
                    secret_file = os.path.join(gmail_api_dir, f)
                    break
        
        if secret_file and os.path.exists(secret_file):
            # Convert to installed format for Contacts MCP
            import json
            with open(secret_file, 'r') as f:
                data = json.load(f)
            
            if 'web' in data:
                # Convert web to installed format
                web_data = data['web']
                installed_data = {
                    "installed": {
                        "client_id": web_data.get("client_id"),
                        "project_id": web_data.get("project_id"),
                        "auth_uri": web_data.get("auth_uri"),
                        "token_uri": web_data.get("token_uri"),
                        "auth_provider_x509_cert_url": web_data.get("auth_provider_x509_cert_url"),
                        "client_secret": web_data.get("client_secret"),
                        "redirect_uris": ["http://localhost"]
                    }
                }
            else:
                installed_data = data
            
            target = os.path.join(CONTACTS_SERVER_DIR, 'mcp_google_contacts_server', 'credentials.json')
            with open(target, 'w') as f:
                json.dump(installed_data, f, indent=4)
            print(f"Copied client secret to {target}")
        
        print("Contacts MCP setup complete")
    else:
        print("Contacts MCP directory not found")

def setup_unipile():
    print("\n--- Setting up Unipile MCP Server (Python) ---")
    if os.path.exists(UNIPILE_SERVER_DIR):
        # Install Python dependencies
        run_command("pip install .", UNIPILE_SERVER_DIR)
        print("Unipile MCP setup complete")
    else:
        print("Unipile MCP directory not found")

def sync_tokens():
    print("\n--- Syncing Tokens ---")
    sync_script = os.path.join(os.getcwd(), 'sync_tokens.py')
    if os.path.exists(sync_script):
        run_command("python sync_tokens.py", os.getcwd())
    else:
        print("sync_tokens.py not found")

if __name__ == "__main__":
    setup_gmail()
    setup_meet()
    setup_calendar()
    setup_contacts()
    setup_unipile()
    sync_tokens()
    print("\nSetup complete!")
