# 🤖 LYO Agent System

Sistema de agentes inteligentes para LYO - Tu asistente personal con IA.

## 📁 Estructura del Proyecto

```
C:\Lyo\
├── agent/                    # Sistema de Agentes
│   ├── AGENT/               # Agentes principales
│   │   ├── MAIN_AGENT/      # Agente conversacional con MCPs
│   │   ├── CLASSIFY_AGENT/  # Clasificador de interacciones
│   │   ├── TASK_AGENT/      # Procesador de tareas
│   │   ├── AGENT_ALERT/     # Sistema de alertas
│   │   ├── LIVE_AGENT/      # Agente de voz (Gemini Live)
│   │   ├── config.py        # Configuración centralizada
│   │   ├── database.py      # Servicio de base de datos
│   │   └── base_agent.py    # Clase base para agentes
│   │
│   └── MCP/                 # Model Context Protocol Servers
│       ├── Gmail-MCP-Server/
│       ├── google-calendar-mcp/
│       ├── cool-man-vk_google-meet-mcp-server/
│       ├── mcp-google-contacts-server/
│       └── mcp-unipile/
│
├── backend/                  # Backend (NestJS)
│   ├── autorization_backend/
│   └── supabase_backend/
│
└── frontend/                 # Frontend (Next.js)
```

---

## 🚀 Agentes Disponibles

### 1. MainAgent (Agente Principal)
Agente conversacional con acceso a todos los MCPs.

```python
from AGENT import create_main_agent

agent = await create_main_agent()

async for chunk in agent.process_message("user1", "session1", "¿Qué correos tengo?"):
    print(chunk["text"], end="")
```

**Capacidades:**
- 📧 Gmail: Leer, buscar, enviar correos
- 📅 Calendar: Ver, crear, modificar eventos
- 🎥 Meet: Crear reuniones de Google Meet
- 👥 Contacts: Buscar contactos
- 💬 Mensajería: WhatsApp, LinkedIn, Instagram, Telegram (via Unipile)

---

### 2. ClassifyAgent (Clasificador)
Clasifica interacciones entrantes automáticamente.

```python
from AGENT import create_classify_agent

agent = await create_classify_agent()

result = await agent.classify(
    content="Necesito el informe urgente para mañana",
    source="email",
    context={"subject": "URGENTE"}
)
# result = {"categoria": "URGENTE", "requiere_accion": True, ...}
```

**Clasificaciones:**
- 🔴 URGENTE
- 🟠 IMPORTANTE
- 🟢 NORMAL
- ⚫ SPAM

---

### 3. TaskAgent (Procesador de Tareas)
Procesa tareas pendientes de la cola automáticamente.

```python
# Ejecutar como servicio
python -m AGENT.TASK_AGENT.agent
```

**Flujo:**
1. Lee tareas con estado `PENDIENTE` de `tasks_queue`
2. Ejecuta cada tarea usando el MainAgent
3. Guarda el resultado y actualiza el estado

---

### 4. AlertAgent (Sistema de Alertas)
Envía notificaciones proactivas al usuario.

```python
from AGENT import create_alert_agent

agent = await create_alert_agent()

# Crear alerta de calendario
agent.create_calendar_reminder(
    user_id="+51999888777",
    event_title="Reunión con cliente",
    event_time=datetime(2025, 12, 1, 10, 0),
    channel="whatsapp"
)

# Ejecutar servicio
await agent.process()  # Loop infinito
```

**Tipos de alertas:**
- 📅 `calendar_reminder` - Recordatorio de evento
- 📧 `email_urgent` - Correo urgente
- ✅ `task_complete` - Tarea completada
- 🎥 `meeting_soon` - Reunión próxima
- 🔔 `custom` - Personalizada

**Canales:**
- WhatsApp (via Unipile)
- Email (via Gmail MCP)

---

## 🗄️ Base de Datos (Supabase)

### Esquema

```sql
-- Tabla de alertas
CREATE TABLE alerts (
    id SERIAL PRIMARY KEY,
    user_id VARCHAR(255) NOT NULL,
    alert_type VARCHAR(100) NOT NULL,
    message TEXT NOT NULL,
    channel VARCHAR(50) DEFAULT 'whatsapp',
    priority VARCHAR(20) DEFAULT 'normal',
    metadata JSONB DEFAULT '{}',
    status VARCHAR(50) DEFAULT 'PENDING',
    created_at TIMESTAMP DEFAULT NOW(),
    sent_at TIMESTAMP
);

-- Cola de tareas
CREATE TABLE tasks_queue (
    id SERIAL PRIMARY KEY,
    instruccion_natural TEXT NOT NULL,
    contexto_operativo JSONB,
    origen VARCHAR(100),
    estado VARCHAR(50) DEFAULT 'PENDIENTE',
    resultado TEXT,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP
);

-- Contactos
CREATE TABLE contactos (
    id SERIAL PRIMARY KEY,
    nombre VARCHAR(255),
    identifiers JSONB,
    notas TEXT
);
```

