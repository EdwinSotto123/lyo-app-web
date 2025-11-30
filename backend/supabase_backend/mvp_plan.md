# Plan de Trabajo MVP Lyo - 24 Horas

## Resumen Ejecutivo

**Objetivo:** Agente de IA por voz que consulta y ejecuta acciones en Gmail y Google Calendar

**Stack:**
- Frontend: Next.js + React
- Backend: Nest.js
- Base de datos: Supabase (Postgres)
- IA: Google ADK + Gemini
- Integraciones: MCP Servers (Gmail + Calendar)
- Voz: ElevenLabs (STT + TTS)
- Auth: Google OAuth
- Deploy: Vercel

**Equipo:** 2 Frontend, 2 Backend, 1 Especialista IA

---

## Arquitectura del MVP

```
┌─────────────────────────────────────────────────────────────────────────┐
│                              FRONTEND                                   │
│                         Next.js + React                                 │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐                      │
│  │   Auth UI   │  │  Voice UI   │  │  Chat UI    │                      │
│  │   (OAuth)   │  │ (Push2Talk) │  │ (Historial) │                      │
│  └─────────────┘  └─────────────┘  └─────────────┘                      │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    │ HTTPS / WebSocket
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                              BACKEND                                    │
│                              Nest.js                                    │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐     │
│  │ Auth Module │  │ Voice Module│  │ Agent Module│  │ MCP Client  │     │
│  │  (Google)   │  │ (ElevenLabs)│  │ (Google ADK)│  │             │     │
│  └─────────────┘  └─────────────┘  └─────────────┘  └─────────────┘     │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                    ┌───────────────┼───────────────┐
                    ▼               ▼               ▼
            ┌─────────────┐ ┌─────────────┐ ┌─────────────┐
            │  Supabase   │ │ MCP Server  │ │ MCP Server  │
            │  (Postgres) │ │   Gmail     │ │  Calendar   │
            └─────────────┘ └─────────────┘ └─────────────┘
                                    │               │
                                    ▼               ▼
                            ┌─────────────────────────┐
                            │      Google APIs        │
                            │   Gmail + Calendar      │
                            └─────────────────────────┘
```

---

## Distribución del Equipo

| Rol | Persona | Foco Principal |
|-----|---------|----------------|
| Frontend 1 | FE-1 | Auth + Layout + Dashboard |
| Frontend 2 | FE-2 | Interfaz de Voz + Chat |
| Backend 1 | BE-1 | Auth + Base de datos + APIs REST |
| Backend 2 | BE-2 | MCP Servers + Integraciones Google |
| IA Specialist | IA-1 | Google ADK + Agente + Prompts |

---

## Timeline por Fases

### FASE 0: Setup Inicial (Hora 0-1) - TODOS

```
Hora 0-1: Setup paralelo

Todos:
├── Clonar repo base
├── Configurar variables de entorno
└── Verificar accesos a servicios

BE-1: 
├── Crear proyecto Nest.js
├── Setup Supabase proyecto
└── Crear tablas iniciales

FE-1:
├── Crear proyecto Next.js
├── Setup Tailwind + shadcn/ui
└── Configurar estructura de carpetas

BE-2:
├── Setup MCP servers locales
├── Verificar Google Cloud Console
└── Habilitar Gmail + Calendar APIs

IA-1:
├── Setup Google ADK
├── Verificar API key Gemini
└── Crear estructura del agente
```

**Entregable Fase 0:** Repos creados, todos pueden correr local

---

### FASE 1: Autenticación (Hora 1-4)

#### BE-1: Auth Backend (3 horas)
```
Hora 1-2:
├── Configurar Supabase Auth con Google OAuth
├── Crear tabla users en Supabase
│   CREATE TABLE users (
│     id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
│     email VARCHAR(255) UNIQUE NOT NULL,
│     name VARCHAR(255),
│     avatar_url TEXT,
│     google_access_token TEXT, -- Encriptado
│     google_refresh_token TEXT, -- Encriptado
│     created_at TIMESTAMP DEFAULT NOW(),
│     updated_at TIMESTAMP DEFAULT NOW()
│   );
└── Crear tabla conversations
    CREATE TABLE conversations (
      id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
      user_id UUID REFERENCES users(id),
      title VARCHAR(255),
      created_at TIMESTAMP DEFAULT NOW()
    );

Hora 2-3:
├── Crear tabla messages
│   CREATE TABLE messages (
│     id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
│     conversation_id UUID REFERENCES conversations(id),
│     role VARCHAR(20), -- 'user' | 'assistant'
│     content TEXT,
│     audio_url TEXT,
│     metadata JSONB,
│     created_at TIMESTAMP DEFAULT NOW()
│   );
├── Endpoint POST /auth/google
├── Endpoint GET /auth/callback
└── Endpoint GET /auth/me

Hora 3-4:
├── Middleware de autenticación JWT
├── Guardar tokens de Google (encriptados)
└── Endpoint POST /auth/refresh
```

