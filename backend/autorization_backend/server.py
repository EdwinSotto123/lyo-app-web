import os
import json
import datetime
import requests
from flask import Flask, redirect, request, url_for, session, jsonify, send_from_directory, Response
from flask_cors import CORS
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import Flow
from googleapiclient.discovery import build
from google.auth.transport.requests import Request

# Allow OAuth over HTTP for testing and relax scope validation because Google may add 'openid'
os.environ.setdefault('OAUTHLIB_INSECURE_TRANSPORT', '1')
os.environ.setdefault('OAUTHLIB_RELAX_TOKEN_SCOPE', '1')

# Configuration
app = Flask(__name__, static_folder='frontend', static_url_path='')
app.secret_key = os.environ.get('FLASK_SECRET', 'lyo-testing-secret-key')

# Session configuration for development (fix CSRF state issues)
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'
app.config['SESSION_COOKIE_SECURE'] = False  # Set to True in production with HTTPS
app.config['SESSION_COOKIE_HTTPONLY'] = True

CORS(app, supports_credentials=True)

# ==================== UNIPILE CONFIGURATION ====================
UNIPILE_DSN = os.environ.get('UNIPILE_DSN', 'api14.unipile.com:14498')
# Note: Credentials stored here for development - move to .env in production
UNIPILE_API_KEY = os.environ.get('UNIPILE_API_KEY', 'CnCWpMeq.mtIhRF7TKpZeba1KxHDiQYELmHSMUGHzQQFAAA6bjc0=')
UNIPILE_BASE_URL = f"https://{UNIPILE_DSN}"
UNIPILE_PROVIDERS = ["WHATSAPP", "LINKEDIN", "INSTAGRAM", "TELEGRAM"]

# ==================== GOOGLE OAUTH CONFIGURATION ====================
SCOPES = [
    'https://www.googleapis.com/auth/calendar',
    'https://www.googleapis.com/auth/gmail.modify',
    'https://www.googleapis.com/auth/userinfo.email',
    'https://www.googleapis.com/auth/userinfo.profile',
    # Meet scopes
    'https://www.googleapis.com/auth/meetings.space.created',
    'https://www.googleapis.com/auth/meetings.space.readonly',
    # Contacts scopes
    'https://www.googleapis.com/auth/contacts',
    'https://www.googleapis.com/auth/directory.readonly'
]

# Try to find client_secret.json
CLIENT_SECRETS_FILE = 'client_secret.json'
TOKEN_FILE = 'token.json'

# Helper to find client secret if not in root
if not os.path.exists(CLIENT_SECRETS_FILE):
    # Check in GMAIL_API folder as fallback
    gmail_api_dir = os.path.join(os.path.dirname(__file__), 'GMAIL_API')
    if os.path.exists(gmail_api_dir):
        for file in os.listdir(gmail_api_dir):
            if file.startswith('client_secret') and file.endswith('.json'):
                CLIENT_SECRETS_FILE = os.path.join(gmail_api_dir, file)
                print(f"Found client secret at: {CLIENT_SECRETS_FILE}")
                break

def get_credentials():
    if os.path.exists(TOKEN_FILE):
        with open(TOKEN_FILE, 'r') as token:
            data = json.load(token)
            creds = Credentials.from_authorized_user_info(data, SCOPES)
            if creds and creds.expired and creds.refresh_token:
                try:
                    creds.refresh(Request())
                    save_credentials(creds)  # Persist refreshed token
                except Exception as e:
                    print(f"Error refreshing token: {e}")
                    return None
            return creds
    return None

def save_credentials(creds):
    """Guarda las credenciales y sincroniza a todos los MCPs"""
    with open(TOKEN_FILE, 'w') as token:
        token.write(creds.to_json())
    
    # Sincronizar automáticamente a todos los MCPs
    try:
        from sync_tokens import sync_tokens
        sync_tokens()
        print("✅ Tokens sincronizados automáticamente a todos los MCPs")
    except Exception as e:
        print(f"⚠️ Error sincronizando tokens (puedes ejecutar sync_tokens.py manualmente): {e}")

# Routes
@app.route('/auth/login/google', methods=['GET'])
def login_google():
    if not os.path.exists(CLIENT_SECRETS_FILE):
        return jsonify({'error': 'client_secret.json not found'}), 500

    flow = Flow.from_client_secrets_file(
        CLIENT_SECRETS_FILE,
        scopes=SCOPES,
        redirect_uri=url_for('oauth2callback', _external=True)
    )
    
    authorization_url, state = flow.authorization_url(
        access_type='offline',
        include_granted_scopes='true',
        prompt='consent'
    )
    
    session['state'] = state
    return jsonify({'url': authorization_url})

