# Documentación de MCPs (Model Context Protocol) - LYO Backend

Este directorio contiene **5 servidores MCP** integrados que conectan al agente LYO con servicios de Google y plataformas de mensajería social.

## 1. Gmail MCP Server (`Gmail-MCP-Server`)
**Lenguaje:** Node.js
Un servidor completo para gestionar correos electrónicos de Gmail.

### Herramientas Principales:
- **`send_email`**: Enviar correos (soporta HTML y adjuntos).
- **`read_email`**: Leer el contenido de un correo específico.
- **`search_emails`**: Buscar correos usando la sintaxis de Gmail (ej: `from:jefe@empresa.com`).
- **`download_attachment`**: Descargar archivos adjuntos al sistema local.
- **`create_filter` / `list_filters`**: Gestionar filtros de correo automáticamente.
- **`create_label` / `modify_email`**: Organizar correos en etiquetas/carpetas.

### Configuración:
- Requiere `gcp-oauth.keys.json` (Client Secret) y `credentials.json` (Token de usuario).

---

## 2. Google Meet MCP Server (`cool-man-vk_google-meet-mcp-server`)
**Lenguaje:** Node.js
Permite gestionar reuniones de Google Meet (a través de la API de Calendar con conferencias).

### Herramientas Principales:
- **`create_meeting`**: Crear una nueva reunión con enlace de Meet.
- **`list_meetings`**: Listar reuniones próximas.
- **`get_meeting`**: Obtener detalles de una reunión.
- **`update_meeting`**: Modificar horario o asistentes.
- **`delete_meeting`**: Cancelar una reunión.

### Configuración:
- Usa `credentials.json` y `token.json` locales.

---

## 3. Google Calendar MCP (`google-calendar-mcp`)
**Lenguaje:** Node.js
Servidor robusto para la gestión integral del calendario y disponibilidad.

### Herramientas Principales:
- **`list_events`**: Ver agenda y disponibilidad.
- **`create_event`**: Agendar citas.
- **`update_event`**: Mover o editar eventos.
- **`delete_event`**: Eliminar eventos.

### Configuración:
- Tokens almacenados típicamente en `~/.config/google-calendar-mcp/tokens.json`.

---

## 4. Google Contacts MCP (`mcp-google-contacts-server`)
**Lenguaje:** Python
Permite acceder y gestionar la libreta de contactos de Google.

### Herramientas Principales:
- **`search_contacts`**: Buscar personas por nombre, email o teléfono.
- **`get_contact`**: Obtener ficha completa de un contacto.
- **`create_contact`**: Guardar un nuevo contacto.
- **`update_contact`**: Actualizar información existente.

### Configuración:
- Requiere entorno virtual Python (`.venv`).
- Token almacenado en `~/.config/google-contacts-mcp/token.json`.

---

## 5. Unipile MCP (`mcp-unipile`)
**Lenguaje:** Python
Integración con **WhatsApp, LinkedIn, Instagram y Telegram** a través de la API de Unipile.

### Herramientas Principales:
- **`unipile_get_chats_with_names`**: Listar chats recientes (con resolución de nombres para WhatsApp/LinkedIn).
- **`unipile_get_messages`**: Leer historial de mensajes.
- **`unipile_send_message`**: Enviar mensajes de texto a cualquier plataforma conectada.
- **`unipile_get_chat_attendees`**: Obtener participantes de un grupo o chat.
- **`unipile_get_chats_today` / `last_n_days`**: Filtros rápidos por fecha.

### Características Especiales:
- **Hosted Auth**: Generación de enlaces QR para conectar cuentas.
- **Resolución de Nombres**: Lógica interna para intentar resolver nombres en WhatsApp (donde la API solo da números).
- **Filtrado Temporal**: Soporte para `before` y `after` en consultas de chats.

### Configuración:
- Requiere `UNIPILE_DSN` y `UNIPILE_API_KEY` en el archivo `.env`.

---

## Arquitectura de Integración

El sistema utiliza una arquitectura de **Multi-MCP Agent**:

1.  **`lyo_agent.py` (o `server.py`)**: Actúa como orquestador.
2.  **Stdio Transport**: El agente lanza cada servidor MCP como un subproceso y se comunica vía entrada/salida estándar (stdin/stdout).
3.  **Unificación de Herramientas**: El agente agrega todas las herramientas de los 5 servidores y las expone al LLM (Gemini/Claude) como un solo set de funciones disponibles.
4.  **Ejecución**: Cuando el LLM decide usar una herramienta, el agente enruta la petición al servidor MCP correspondiente.