#### FE-1: Auth Frontend (3 horas)
```
Hora 1-2:
├── Página de Login (/login)
├── Botón "Conectar con Google"
├── Manejo de callback OAuth
└── Guardar session en localStorage/cookies

Hora 2-3:
├── Layout principal con sidebar
├── Header con avatar + logout
├── Protección de rutas (middleware)
└── Redirect si no autenticado

Hora 3-4:
├── Página Dashboard vacía (/dashboard)
├── Loading states
└── Manejo de errores de auth
```

#### BE-2: Setup MCP Servers (3 horas)
```
Hora 1-2:
├── Instalar @anthropic/mcp-server-gmail (o equivalente)
├── Instalar @anthropic/mcp-server-google-calendar
├── Configurar credenciales OAuth para MCP
└── Probar conexión local

Hora 2-4:
├── Crear wrapper Nest.js para MCP Client
├── Servicio MCPService con métodos:
│   - connectGmail(userTokens)
│   - connectCalendar(userTokens)
│   - executeAction(server, action, params)
└── Testear lectura de emails/eventos
```

#### FE-2: Setup Voice UI Base (3 horas)
```
Hora 1-2:
├── Investigar ElevenLabs SDK
├── Crear hook useVoice()
│   - startRecording()
│   - stopRecording()
│   - playAudio()
└── Setup Web Audio API

Hora 2-4:
├── Componente VoiceButton (push-to-talk)
├── Visualizador de audio (ondas)
├── Estados: idle, recording, processing, playing
└── Integrar con ElevenLabs STT
```

#### IA-1: Setup Agente Base (3 horas)
```
Hora 1-2:
├── Inicializar proyecto Google ADK
├── Configurar Gemini como modelo
├── Definir tools del agente:
│   - read_emails
│   - search_emails
│   - send_email
│   - get_calendar_events
│   - create_calendar_event
└── System prompt inicial

Hora 2-4:
├── Crear flujo básico del agente
├── Conectar con MCP servers (mock)
├── Testear respuestas del agente
└── Ajustar prompts
```

**Entregable Fase 1:** Login funcional, estructura base de cada módulo

---

### FASE 2: Core Features (Hora 4-12)

#### BE-1: APIs Core (8 horas)
```
Hora 4-6:
├── Endpoint POST /conversations (crear)
├── Endpoint GET /conversations (listar)
├── Endpoint GET /conversations/:id (detalle)
├── Endpoint POST /conversations/:id/messages
└── Endpoint GET /conversations/:id/messages

Hora 6-8:
├── Servicio de encriptación para tokens
├── Endpoint POST /voice/transcribe (proxy ElevenLabs)
├── Endpoint POST /voice/synthesize (proxy ElevenLabs)
└── Manejo de streaming de audio

Hora 8-10:
├── WebSocket gateway para real-time
├── Eventos: message.new, agent.thinking, agent.response
├── Integración con servicio del agente
└── Cola de mensajes (simple in-memory para MVP)

Hora 10-12:
├── Endpoint POST /agent/execute
├── Logging de acciones del agente
├── Manejo de errores
└── Rate limiting básico
```

#### FE-1: Dashboard + Chat (8 horas)
```
Hora 4-6:
├── Lista de conversaciones (sidebar)
├── Crear nueva conversación
├── Seleccionar conversación
└── Sincronizar con Supabase real-time

Hora 6-8:
├── Componente ChatWindow
├── Lista de mensajes
├── Diferenciación user/assistant
├── Auto-scroll
└── Timestamps

Hora 8-10:
├── Input de texto (alternativo a voz)
├── Envío de mensajes
├── Loading states (agente pensando)
└── Indicador de typing

Hora 10-12:
├── Mostrar acciones del agente
│   "📧 Leyendo emails..."
│   "📅 Consultando calendario..."
│   "✉️ Enviando email..."
├── Confirmación de acciones
└── Pulir UI/UX
```