@app.route('/auth/me', methods=['GET'])
def me():
    user = session.get('user')
    if user:
        # Adapt to Lyo-ai expected format
        return jsonify({
            'id': user.get('id'),
            'name': user.get('name'),
            'email': user.get('email'),
            'avatar_url': user.get('picture')
        })
    return jsonify({'error': 'Not authenticated'}), 401

@app.route('/auth/logout', methods=['GET'])
def logout():
    session.clear()
    return jsonify({'success': True})

@app.route('/oauth2callback')
def oauth2callback():
    state = session.get('state')
    
    try:
        flow = Flow.from_client_secrets_file(
            CLIENT_SECRETS_FILE,
            scopes=SCOPES,
            state=state,
            redirect_uri=url_for('oauth2callback', _external=True)
        )
        
        flow.fetch_token(authorization_response=request.url)
        creds = flow.credentials
        save_credentials(creds)
        
        # Get user info to cache it
        service = build('oauth2', 'v2', credentials=creds)
        user_info = service.userinfo().get().execute()
        session['user'] = user_info
        
        # Redirect to dashboard for Lyo-ai
        return redirect('/dashboard')
        
    except Exception as e:
        return redirect(f'/?error={str(e)}')




@app.route('/auth/status')
def auth_status():
    creds = get_credentials()
    if creds and creds.valid:
        # Try to get user info from session or fetch it
        user = session.get('user')
        if not user:
            try:
                service = build('oauth2', 'v2', credentials=creds)
                user = service.userinfo().get().execute()
                session['user'] = user
            except:
                pass
                
        return jsonify({
            'authorized': True,
            'services': ['calendar', 'gmail', 'meet'],
            'user': user
        })
    return jsonify({'authorized': False})

# Service Test Endpoints

@app.route('/api/chat', methods=['POST'])
def proxy_chat():
    """Proxy chat requests to the Agent API running on port 5001"""
    try:
        # Forward the request to the agent service
        # Use 127.0.0.1 to avoid localhost resolution issues on Windows
        # Increase timeout to 120 seconds to allow for long-running agent tasks
        resp = requests.post(
            "http://127.0.0.1:5001/api/chat",
            json=request.get_json(),
            stream=True,
            timeout=120
        )
        
        # Stream the response back to the client
        excluded_headers = ['content-encoding', 'content-length', 'transfer-encoding', 'connection']
        headers = [(name, value) for (name, value) in resp.raw.headers.items()
                   if name.lower() not in excluded_headers]
                   
        return Response(
            resp.iter_content(chunk_size=1024),
            status=resp.status_code,
            headers=headers
        )
    except requests.exceptions.ConnectionError:
        print("❌ Error: Could not connect to Agent API on port 5001")
        return jsonify({'error': 'Agent service (port 5001) is not running. Please run agent_api.py.'}), 502
    except requests.exceptions.ReadTimeout:
        print("❌ Error: Agent API timed out")
        return jsonify({'error': 'Agent service timed out processing the request.'}), 504

