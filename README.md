# 🌟 LYO - Tu Asistente Personal con IA

<div align="center">

![LYO Architecture](lyo_architecture.png)

**Asistente personal inteligente con acceso a Gmail, Calendar, Meet, Contactos y Mensajería**

</div>

---

## 📁 Estructura del Proyecto

```
C:\Lyo\
│
├── 🤖 agent/                    # Sistema de Agentes IA
│   ├── AGENT/                   # Agentes Python
│   │   ├── MAIN_AGENT/         # Agente conversacional principal
│   │   ├── CLASSIFY_AGENT/     # Clasificador de interacciones
│   │   ├── TASK_AGENT/         # Procesador de tareas
│   │   ├── AGENT_ALERT/        # Sistema de alertas
│   │   └── LIVE_AGENT/         # Agente de voz
│   │
│   └── MCP/                    # Model Context Protocol Servers
│       ├── Gmail-MCP-Server/
│       ├── google-calendar-mcp/
│       ├── cool-man-vk_google-meet-mcp-server/
│       ├── mcp-google-contacts-server/
│       └── mcp-unipile/
│
├── 🔧 backend/                  # Backend APIs
│   ├── autorization_backend/   # Autenticación OAuth
│   └── supabase_backend/       # API NestJS + Supabase
│
└── 🎨 frontend/                 # Frontend Web
    └── (Next.js App)
```

---

## 🚀 Quick Start

### 1. Configurar Agentes

```bash
cd C:\Lyo\agent\AGENT

# Crear entorno virtual
python -m venv venv
.\venv\Scripts\activate

# Instalar dependencias
pip install -r requirements.txt

# Configurar credenciales
copy .env.example .env
notepad .env
```

### 2. Configurar MCPs

```bash
cd C:\Lyo\agent\MCP

# Gmail MCP
cd Gmail-MCP-Server && npm install && npm run build && cd ..

# Calendar MCP
cd google-calendar-mcp && npm install && npm run build && cd ..

# Meet MCP
cd cool-man-vk_google-meet-mcp-server && npm install && cd ..
```

### 3. Iniciar Base de Datos

```bash
cd C:\Lyo\agent\AGENT
python -c "from database import setup_database; setup_database()"
```

### 4. Iniciar Servicios

```bash
# Todos los servicios
python start_services.py

# O individualmente:
python -m TASK_AGENT.agent      # Procesador de tareas
python -m AGENT_ALERT.agent     # Sistema de alertas
```

---

## 🤖 Agentes Disponibles

| Agente | Tipo | Descripción |
|--------|------|-------------|
| **MainAgent** | Conversacional | Chat con acceso a todos los MCPs |
| **ClassifyAgent** | Procesador | Clasifica emails/mensajes automáticamente |
| **TaskAgent** | Servicio | Procesa cola de tareas pendientes |
| **AlertAgent** | Servicio | Envía alertas por WhatsApp/Email |
| **LiveAgent** | Voz | Interfaz de voz con Gemini Live |

---

## 🔌 MCPs (Model Context Protocol)

| MCP | Funcionalidad |
|-----|---------------|
| 📧 **Gmail** | Leer, buscar, enviar correos |
| 📅 **Calendar** | Ver, crear, modificar eventos |
| 🎥 **Meet** | Crear reuniones de Google Meet |
| 👥 **Contacts** | Buscar y gestionar contactos |
| 💬 **Unipile** | WhatsApp, LinkedIn, Instagram, Telegram |

---

## 🗄️ Base de Datos

**Supabase (PostgreSQL)** almacena:

- `alerts` - Alertas pendientes y enviadas
- `tasks_queue` - Cola de tareas automáticas
- `contactos` - Información de contactos
- `calendar_alerts` - Recordatorios de eventos

---

## 📊 Arquitectura

```
┌─────────────────────────────────────────────────────────────────┐
│                        USUARIO                                   │
│                   (Web / Móvil / Voz)                           │
└─────────────────────────────┬───────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                      FRONTEND (Next.js)                          │
│   Dashboard │ Chat │ Voice Modal │ Inbox │ Calendar              │
└─────────────────────────────┬───────────────────────────────────┘
                              │ HTTP / WebSocket
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                      BACKEND (NestJS/Flask)                      │
│              API Gateway │ Auth │ Session Manager                │
└─────────────────────────────┬───────────────────────────────────┘
                              │
        ┌─────────────────────┼─────────────────────┐
        ▼                     ▼                     ▼
┌───────────────┐     ┌───────────────┐     ┌───────────────┐
│  MainAgent    │     │  TaskAgent    │     │  AlertAgent   │
│  (Chat/MCPs)  │     │  (Queue)      │     │  (Notify)     │
└───────┬───────┘     └───────┬───────┘     └───────┬───────┘
        │                     │                     │
        └─────────────────────┼─────────────────────┘
                              │
                              ▼
        ┌─────────────────────────────────────────────┐
        │              MCP SERVERS                     │
        │  Gmail │ Calendar │ Meet │ Contacts │ Unipile│
        └─────────────────────────────────────────────┘
                              │
                              ▼
        ┌─────────────────────────────────────────────┐
        │            GOOGLE APIs / UNIPILE            │
        └─────────────────────────────────────────────┘
                              │
                              ▼
        ┌─────────────────────────────────────────────┐
        │           SUPABASE (PostgreSQL)             │
        │    alerts │ tasks_queue │ contactos         │
        └─────────────────────────────────────────────┘
```

---

## 📖 Documentación

- [📂 Documentación de Agentes](agent/AGENT/README.md)
- [🔧 Setup de MCPs](agent/MCP/mcp.md)
- [🔌 Backend API](backend/README.md)

---

## 🔒 Seguridad

- ✅ OAuth 2.0 para Google APIs
- ✅ Variables de entorno para secretos
- ✅ Connection pooling para DB
- ⚠️ Nunca subir `.env` a git

---

## 🛠️ Tecnologías

| Capa | Stack |
|------|-------|
| **Frontend** | Next.js 14, React, TailwindCSS, shadcn/ui |
| **Backend** | NestJS, Flask, Python 3.10+ |
| **Agentes** | Google ADK, Gemini 2.5, MCP Protocol |
| **Database** | Supabase (PostgreSQL) |
| **MCPs** | Node.js, TypeScript |

---

## 📄 Licencia

MIT License - LYO Project 2025

---

<div align="center">

**Made with ❤️ by LYO Team**

</div>