#### FE-2: Voice Interface (8 horas)
```
Hora 4-6:
├── Integrar ElevenLabs STT completo
├── Enviar audio → recibir transcripción
├── Mostrar transcripción en tiempo real
└── Manejar errores de micrófono

Hora 6-8:
├── Integrar ElevenLabs TTS
├── Recibir respuesta → reproducir audio
├── Cola de reproducción
└── Controles play/pause/stop

Hora 8-10:
├── Componente VoiceChat completo
├── Flujo: grabar → transcribir → enviar → recibir → reproducir
├── Estados visuales claros
└── Feedback háptico/visual

Hora 10-12:
├── Optimizar latencia
├── Manejar interrupciones
├── Animaciones de ondas de audio
└── Testing de flujo completo
```

#### BE-2: MCP Integration (8 horas)
```
Hora 4-6:
├── MCP Server Gmail funcional
│   - listEmails(query, maxResults)
│   - getEmail(id)
│   - sendEmail(to, subject, body)
│   - searchEmails(query)
└── Mapear respuestas a formato estándar

Hora 6-8:
├── MCP Server Calendar funcional
│   - getEvents(timeMin, timeMax)
│   - getEvent(id)
│   - createEvent(title, start, end, attendees)
│   - updateEvent(id, changes)
└── Mapear respuestas

Hora 8-10:
├── Servicio unificado GoogleService
├── Refresh automático de tokens
├── Caché de datos frecuentes (Redis/memoria)
└── Manejo de errores de API

Hora 10-12:
├── Testing end-to-end
├── Logging detallado
├── Documentar endpoints MCP
└── Optimizar queries
```

#### IA-1: Agente Completo (8 horas)
```
Hora 4-6:
├── Conectar agente con MCP real
├── Implementar tool: read_emails
│   "Lee mis últimos 10 emails"
│   "¿Tengo emails de Juan?"
├── Implementar tool: get_calendar
│   "¿Qué tengo hoy?"
│   "¿Cuándo es mi reunión con María?"
└── Testear consultas básicas

Hora 6-8:
├── Implementar tool: send_email
│   "Envía email a juan@email.com diciendo..."
│   "Responde al último email de María"
├── Implementar tool: create_event
│   "Agenda reunión mañana a las 3 con Pedro"
└── Flujo de confirmación antes de ejecutar

Hora 8-10:
├── Mejorar system prompt
│   - Personalidad del asistente
│   - Formato de respuestas
│   - Manejo de ambigüedad
├── Contexto de conversación (memoria)
└── Manejo de múltiples pasos

Hora 10-12:
├── Optimizar prompts para Gemini
├── Reducir alucinaciones
├── Testing de edge cases
└── Documentar capacidades
```

**Entregable Fase 2:** Flujo completo funcionando end-to-end

---

### FASE 3: Integración + Polish (Hora 12-20)

#### Todo el equipo: Integración (4 horas)
```
Hora 12-14:
├── FE + BE: Conectar todos los endpoints
├── IA + BE: Integrar agente con API
├── Testear flujo completo:
│   Usuario habla → STT → Agente → Acción → TTS → Usuario escucha
└── Debugging conjunto

Hora 14-16:
├── Resolver bugs de integración
├── Ajustar timeouts y latencias
├── Mejorar manejo de errores
└── Testing con múltiples usuarios
```

#### Polish y Fixes (4 horas)
```
Hora 16-18:
├── FE-1: Responsive design
├── FE-2: Mejorar UX de voz
├── BE-1: Optimizar queries DB
├── BE-2: Caché y performance
└── IA-1: Ajustar prompts según feedback

Hora 18-20:
├── Testing de carga básico
├── Logging y monitoreo
├── Documentación básica
└── Preparar demo
```

**Entregable Fase 3:** MVP integrado y funcionando

---

### FASE 4: Deploy + Demo (Hora 20-24)

#### BE-1 + BE-2: Deploy Backend (2 horas)
```
Hora 20-22:
├── Configurar Vercel para Nest.js (o Railway/Render)
├── Variables de entorno en producción
├── Configurar dominio
├── SSL y seguridad básica
└── Verificar conexión Supabase prod
```

#### FE-1 + FE-2: Deploy Frontend (2 horas)
```
Hora 20-22:
├── Build de producción Next.js
├── Deploy en Vercel
├── Configurar dominio
├── Verificar OAuth callbacks en prod
└── Testing en producción
```

#### IA-1: Testing Final (2 horas)
```
Hora 20-22:
├── Testear agente en producción
├── Verificar latencias
├── Ajustes finales de prompts
└── Documentar limitaciones conocidas
```