@app.route('/api/tools', methods=['GET'])
def proxy_get_tools():
    """Proxy tool listing to Agent API"""
    try:
        # Increase timeout to 60s for initial cold start
        resp = requests.get("http://127.0.0.1:5001/api/tools", timeout=60)
        return jsonify(resp.json())
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/tools/execute', methods=['POST'])
def proxy_execute_tool():
    """Proxy tool execution to Agent API"""
    try:
        resp = requests.post(
            "http://127.0.0.1:5001/api/tools/execute",
            json=request.get_json(),
            timeout=120
        )
        return jsonify(resp.json())
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/calendar/test')
def test_calendar():
    creds = get_credentials()
    if not creds:
        return jsonify({'error': 'Unauthorized'}), 401
        
    try:
        service = build('calendar', 'v3', credentials=creds)
        
        # List next 3 events
        now = datetime.datetime.utcnow().isoformat() + 'Z'
        events_result = service.events().list(
            calendarId='primary', timeMin=now,
            maxResults=3, singleEvents=True,
            orderBy='startTime'
        ).execute()
        events = events_result.get('items', [])
        
        return jsonify({
            'message': f'Conexión exitosa. Se encontraron {len(events)} eventos próximos.',
            'details': [{'summary': e.get('summary'), 'start': e['start'].get('dateTime', e['start'].get('date'))} for e in events]
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/gmail/test')
def test_gmail():
    creds = get_credentials()
    if not creds:
        return jsonify({'error': 'Unauthorized'}), 401
        
    try:
        service = build('gmail', 'v1', credentials=creds)
        
        # Get profile and unread count
        profile = service.users().getProfile(userId='me').execute()
        
        return jsonify({
            'message': f"Conexión exitosa. Email: {profile['emailAddress']}",
            'details': {
                'messages_total': profile['messagesTotal'],
                'history_id': profile['historyId']
            }
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/meet/test')
def test_meet():
    creds = get_credentials()
    if not creds:
        return jsonify({'error': 'Unauthorized'}), 401
        
    try:
        # Fallback: Check Calendar for conference properties allowed
        service = build('calendar', 'v3', credentials=creds)
        calendar = service.calendars().get(calendarId='primary').execute()
        
        return jsonify({
            'message': 'Acceso a Meet disponible vía Calendar',
            'details': {
                'conference_properties': calendar.get('conferenceProperties', 'Not specified'),
                'can_create_conferences': True
            }
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500


# ==================== UNIPILE ENDPOINTS ====================

def unipile_request(method, endpoint, data=None):
    """Helper function to make Unipile API requests"""
    url = f"{UNIPILE_BASE_URL}{endpoint}"
    headers = {
        'X-API-KEY': UNIPILE_API_KEY,
        'accept': 'application/json',
        'content-type': 'application/json'
    }
    
    try:
        if method == 'GET':
            response = requests.get(url, headers=headers)
        elif method == 'POST':
            response = requests.post(url, headers=headers, json=data)
        elif method == 'DELETE':
            response = requests.delete(url, headers=headers)
        else:
            return None, "Invalid method"
        
        # Check for errors
        if not response.ok:
            error_detail = response.text
            print(f"Unipile API error: {response.status_code} - {error_detail}")
            return None, f"API error {response.status_code}: {error_detail}"
        
        return response.json(), None
    except requests.exceptions.RequestException as e:
        print(f"Unipile request error: {e}")
        return None, str(e)


@app.route('/unipile/auth/link', methods=['POST'])
def unipile_auth_link():
    """Generate a Hosted Auth link for connecting WhatsApp/LinkedIn/Instagram/Telegram"""
    try:
        data = request.get_json() or {}
        providers = data.get('providers', UNIPILE_PROVIDERS)
        user_id = data.get('user_id', 'default')
        
        # Calculate expiration (30 minutes from now) - format: YYYY-MM-DDTHH:MM:SS.sssZ
        from datetime import timedelta, timezone
        expires_on = (datetime.datetime.now(timezone.utc) + timedelta(minutes=30)).strftime('%Y-%m-%dT%H:%M:%S.000Z')
        
        payload = {
            "type": "create",
            "providers": providers if isinstance(providers, list) else [providers],
            "api_url": UNIPILE_BASE_URL,
            "expiresOn": expires_on,
            "name": user_id,
            "success_redirect_url": request.host_url + "unipile/success",
            "failure_redirect_url": request.host_url + "unipile/failure"
        }
        
        result, error = unipile_request('POST', '/api/v1/hosted/accounts/link', payload)
        
        if error:
            return jsonify({'error': error}), 500
        
        return jsonify(result)
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500


@app.route('/unipile/accounts')
def unipile_accounts():
    """Get list of connected Unipile accounts"""
    try:
        result, error = unipile_request('GET', '/api/v1/accounts')
        
        if error:
            return jsonify({'error': error}), 500
        
        # Filter to only messaging accounts
        accounts = result.get('items', [])
        messaging_accounts = [
            {
                'id': acc.get('id'),
                'type': acc.get('type'),
                'name': acc.get('name'),
                'status': acc.get('status', 'CONNECTED'),
                'created_at': acc.get('created_at')
            }
            for acc in accounts 
            if acc.get('type') in UNIPILE_PROVIDERS
        ]
        
        return jsonify({
            'accounts': messaging_accounts,
            'total': len(messaging_accounts)
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/unipile/accounts/<account_id>', methods=['DELETE'])
def unipile_delete_account(account_id):
    """Disconnect a Unipile account"""
    try:
        result, error = unipile_request('DELETE', f'/api/v1/accounts/{account_id}')
        
        if error:
            return jsonify({'error': error}), 500
        
        return jsonify({'success': True, 'message': 'Account disconnected'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/unipile/status')
def unipile_status():
    """Check Unipile API status and connected accounts"""
    try:
        result, error = unipile_request('GET', '/api/v1/accounts')
        
        if error:
            return jsonify({
                'configured': bool(UNIPILE_API_KEY),
                'connected': False,
                'error': error
            })
        
        accounts = result.get('items', [])
        messaging_accounts = [acc for acc in accounts if acc.get('type') in UNIPILE_PROVIDERS]
        
        # Group by provider
        by_provider = {}
        for acc in messaging_accounts:
            provider = acc.get('type')
            if provider not in by_provider:
                by_provider[provider] = []
            by_provider[provider].append({
                'id': acc.get('id'),
                'name': acc.get('name'),
                'status': acc.get('status', 'CONNECTED')
            })
        
        return jsonify({
            'configured': True,
            'connected': len(messaging_accounts) > 0,
            'accounts_count': len(messaging_accounts),
            'providers': by_provider
        })
    except Exception as e:
        return jsonify({
            'configured': bool(UNIPILE_API_KEY),
            'connected': False,
            'error': str(e)
        })


@app.route('/unipile/success')
def unipile_success():
    """Redirect page after successful Unipile auth"""
    return '''
    <!DOCTYPE html>
    <html>
    <head>
        <title>Conexión Exitosa</title>
        <style>
            body { font-family: Arial, sans-serif; display: flex; justify-content: center; 
                   align-items: center; height: 100vh; margin: 0; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); }
            .container { text-align: center; background: white; padding: 40px; border-radius: 16px; box-shadow: 0 10px 40px rgba(0,0,0,0.2); }
            h1 { color: #22c55e; }
            p { color: #666; }
            button { background: #667eea; color: white; border: none; padding: 12px 24px; 
                     border-radius: 8px; cursor: pointer; font-size: 16px; margin-top: 20px; }
            button:hover { background: #5a67d8; }
        </style>
    </head>
    <body>
        <div class="container">
            <h1>✅ ¡Conexión Exitosa!</h1>
            <p>Tu cuenta de mensajería ha sido conectada correctamente.</p>
            <button onclick="window.close(); window.opener && window.opener.location.reload();">Cerrar</button>
        </div>
        <script>
            // Notify parent window
            if (window.opener) {
                window.opener.postMessage({type: 'UNIPILE_AUTH_SUCCESS'}, '*');
            }
        </script>
    </body>
    </html>
    '''


@app.route('/unipile/failure')
def unipile_failure():
    """Redirect page after failed Unipile auth"""
    return '''
    <!DOCTYPE html>
    <html>
    <head>
        <title>Error de Conexión</title>
        <style>
            body { font-family: Arial, sans-serif; display: flex; justify-content: center; 
                   align-items: center; height: 100vh; margin: 0; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); }
            .container { text-align: center; background: white; padding: 40px; border-radius: 16px; box-shadow: 0 10px 40px rgba(0,0,0,0.2); }
            h1 { color: #ef4444; }
            p { color: #666; }
            button { background: #667eea; color: white; border: none; padding: 12px 24px; 
                     border-radius: 8px; cursor: pointer; font-size: 16px; margin-top: 20px; }
            button:hover { background: #5a67d8; }
        </style>
    </head>
    <body>
        <div class="container">
            <h1>❌ Error de Conexión</h1>
            <p>Hubo un problema al conectar tu cuenta. Por favor intenta de nuevo.</p>
            <button onclick="window.close();">Cerrar</button>
        </div>
    </body>
    </html>
    '''


# Proxy to Next.js (Port 3000)
# This catch-all route must be defined LAST to avoid shadowing other routes
@app.route('/', defaults={'path': ''})
@app.route('/<path:path>')
def proxy(path):
    # Skip API routes (let Flask handle them)
    # This is a safety check, though Flask should match specific routes first
    if path.startswith('api/') or path.startswith('auth/') or path.startswith('unipile/'):
        return jsonify({'error': 'Not found'}), 404

    # Proxy everything else to Next.js
    try:
        # Forward query parameters
        params = request.args.to_dict()
        
        resp = requests.request(
            method=request.method,
            url=f"http://localhost:3000/{path}",
            headers={key: value for (key, value) in request.headers if key != 'Host'},
            data=request.get_data(),
            cookies=request.cookies,
            allow_redirects=False,
            params=params
        )

        excluded_headers = ['content-encoding', 'content-length', 'transfer-encoding', 'connection']
        headers = [(name, value) for (name, value) in resp.raw.headers.items()
                   if name.lower() not in excluded_headers]

        return (resp.content, resp.status_code, headers)
    except requests.exceptions.ConnectionError:
        return "❌ Error: Next.js server is not running on port 3000. Please run 'npm run dev' in Lyo-ai folder.", 502


if __name__ == '__main__':
    print("Starting LYO Backend Server on port 5000...")
    print(f"Client Secret: {CLIENT_SECRETS_FILE}")
    print(f"Unipile DSN: {UNIPILE_DSN}")
    print("Routes available:")
    print("  - http://localhost:5000           (OAuth landing page)")
    print("  - http://localhost:5000/chat      (Chat interface)")
    print("  - http://localhost:5000/unipile/* (Unipile messaging auth)")
    # Allow OAuth over HTTP for testing
    os.environ['OAUTHLIB_INSECURE_TRANSPORT'] = '1'
    # Relax scope validation because Google adds 'openid' automatically
    os.environ['OAUTHLIB_RELAX_TOKEN_SCOPE'] = '1'
    app.run(host='0.0.0.0', port=5000, debug=True)