### Configuración

```bash
# .env
SUPABASE_USER=postgres.xxxxx
SUPABASE_PASS=your_password
SUPABASE_HOST=aws-1-us-east-1.pooler.supabase.com
SUPABASE_PORT=6543
SUPABASE_DB=postgres
```

---

## ⚙️ Instalación

### 1. Requisitos

```bash
# Python 3.10+
python --version

# Node.js 18+ (para MCPs)
node --version
```

### 2. Instalar dependencias

```bash
cd C:\Lyo\agent\AGENT

# Crear entorno virtual
python -m venv venv
.\venv\Scripts\activate

# Instalar dependencias Python
pip install google-adk google-generativeai psycopg2-binary python-dotenv

# Instalar MCPs (Node.js)
cd ..\MCP\Gmail-MCP-Server && npm install && npm run build
cd ..\google-calendar-mcp && npm install && npm run build
cd ..\cool-man-vk_google-meet-mcp-server && npm install
```

### 3. Configurar credenciales

```bash
# Copiar archivo de ejemplo
copy .env.example .env

# Editar con tus credenciales
notepad .env
```

### 4. Inicializar base de datos

```bash
python -c "from database import setup_database; setup_database()"
```

---

## 🏃 Ejecución

### Agente Principal (interactivo)

```bash
python -m AGENT.MAIN_AGENT.agent
```

### Servicios en Background

```bash
# Terminal 1: Task Agent
python -m AGENT.TASK_AGENT.agent

# Terminal 2: Alert Agent  
python -m AGENT.AGENT_ALERT.agent
```

### Todos los servicios

```bash
# Crear script start_services.py
python start_services.py
```

---

## 🔧 API

### Crear agentes

```python
from AGENT import (
    create_main_agent,
    create_classify_agent,
    create_task_agent,
    create_alert_agent
)

# Async context
async def main():
    main = await create_main_agent()
    classify = await create_classify_agent()
    tasks = await create_task_agent()
    alerts = await create_alert_agent()
```

### Usar base de datos

```python
from AGENT import get_db, get_alerts, get_tasks_queue

# Query directa
db = get_db()
results = db.execute_query("SELECT * FROM alerts LIMIT 10")

# Servicios tipados
alerts = get_alerts()
alert_id = alerts.create_alert(
    user_id="+51999888777",
    alert_type="custom",
    message="Hola desde LYO!",
    channel="whatsapp"
)
```

---

## 📊 Arquitectura

```
┌──────────────────────────────────────────────────────────────┐
│                         FRONTEND                              │
│                    (Next.js / React)                          │
└──────────────────────────┬───────────────────────────────────┘
                           │ HTTP/WebSocket
                           ▼
┌──────────────────────────────────────────────────────────────┐
│                         BACKEND                               │
│                   (NestJS / Python API)                       │
└──────────────────────────┬───────────────────────────────────┘
                           │
           ┌───────────────┼───────────────┐
           ▼               ▼               ▼
    ┌─────────────┐ ┌─────────────┐ ┌─────────────┐
    │ MainAgent   │ │ TaskAgent   │ │ AlertAgent  │
    │ (Chat/MCPs) │ │ (Queue)     │ │ (Notify)    │
    └──────┬──────┘ └──────┬──────┘ └──────┬──────┘
           │               │               │
           └───────────────┼───────────────┘
                           │
                           ▼
              ┌────────────────────────┐
              │   MCP Servers          │
              │ Gmail│Calendar│Meet    │
              │ Contacts│Unipile       │
              └────────────────────────┘
                           │
                           ▼
              ┌────────────────────────┐
              │   SUPABASE (PostgreSQL)│
              │   alerts, tasks, etc.  │
              └────────────────────────┘
```

---

## 🛠️ Desarrollo

### Crear nuevo agente

1. Crear carpeta en `AGENT/MI_NUEVO_AGENT/`
2. Crear `agent.py` heredando de `BaseAgent` o `ServiceAgent`
3. Implementar métodos abstractos
4. Registrar en `__init__.py`

```python
from base_agent import ServiceAgent

class MiNuevoAgent(ServiceAgent):
    def __init__(self):
        super().__init__("MiNuevoAgent", interval_seconds=30)
    
    async def initialize(self) -> bool:
        # Setup
        return True
    
    async def run_cycle(self) -> Dict:
        # Lógica del ciclo
        return {"status": "ok"}
```

---

## 📝 Logs

Los agentes usan logging estándar de Python:

```python
import logging
logging.basicConfig(level=logging.INFO)

# Ver logs detallados
logging.getLogger("agent").setLevel(logging.DEBUG)
```

---

## 🔒 Seguridad

- ⚠️ **Nunca** subir `.env` a git
- Rotar API keys periódicamente
- Usar variables de entorno en producción
- Limitar permisos de base de datos

---

## 📄 Licencia

MIT License - LYO Project 2025