#### Todos: Demo y Documentación (2 horas)
```
Hora 22-24:
├── Preparar script de demo
├── Grabar video demo
├── README con instrucciones
├── Lista de bugs conocidos
└── Plan de mejoras post-MVP
```

**Entregable Fase 4:** MVP deployado y demo lista

---

## Checklist de APIs y Credenciales

### Antes de empezar, necesitan:

```
□ Google Cloud Console
  □ Proyecto creado
  □ Gmail API habilitada
  □ Calendar API habilitada
  □ OAuth 2.0 credentials (web application)
  □ Scopes configurados:
    - https://www.googleapis.com/auth/gmail.readonly
    - https://www.googleapis.com/auth/gmail.send
    - https://www.googleapis.com/auth/calendar.readonly
    - https://www.googleapis.com/auth/calendar.events

□ ElevenLabs
  □ Cuenta creada
  □ API Key generada
  □ Verificar plan (STT puede requerir plan pago)

□ Google AI Studio (Gemini)
  □ API Key generada
  □ Verificar límites de rate

□ Supabase
  □ Proyecto creado
  □ URL y anon key
  □ Service role key (para backend)

□ Vercel
  □ Cuenta creada
  □ Conectar repo de GitHub
```

---

## Estructura de Repositorios

### Opción A: Monorepo
```
lyo/
├── apps/
│   ├── web/          # Next.js frontend
│   └── api/          # Nest.js backend
├── packages/
│   ├── mcp-gmail/    # MCP Server Gmail
│   ├── mcp-calendar/ # MCP Server Calendar
│   └── shared/       # Types compartidos
├── turbo.json
└── package.json
```

### Opción B: Repos separados (más simple para MVP)
```
lyo-web/     # Next.js frontend
lyo-api/     # Nest.js backend + MCP servers
```

**Recomendación para 24h:** Opción B (menos config inicial)

---

## Comandos de Inicio Rápido

### Frontend (FE-1 y FE-2)
```bash
npx create-next-app@latest lyo-web --typescript --tailwind --app
cd lyo-web
npx shadcn@latest init
npm install @supabase/supabase-js axios
```

### Backend (BE-1 y BE-2)
```bash
npm i -g @nestjs/cli
nest new lyo-api
cd lyo-api
npm install @supabase/supabase-js @nestjs/config @nestjs/passport passport-google-oauth20
npm install @google-cloud/local-auth googleapis
npm install class-validator class-transformer
```

### MCP Servers (BE-2)
```bash
# Verificar disponibilidad de servidores MCP oficiales
npm install @anthropic-ai/sdk
# O usar implementación custom con googleapis
```

### Google ADK (IA-1)
```bash
pip install google-adk
# o
npm install @google/generative-ai
```

---

## Riesgos y Mitigaciones

| Riesgo | Probabilidad | Impacto | Mitigación |
|--------|--------------|---------|------------|
| MCP servers no funcionan como esperado | Alta | Alto | Fallback: usar googleapis directo |
| ElevenLabs STT latencia alta | Media | Medio | Fallback: Google STT |
| OAuth flow complejo | Media | Alto | Usar Supabase Auth helpers |
| Gemini rate limits | Baja | Alto | Implementar retry con backoff |
| Tiempo insuficiente | Media | Alto | Priorizar consultas sobre acciones |

---

## Plan de Contingencia (Si no alcanza el tiempo)

### Prioridad 1 (Mínimo viable):
- ✅ Login con Google
- ✅ Consultar emails por voz
- ✅ Consultar calendario por voz
- ✅ Respuestas por voz

### Prioridad 2 (Si hay tiempo):
- ⬜ Enviar emails
- ⬜ Crear eventos
- ⬜ Persistencia de conversaciones

### Prioridad 3 (Nice to have):
- ⬜ Briefing matutino
- ⬜ UI pulida
- ⬜ Multi-idioma

---

## Contactos y Recursos

### Documentación clave:
- Google ADK: https://google.github.io/adk-docs/
- MCP Protocol: https://modelcontextprotocol.io/
- ElevenLabs: https://elevenlabs.io/docs
- Supabase: https://supabase.com/docs
- Nest.js: https://docs.nestjs.com

### Durante el sprint:
- Sync cada 2 horas (5 min standup)
- Canal de Slack/Discord para blockers
- Pair programming si alguien se traba

---

## ¡A construir! 🚀
