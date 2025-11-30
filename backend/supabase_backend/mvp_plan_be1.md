# Plan Backend 1 - Auth + Base de Datos + APIs REST + WebSockets

## Tu Rol en el MVP

Eres el arquitecto del backend principal. Todo pasa por ti: autenticación, base de datos, APIs y comunicación en tiempo real.

---

## Resumen de Responsabilidades

| Fase | Horas | Entregables |
|------|-------|-------------|
| 0: Setup | 0-1 | Nest.js + Supabase configurados |
| 1: Auth | 1-4 | Login Google OAuth funcional |
| 2: APIs | 4-12 | CRUD conversaciones + WebSockets |
| 3: Integración | 12-20 | Todo conectado con FE e IA |

---

## FASE 0: Setup Inicial (Hora 0-1)

### Paso 1: Crear proyecto Nest.js (15 min)

```bash
# Instalar CLI de Nest.js
npm i -g @nestjs/cli

# Crear proyecto
nest new lyo-api
cd lyo-api

# Estructura inicial
lyo-api/
├── src/
│   ├── app.module.ts
│   ├── app.controller.ts
│   ├── app.service.ts
│   └── main.ts
├── .env
├── package.json
└── tsconfig.json
```

### Paso 2: Instalar dependencias (10 min)

```bash
# Auth y seguridad
npm install @nestjs/passport passport passport-google-oauth20 passport-jwt
npm install @nestjs/jwt bcrypt
npm install -D @types/passport-google-oauth20 @types/passport-jwt @types/bcrypt

# Supabase
npm install @supabase/supabase-js

# Configuración
npm install @nestjs/config

# Validación
npm install class-validator class-transformer

# WebSockets
npm install @nestjs/websockets @nestjs/platform-socket.io socket.io

# Google APIs (para tokens)
npm install googleapis google-auth-library

# Utilidades
npm install uuid
npm install -D @types/uuid
```

### Paso 3: Configurar Supabase (20 min)

#### 3.1 Crear proyecto en Supabase
```
1. Ve a https://supabase.com
2. Create new project: "lyo-mvp"
3. Región: South America (São Paulo) - más cercano a Perú
4. Genera password seguro (guárdalo)
5. Espera a que se cree (~2 min)
```

#### 3.2 Obtener credenciales
```
1. Ve a Settings > API
2. Copia:
   - Project URL: https://xxxxx.supabase.co
   - anon/public key: eyJhbGc...
   - service_role key: eyJhbGc... (SECRETO, solo backend)
```

#### 3.3 Crear tablas en SQL Editor

```sql
-- =============================================
-- TABLA: users
-- =============================================
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email VARCHAR(255) UNIQUE NOT NULL,
    name VARCHAR(255),
    avatar_url TEXT,
    
    -- Tokens de Google (encriptados en la app)
    google_access_token TEXT,
    google_refresh_token TEXT,
    google_token_expiry TIMESTAMP WITH TIME ZONE,
    
    -- Metadata
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    last_login_at TIMESTAMP WITH TIME ZONE
);

-- Índice para búsqueda por email
CREATE INDEX idx_users_email ON users(email);

-- =============================================
-- TABLA: conversations
-- =============================================
CREATE TABLE conversations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    
    title VARCHAR(255) DEFAULT 'Nueva conversación',
    
    -- Estado
    is_active BOOLEAN DEFAULT true,
    
    -- Timestamps
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Índice para listar conversaciones de un usuario
CREATE INDEX idx_conversations_user ON conversations(user_id, updated_at DESC);

-- =============================================
-- TABLA: messages
-- =============================================
CREATE TABLE messages (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    conversation_id UUID NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
    
    -- Contenido
    role VARCHAR(20) NOT NULL CHECK (role IN ('user', 'assistant', 'system')),
    content TEXT NOT NULL,
    
    -- Audio (URLs de ElevenLabs o storage)
    audio_input_url TEXT,  -- Audio del usuario (transcrito)
    audio_output_url TEXT, -- Audio de respuesta (TTS)
    
    -- Metadata de acciones del agente
    metadata JSONB DEFAULT '{}',
    -- Ejemplo metadata:
    -- {
    --   "tools_used": ["gmail_list_emails", "calendar_today"],
    --   "actions_taken": [{"tool": "gmail_send_email", "result": "success"}],
    --   "processing_time_ms": 1234
    -- }
    
    -- Timestamps
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Índice para listar mensajes de una conversación
CREATE INDEX idx_messages_conversation ON messages(conversation_id, created_at ASC);

-- =============================================
-- TABLA: agent_actions (log de acciones)
-- =============================================
CREATE TABLE agent_actions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    message_id UUID REFERENCES messages(id) ON DELETE CASCADE,
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    
    -- Acción
    tool_name VARCHAR(100) NOT NULL,
    tool_args JSONB DEFAULT '{}',
    
    -- Resultado
    status VARCHAR(20) DEFAULT 'pending' CHECK (status IN ('pending', 'success', 'error', 'cancelled')),
    result JSONB,
    error_message TEXT,
    
    -- Confirmación del usuario (para acciones destructivas)
    requires_confirmation BOOLEAN DEFAULT false,
    confirmed_at TIMESTAMP WITH TIME ZONE,
    
    -- Timestamps
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    completed_at TIMESTAMP WITH TIME ZONE
);

-- Índice para auditoría
CREATE INDEX idx_agent_actions_user ON agent_actions(user_id, created_at DESC);

-- =============================================
-- FUNCIÓN: Actualizar updated_at automáticamente
-- =============================================
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Triggers para updated_at
CREATE TRIGGER update_users_updated_at
    BEFORE UPDATE ON users
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_conversations_updated_at
    BEFORE UPDATE ON conversations
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- =============================================
-- RLS (Row Level Security) - Opcional para MVP
-- =============================================
-- Habilitar RLS
ALTER TABLE users ENABLE ROW LEVEL SECURITY;
ALTER TABLE conversations ENABLE ROW LEVEL SECURITY;
ALTER TABLE messages ENABLE ROW LEVEL SECURITY;
ALTER TABLE agent_actions ENABLE ROW LEVEL SECURITY;

-- Por ahora, permitir todo desde service_role (backend)
-- En producción, agregar políticas más específicas
```

### Paso 4: Configurar variables de entorno (10 min)

```bash
# .env
# ===== APP =====
NODE_ENV=development
PORT=3001

# ===== SUPABASE =====
SUPABASE_URL=https://xxxxx.supabase.co
SUPABASE_ANON_KEY=eyJhbGc...
SUPABASE_SERVICE_KEY=eyJhbGc...

# ===== GOOGLE OAUTH (lo recibe de BE-2) =====
GOOGLE_CLIENT_ID=xxxxx.apps.googleusercontent.com
GOOGLE_CLIENT_SECRET=GOCSPX-xxxxx
GOOGLE_CALLBACK_URL=http://localhost:3001/auth/google/callback

# ===== JWT =====
JWT_SECRET=tu-super-secreto-muy-largo-y-random-aqui
JWT_EXPIRATION=7d

# ===== ENCRYPTION (para tokens de Google) =====
ENCRYPTION_KEY=32-caracteres-exactos-para-aes256

# ===== FRONTEND =====
FRONTEND_URL=http://localhost:3000
```

### Paso 5: Estructura de carpetas (5 min)

```
src/
├── auth/
│   ├── auth.module.ts
│   ├── auth.controller.ts
│   ├── auth.service.ts
│   ├── strategies/
│   │   ├── google.strategy.ts
│   │   └── jwt.strategy.ts
│   ├── guards/
│   │   └── jwt-auth.guard.ts
│   └── dto/
│       └── auth.dto.ts
├── users/
│   ├── users.module.ts
│   ├── users.service.ts
│   └── dto/
│       └── user.dto.ts
├── conversations/
│   ├── conversations.module.ts
│   ├── conversations.controller.ts
│   ├── conversations.service.ts
│   └── dto/
│       ├── create-conversation.dto.ts
│       └── conversation.dto.ts
├── messages/
│   ├── messages.module.ts
│   ├── messages.controller.ts
│   ├── messages.service.ts
│   └── dto/
│       ├── create-message.dto.ts
│       └── message.dto.ts
├── agent/
│   ├── agent.module.ts
│   ├── agent.controller.ts
│   ├── agent.service.ts
│   └── agent.gateway.ts (WebSocket)
├── voice/
│   ├── voice.module.ts
│   ├── voice.controller.ts
│   └── voice.service.ts
├── shared/
│   ├── supabase/
│   │   ├── supabase.module.ts
│   │   └── supabase.service.ts
│   └── encryption/
│       └── encryption.service.ts
├── app.module.ts
└── main.ts
```

**Entregable Fase 0:** Proyecto corriendo, Supabase con tablas creadas

---

## FASE 1: Autenticación (Hora 1-4)

### Paso 6: Módulo de Supabase (20 min)

```typescript
// src/shared/supabase/supabase.service.ts
import { Injectable } from '@nestjs/common';
import { ConfigService } from '@nestjs/config';
import { createClient, SupabaseClient } from '@supabase/supabase-js';

@Injectable()
export class SupabaseService {
  private supabase: SupabaseClient;

  constructor(private configService: ConfigService) {
    this.supabase = createClient(
      this.configService.get('SUPABASE_URL'),
      this.configService.get('SUPABASE_SERVICE_KEY'), // Service key para bypass RLS
    );
  }

  getClient(): SupabaseClient {
    return this.supabase;
  }
}
```

```typescript
// src/shared/supabase/supabase.module.ts
import { Global, Module } from '@nestjs/common';
import { SupabaseService } from './supabase.service';

@Global()
@Module({
  providers: [SupabaseService],
  exports: [SupabaseService],
})
export class SupabaseModule {}
```

### Paso 7: Servicio de encriptación (20 min)

```typescript
// src/shared/encryption/encryption.service.ts
import { Injectable } from '@nestjs/common';
import { ConfigService } from '@nestjs/config';
import * as crypto from 'crypto';

@Injectable()
export class EncryptionService {
  private algorithm = 'aes-256-gcm';
  private key: Buffer;

  constructor(private configService: ConfigService) {
    const encryptionKey = this.configService.get('ENCRYPTION_KEY');
    this.key = crypto.scryptSync(encryptionKey, 'salt', 32);
  }

  encrypt(text: string): string {
    const iv = crypto.randomBytes(16);
    const cipher = crypto.createCipheriv(this.algorithm, this.key, iv);
    
    let encrypted = cipher.update(text, 'utf8', 'hex');
    encrypted += cipher.final('hex');
    
    const authTag = cipher.getAuthTag();
    
    // Formato: iv:authTag:encrypted
    return `${iv.toString('hex')}:${authTag.toString('hex')}:${encrypted}`;
  }

  decrypt(encryptedData: string): string {
    const [ivHex, authTagHex, encrypted] = encryptedData.split(':');
    
    const iv = Buffer.from(ivHex, 'hex');
    const authTag = Buffer.from(authTagHex, 'hex');
    
    const decipher = crypto.createDecipheriv(this.algorithm, this.key, iv);
    decipher.setAuthTag(authTag);
    
    let decrypted = decipher.update(encrypted, 'hex', 'utf8');
    decrypted += decipher.final('utf8');
    
    return decrypted;
  }
}
```

### Paso 8: Users Service (30 min)

```typescript
// src/users/users.service.ts
import { Injectable } from '@nestjs/common';
import { SupabaseService } from '../shared/supabase/supabase.service';
import { EncryptionService } from '../shared/encryption/encryption.service';

export interface GoogleTokens {
  accessToken: string;
  refreshToken?: string;
  expiryDate?: number;
}

export interface User {
  id: string;
  email: string;
  name: string;
  avatar_url?: string;
  google_access_token?: string;
  google_refresh_token?: string;
  google_token_expiry?: string;
}

@Injectable()
export class UsersService {
  constructor(
    private supabase: SupabaseService,
    private encryption: EncryptionService,
  ) {}

  async findByEmail(email: string): Promise<User | null> {
    const { data, error } = await this.supabase
      .getClient()
      .from('users')
      .select('*')
      .eq('email', email)
      .single();

    if (error || !data) return null;
    return data;
  }

  async findById(id: string): Promise<User | null> {
    const { data, error } = await this.supabase
      .getClient()
      .from('users')
      .select('*')
      .eq('id', id)
      .single();

    if (error || !data) return null;
    return data;
  }

  async createOrUpdate(
    email: string,
    name: string,
    avatarUrl: string,
    tokens: GoogleTokens,
  ): Promise<User> {
    const existingUser = await this.findByEmail(email);

    const userData = {
      email,
      name,
      avatar_url: avatarUrl,
      google_access_token: this.encryption.encrypt(tokens.accessToken),
      google_refresh_token: tokens.refreshToken
        ? this.encryption.encrypt(tokens.refreshToken)
        : null,
      google_token_expiry: tokens.expiryDate
        ? new Date(tokens.expiryDate).toISOString()
        : null,
      last_login_at: new Date().toISOString(),
    };

    if (existingUser) {
      // Update
      const { data, error } = await this.supabase
        .getClient()
        .from('users')
        .update(userData)
        .eq('id', existingUser.id)
        .select()
        .single();

      if (error) throw error;
      return data;
    } else {
      // Create
      const { data, error } = await this.supabase
        .getClient()
        .from('users')
        .insert(userData)
        .select()
        .single();

      if (error) throw error;
      return data;
    }
  }

  async getDecryptedTokens(userId: string): Promise<GoogleTokens | null> {
    const user = await this.findById(userId);
    if (!user || !user.google_access_token) return null;

    return {
      accessToken: this.encryption.decrypt(user.google_access_token),
      refreshToken: user.google_refresh_token
        ? this.encryption.decrypt(user.google_refresh_token)
        : undefined,
      expiryDate: user.google_token_expiry
        ? new Date(user.google_token_expiry).getTime()
        : undefined,
    };
  }

  async updateTokens(userId: string, tokens: GoogleTokens): Promise<void> {
    const { error } = await this.supabase
      .getClient()
      .from('users')
      .update({
        google_access_token: this.encryption.encrypt(tokens.accessToken),
        google_refresh_token: tokens.refreshToken
          ? this.encryption.encrypt(tokens.refreshToken)
          : undefined,
        google_token_expiry: tokens.expiryDate
          ? new Date(tokens.expiryDate).toISOString()
          : undefined,
      })
      .eq('id', userId);

    if (error) throw error;
  }
}
```

### Paso 9: Google Strategy (30 min)

```typescript
// src/auth/strategies/google.strategy.ts
import { Injectable } from '@nestjs/common';
import { PassportStrategy } from '@nestjs/passport';
import { Strategy, VerifyCallback } from 'passport-google-oauth20';
import { ConfigService } from '@nestjs/config';

@Injectable()
export class GoogleStrategy extends PassportStrategy(Strategy, 'google') {
  constructor(private configService: ConfigService) {
    super({
      clientID: configService.get('GOOGLE_CLIENT_ID'),
      clientSecret: configService.get('GOOGLE_CLIENT_SECRET'),
      callbackURL: configService.get('GOOGLE_CALLBACK_URL'),
      scope: [
        'email',
        'profile',
        'https://www.googleapis.com/auth/gmail.readonly',
        'https://www.googleapis.com/auth/gmail.send',
        'https://www.googleapis.com/auth/gmail.compose',
        'https://www.googleapis.com/auth/calendar.readonly',
        'https://www.googleapis.com/auth/calendar.events',
      ],
      accessType: 'offline', // Para obtener refresh_token
      prompt: 'consent', // Forzar consentimiento para obtener refresh_token
    });
  }

  async validate(
    accessToken: string,
    refreshToken: string,
    profile: any,
    done: VerifyCallback,
  ): Promise<any> {
    const { emails, displayName, photos } = profile;

    const user = {
      email: emails[0].value,
      name: displayName,
      avatar: photos[0]?.value,
      accessToken,
      refreshToken,
    };

    done(null, user);
  }
}
```

### Paso 10: JWT Strategy (20 min)

```typescript
// src/auth/strategies/jwt.strategy.ts
import { Injectable, UnauthorizedException } from '@nestjs/common';
import { PassportStrategy } from '@nestjs/passport';
import { ExtractJwt, Strategy } from 'passport-jwt';
import { ConfigService } from '@nestjs/config';
import { UsersService } from '../../users/users.service';

@Injectable()
export class JwtStrategy extends PassportStrategy(Strategy) {
  constructor(
    private configService: ConfigService,
    private usersService: UsersService,
  ) {
    super({
      jwtFromRequest: ExtractJwt.fromAuthHeaderAsBearerToken(),
      ignoreExpiration: false,
      secretOrKey: configService.get('JWT_SECRET'),
    });
  }

  async validate(payload: any) {
    const user = await this.usersService.findById(payload.sub);
    
    if (!user) {
      throw new UnauthorizedException('Usuario no encontrado');
    }

    // Obtener tokens desencriptados para el request
    const tokens = await this.usersService.getDecryptedTokens(user.id);

    return {
      id: user.id,
      email: user.email,
      name: user.name,
      googleAccessToken: tokens?.accessToken,
      googleRefreshToken: tokens?.refreshToken,
    };
  }
}
```

### Paso 11: Auth Service (30 min)

```typescript
// src/auth/auth.service.ts
import { Injectable } from '@nestjs/common';
import { JwtService } from '@nestjs/jwt';
import { UsersService } from '../users/users.service';

@Injectable()
export class AuthService {
  constructor(
    private usersService: UsersService,
    private jwtService: JwtService,
  ) {}

  async validateGoogleUser(googleUser: any) {
    const { email, name, avatar, accessToken, refreshToken } = googleUser;

    // Crear o actualizar usuario
    const user = await this.usersService.createOrUpdate(
      email,
      name,
      avatar,
      {
        accessToken,
        refreshToken,
        expiryDate: Date.now() + 3600 * 1000, // 1 hora
      },
    );

    return user;
  }

  async login(user: any) {
    const payload = {
      sub: user.id,
      email: user.email,
      name: user.name,
    };

    return {
      access_token: this.jwtService.sign(payload),
      user: {
        id: user.id,
        email: user.email,
        name: user.name,
        avatar_url: user.avatar_url,
      },
    };
  }

  async getProfile(userId: string) {
    const user = await this.usersService.findById(userId);
    
    if (!user) return null;

    return {
      id: user.id,
      email: user.email,
      name: user.name,
      avatar_url: user.avatar_url,
    };
  }
}
```

### Paso 12: Auth Controller (30 min)

```typescript
// src/auth/auth.controller.ts
import {
  Controller,
  Get,
  Req,
  Res,
  UseGuards,
} from '@nestjs/common';
import { AuthGuard } from '@nestjs/passport';
import { Response } from 'express';
import { ConfigService } from '@nestjs/config';
import { AuthService } from './auth.service';
import { JwtAuthGuard } from './guards/jwt-auth.guard';

@Controller('auth')
export class AuthController {
  constructor(
    private authService: AuthService,
    private configService: ConfigService,
  ) {}

  // Iniciar login con Google
  @Get('google')
  @UseGuards(AuthGuard('google'))
  async googleAuth() {
    // Redirige a Google automáticamente
  }

  // Callback de Google
  @Get('google/callback')
  @UseGuards(AuthGuard('google'))
  async googleAuthCallback(@Req() req, @Res() res: Response) {
    try {
      // Validar y crear/actualizar usuario
      const user = await this.authService.validateGoogleUser(req.user);
      
      // Generar JWT
      const { access_token } = await this.authService.login(user);
      
      // Redirigir al frontend con el token
      const frontendUrl = this.configService.get('FRONTEND_URL');
      res.redirect(`${frontendUrl}/auth/callback?token=${access_token}`);
    } catch (error) {
      const frontendUrl = this.configService.get('FRONTEND_URL');
      res.redirect(`${frontendUrl}/auth/error?message=${error.message}`);
    }
  }

  // Obtener usuario actual
  @Get('me')
  @UseGuards(JwtAuthGuard)
  async getMe(@Req() req) {
    return this.authService.getProfile(req.user.id);
  }

  // Verificar token
  @Get('verify')
  @UseGuards(JwtAuthGuard)
  async verifyToken(@Req() req) {
    return { valid: true, user: req.user };
  }
}
```

### Paso 13: JWT Auth Guard (10 min)

```typescript
// src/auth/guards/jwt-auth.guard.ts
import { Injectable, ExecutionContext, UnauthorizedException } from '@nestjs/common';
import { AuthGuard } from '@nestjs/passport';

@Injectable()
export class JwtAuthGuard extends AuthGuard('jwt') {
  canActivate(context: ExecutionContext) {
    return super.canActivate(context);
  }

  handleRequest(err: any, user: any, info: any) {
    if (err || !user) {
      throw err || new UnauthorizedException('Token inválido o expirado');
    }
    return user;
  }
}
```

### Paso 14: Auth Module (15 min)

```typescript
// src/auth/auth.module.ts
import { Module } from '@nestjs/common';
import { JwtModule } from '@nestjs/jwt';
import { PassportModule } from '@nestjs/passport';
import { ConfigModule, ConfigService } from '@nestjs/config';
import { AuthController } from './auth.controller';
import { AuthService } from './auth.service';
import { GoogleStrategy } from './strategies/google.strategy';
import { JwtStrategy } from './strategies/jwt.strategy';
import { UsersModule } from '../users/users.module';

@Module({
  imports: [
    PassportModule.register({ defaultStrategy: 'jwt' }),
    JwtModule.registerAsync({
      imports: [ConfigModule],
      useFactory: async (configService: ConfigService) => ({
        secret: configService.get('JWT_SECRET'),
        signOptions: { expiresIn: configService.get('JWT_EXPIRATION') },
      }),
      inject: [ConfigService],
    }),
    UsersModule,
  ],
  controllers: [AuthController],
  providers: [AuthService, GoogleStrategy, JwtStrategy],
  exports: [AuthService, JwtModule],
})
export class AuthModule {}
```

**Entregable Fase 1:** Login con Google funcional, JWT generándose

---

## FASE 2: APIs Core (Hora 4-12)

### Paso 15: Conversations Service (45 min)

```typescript
// src/conversations/conversations.service.ts
import { Injectable, NotFoundException } from '@nestjs/common';
import { SupabaseService } from '../shared/supabase/supabase.service';

export interface Conversation {
  id: string;
  user_id: string;
  title: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

@Injectable()
export class ConversationsService {
  constructor(private supabase: SupabaseService) {}

  async create(userId: string, title?: string): Promise<Conversation> {
    const { data, error } = await this.supabase
      .getClient()
      .from('conversations')
      .insert({
        user_id: userId,
        title: title || 'Nueva conversación',
      })
      .select()
      .single();

    if (error) throw error;
    return data;
  }

  async findAllByUser(userId: string): Promise<Conversation[]> {
    const { data, error } = await this.supabase
      .getClient()
      .from('conversations')
      .select('*')
      .eq('user_id', userId)
      .eq('is_active', true)
      .order('updated_at', { ascending: false });

    if (error) throw error;
    return data || [];
  }

  async findOne(id: string, userId: string): Promise<Conversation> {
    const { data, error } = await this.supabase
      .getClient()
      .from('conversations')
      .select('*')
      .eq('id', id)
      .eq('user_id', userId)
      .single();

    if (error || !data) {
      throw new NotFoundException('Conversación no encontrada');
    }
    return data;
  }

  async updateTitle(id: string, userId: string, title: string): Promise<Conversation> {
    const { data, error } = await this.supabase
      .getClient()
      .from('conversations')
      .update({ title })
      .eq('id', id)
      .eq('user_id', userId)
      .select()
      .single();

    if (error) throw error;
    return data;
  }

  async delete(id: string, userId: string): Promise<void> {
    // Soft delete
    const { error } = await this.supabase
      .getClient()
      .from('conversations')
      .update({ is_active: false })
      .eq('id', id)
      .eq('user_id', userId);

    if (error) throw error;
  }

  async touch(id: string): Promise<void> {
    // Actualizar updated_at cuando hay actividad
    const { error } = await this.supabase
      .getClient()
      .from('conversations')
      .update({ updated_at: new Date().toISOString() })
      .eq('id', id);

    if (error) throw error;
  }
}
```

### Paso 16: Conversations Controller (30 min)

```typescript
// src/conversations/conversations.controller.ts
import {
  Controller,
  Get,
  Post,
  Patch,
  Delete,
  Body,
  Param,
  Req,
  UseGuards,
} from '@nestjs/common';
import { JwtAuthGuard } from '../auth/guards/jwt-auth.guard';
import { ConversationsService } from './conversations.service';

@Controller('conversations')
@UseGuards(JwtAuthGuard)
export class ConversationsController {
  constructor(private conversationsService: ConversationsService) {}

  @Post()
  async create(@Req() req, @Body() body: { title?: string }) {
    return this.conversationsService.create(req.user.id, body.title);
  }

  @Get()
  async findAll(@Req() req) {
    return this.conversationsService.findAllByUser(req.user.id);
  }

  @Get(':id')
  async findOne(@Param('id') id: string, @Req() req) {
    return this.conversationsService.findOne(id, req.user.id);
  }

  @Patch(':id')
  async update(
    @Param('id') id: string,
    @Req() req,
    @Body() body: { title: string },
  ) {
    return this.conversationsService.updateTitle(id, req.user.id, body.title);
  }

  @Delete(':id')
  async remove(@Param('id') id: string, @Req() req) {
    await this.conversationsService.delete(id, req.user.id);
    return { success: true };
  }
}
```

### Paso 17: Messages Service (45 min)

```typescript
// src/messages/messages.service.ts
import { Injectable, NotFoundException } from '@nestjs/common';
import { SupabaseService } from '../shared/supabase/supabase.service';
import { ConversationsService } from '../conversations/conversations.service';

export interface Message {
  id: string;
  conversation_id: string;
  role: 'user' | 'assistant' | 'system';
  content: string;
  audio_input_url?: string;
  audio_output_url?: string;
  metadata?: any;
  created_at: string;
}

export interface CreateMessageDto {
  conversationId: string;
  role: 'user' | 'assistant' | 'system';
  content: string;
  audioInputUrl?: string;
  audioOutputUrl?: string;
  metadata?: any;
}

@Injectable()
export class MessagesService {
  constructor(
    private supabase: SupabaseService,
    private conversationsService: ConversationsService,
  ) {}

  async create(userId: string, dto: CreateMessageDto): Promise<Message> {
    // Verificar que la conversación pertenece al usuario
    await this.conversationsService.findOne(dto.conversationId, userId);

    const { data, error } = await this.supabase
      .getClient()
      .from('messages')
      .insert({
        conversation_id: dto.conversationId,
        role: dto.role,
        content: dto.content,
        audio_input_url: dto.audioInputUrl,
        audio_output_url: dto.audioOutputUrl,
        metadata: dto.metadata || {},
      })
      .select()
      .single();

    if (error) throw error;

    // Actualizar timestamp de la conversación
    await this.conversationsService.touch(dto.conversationId);

    return data;
  }

  async findByConversation(
    conversationId: string,
    userId: string,
  ): Promise<Message[]> {
    // Verificar pertenencia
    await this.conversationsService.findOne(conversationId, userId);

    const { data, error } = await this.supabase
      .getClient()
      .from('messages')
      .select('*')
      .eq('conversation_id', conversationId)
      .order('created_at', { ascending: true });

    if (error) throw error;
    return data || [];
  }

  async getConversationContext(
    conversationId: string,
    userId: string,
    limit: number = 20,
  ): Promise<Message[]> {
    // Obtener últimos N mensajes para contexto del agente
    await this.conversationsService.findOne(conversationId, userId);

    const { data, error } = await this.supabase
      .getClient()
      .from('messages')
      .select('*')
      .eq('conversation_id', conversationId)
      .order('created_at', { ascending: false })
      .limit(limit);

    if (error) throw error;
    
    // Revertir para orden cronológico
    return (data || []).reverse();
  }
}
```

### Paso 18: Messages Controller (20 min)

```typescript
// src/messages/messages.controller.ts
import {
  Controller,
  Get,
  Post,
  Body,
  Param,
  Req,
  UseGuards,
  Query,
} from '@nestjs/common';
import { JwtAuthGuard } from '../auth/guards/jwt-auth.guard';
import { MessagesService } from './messages.service';

@Controller('messages')
@UseGuards(JwtAuthGuard)
export class MessagesController {
  constructor(private messagesService: MessagesService) {}

  @Get('conversation/:conversationId')
  async findByConversation(
    @Param('conversationId') conversationId: string,
    @Req() req,
  ) {
    return this.messagesService.findByConversation(conversationId, req.user.id);
  }

  @Post()
  async create(
    @Req() req,
    @Body()
    body: {
      conversationId: string;
      content: string;
      audioInputUrl?: string;
    },
  ) {
    return this.messagesService.create(req.user.id, {
      conversationId: body.conversationId,
      role: 'user',
      content: body.content,
      audioInputUrl: body.audioInputUrl,
    });
  }
}
```

### Paso 19: WebSocket Gateway (1 hora)

```typescript
// src/agent/agent.gateway.ts
import {
  WebSocketGateway,
  WebSocketServer,
  SubscribeMessage,
  OnGatewayConnection,
  OnGatewayDisconnect,
  ConnectedSocket,
  MessageBody,
} from '@nestjs/websockets';
import { Server, Socket } from 'socket.io';
import { JwtService } from '@nestjs/jwt';
import { UsersService } from '../users/users.service';

interface AuthenticatedSocket extends Socket {
  user?: {
    id: string;
    email: string;
    googleAccessToken?: string;
    googleRefreshToken?: string;
  };
}

@WebSocketGateway({
  cors: {
    origin: process.env.FRONTEND_URL || 'http://localhost:3000',
    credentials: true,
  },
  namespace: '/agent',
})
export class AgentGateway implements OnGatewayConnection, OnGatewayDisconnect {
  @WebSocketServer()
  server: Server;

  private connectedUsers: Map<string, string> = new Map(); // odatuserId -> socketId

  constructor(
    private jwtService: JwtService,
    private usersService: UsersService,
  ) {}

  async handleConnection(client: AuthenticatedSocket) {
    try {
      // Extraer token del handshake
      const token = client.handshake.auth?.token ||
        client.handshake.headers?.authorization?.replace('Bearer ', '');

      if (!token) {
        client.disconnect();
        return;
      }

      // Verificar JWT
      const payload = this.jwtService.verify(token);
      const tokens = await this.usersService.getDecryptedTokens(payload.sub);

      client.user = {
        id: payload.sub,
        email: payload.email,
        googleAccessToken: tokens?.accessToken,
        googleRefreshToken: tokens?.refreshToken,
      };

      // Registrar conexión
      this.connectedUsers.set(payload.sub, client.id);
      
      // Unir al room del usuario
      client.join(`user:${payload.sub}`);

      console.log(`Usuario conectado: ${payload.email}`);
    } catch (error) {
      console.error('Error de autenticación WebSocket:', error.message);
      client.disconnect();
    }
  }

  handleDisconnect(client: AuthenticatedSocket) {
    if (client.user) {
      this.connectedUsers.delete(client.user.id);
      console.log(`Usuario desconectado: ${client.user.email}`);
    }
  }

  // Recibir mensaje del usuario
  @SubscribeMessage('message')
  async handleMessage(
    @ConnectedSocket() client: AuthenticatedSocket,
    @MessageBody() data: { conversationId: string; content: string },
  ) {
    if (!client.user) return;

    // Emitir que el agente está procesando
    this.emitToUser(client.user.id, 'agent:thinking', {
      conversationId: data.conversationId,
    });

    // Aquí se integra con el servicio del agente (IA-1)
    // Por ahora, emitimos un placeholder
    // El AgentService será implementado por IA-1

    return { received: true };
  }

  // Métodos para emitir eventos
  emitToUser(userId: string, event: string, data: any) {
    this.server.to(`user:${userId}`).emit(event, data);
  }

  emitAgentResponse(userId: string, conversationId: string, message: any) {
    this.emitToUser(userId, 'agent:response', {
      conversationId,
      message,
    });
  }

  emitAgentAction(userId: string, conversationId: string, action: any) {
    this.emitToUser(userId, 'agent:action', {
      conversationId,
      action,
    });
  }

  emitAgentError(userId: string, conversationId: string, error: string) {
    this.emitToUser(userId, 'agent:error', {
      conversationId,
      error,
    });
  }
}
```

### Paso 20: Voice Controller (45 min)

```typescript
// src/voice/voice.controller.ts
import {
  Controller,
  Post,
  Body,
  Req,
  UseGuards,
  HttpException,
  HttpStatus,
} from '@nestjs/common';
import { JwtAuthGuard } from '../auth/guards/jwt-auth.guard';
import { VoiceService } from './voice.service';

@Controller('voice')
@UseGuards(JwtAuthGuard)
export class VoiceController {
  constructor(private voiceService: VoiceService) {}

  // Speech-to-Text
  @Post('transcribe')
  async transcribe(
    @Body() body: { audio: string }, // Base64 audio
  ) {
    try {
      const text = await this.voiceService.transcribe(body.audio);
      return { text };
    } catch (error) {
      throw new HttpException(
        'Error al transcribir audio',
        HttpStatus.INTERNAL_SERVER_ERROR,
      );
    }
  }

  // Text-to-Speech
  @Post('synthesize')
  async synthesize(
    @Body() body: { text: string; voiceId?: string },
  ) {
    try {
      const audioUrl = await this.voiceService.synthesize(
        body.text,
        body.voiceId,
      );
      return { audioUrl };
    } catch (error) {
      throw new HttpException(
        'Error al sintetizar audio',
        HttpStatus.INTERNAL_SERVER_ERROR,
      );
    }
  }
}
```

### Paso 21: Voice Service - ElevenLabs (45 min)

```typescript
// src/voice/voice.service.ts
import { Injectable } from '@nestjs/common';
import { ConfigService } from '@nestjs/config';
import axios from 'axios';

@Injectable()
export class VoiceService {
  private elevenLabsApiKey: string;
  private defaultVoiceId: string;

  constructor(private configService: ConfigService) {
    this.elevenLabsApiKey = this.configService.get('ELEVENLABS_API_KEY');
    this.defaultVoiceId = this.configService.get('ELEVENLABS_VOICE_ID') || '21m00Tcm4TlvDq8ikWAM'; // Rachel
  }

  // Speech-to-Text usando ElevenLabs
  async transcribe(audioBase64: string): Promise<string> {
    try {
      // Convertir base64 a buffer
      const audioBuffer = Buffer.from(audioBase64, 'base64');

      // ElevenLabs STT endpoint
      const response = await axios.post(
        'https://api.elevenlabs.io/v1/speech-to-text',
        audioBuffer,
        {
          headers: {
            'xi-api-key': this.elevenLabsApiKey,
            'Content-Type': 'audio/mpeg', // Ajustar según formato
          },
        },
      );

      return response.data.text;
    } catch (error) {
      console.error('Error en STT:', error.response?.data || error.message);
      throw error;
    }
  }

  // Text-to-Speech usando ElevenLabs
  async synthesize(text: string, voiceId?: string): Promise<string> {
    try {
      const response = await axios.post(
        `https://api.elevenlabs.io/v1/text-to-speech/${voiceId || this.defaultVoiceId}`,
        {
          text,
          model_id: 'eleven_multilingual_v2',
          voice_settings: {
            stability: 0.5,
            similarity_boost: 0.75,
            style: 0.3,
            use_speaker_boost: true,
          },
        },
        {
          headers: {
            'xi-api-key': this.elevenLabsApiKey,
            'Content-Type': 'application/json',
            Accept: 'audio/mpeg',
          },
          responseType: 'arraybuffer',
        },
      );

      // Convertir a base64 para enviar al frontend
      const audioBase64 = Buffer.from(response.data).toString('base64');
      return `data:audio/mpeg;base64,${audioBase64}`;
    } catch (error) {
      console.error('Error en TTS:', error.response?.data || error.message);
      throw error;
    }
  }

  // Stream TTS (para respuestas largas)
  async synthesizeStream(text: string, voiceId?: string): Promise<NodeJS.ReadableStream> {
    const response = await axios.post(
      `https://api.elevenlabs.io/v1/text-to-speech/${voiceId || this.defaultVoiceId}/stream`,
      {
        text,
        model_id: 'eleven_multilingual_v2',
        voice_settings: {
          stability: 0.5,
          similarity_boost: 0.75,
        },
      },
      {
        headers: {
          'xi-api-key': this.elevenLabsApiKey,
          'Content-Type': 'application/json',
        },
        responseType: 'stream',
      },
    );

    return response.data;
  }
}
```

### Paso 22: App Module Final (20 min)

```typescript
// src/app.module.ts
import { Module } from '@nestjs/common';
import { ConfigModule } from '@nestjs/config';
import { SupabaseModule } from './shared/supabase/supabase.module';
import { AuthModule } from './auth/auth.module';
import { UsersModule } from './users/users.module';
import { ConversationsModule } from './conversations/conversations.module';
import { MessagesModule } from './messages/messages.module';
import { AgentModule } from './agent/agent.module';
import { VoiceModule } from './voice/voice.module';
import { MCPModule } from './mcp/mcp.module'; // De BE-2

@Module({
  imports: [
    ConfigModule.forRoot({
      isGlobal: true,
      envFilePath: '.env',
    }),
    SupabaseModule,
    AuthModule,
    UsersModule,
    ConversationsModule,
    MessagesModule,
    AgentModule,
    VoiceModule,
    MCPModule,
  ],
})
export class AppModule {}
```

### Paso 23: Main.ts (10 min)

```typescript
// src/main.ts
import { NestFactory } from '@nestjs/core';
import { ValidationPipe } from '@nestjs/common';
import { AppModule } from './app.module';

async function bootstrap() {
  const app = await NestFactory.create(AppModule);

  // CORS
  app.enableCors({
    origin: process.env.FRONTEND_URL || 'http://localhost:3000',
    credentials: true,
  });

  // Validación global
  app.useGlobalPipes(
    new ValidationPipe({
      whitelist: true,
      transform: true,
    }),
  );

  // Prefijo global
  app.setGlobalPrefix('api');

  const port = process.env.PORT || 3001;
  await app.listen(port);
  
  console.log(`🚀 Lyo API running on http://localhost:${port}`);
}

bootstrap();
```

---

## FASE 3 y 4: Integración y Deploy (Hora 12-24)

### Lo que necesitas coordinar:

**Con BE-2:**
- Importar MCPModule en AppModule
- Recibir MCPService para ejecutar tools

**Con IA-1:**
- Exponer endpoint POST /agent/execute
- Integrar AgentGateway con el servicio del agente
- Pasar contexto de conversación al agente

**Con Frontend:**
- Verificar que todos los endpoints funcionan
- Testear WebSocket connection
- Verificar CORS

---

## Checklist Final BE-1

### Fase 0 (Hora 0-1)
```
□ Proyecto Nest.js creado
□ Dependencias instaladas
□ Supabase proyecto creado
□ Tablas SQL ejecutadas
□ .env configurado
□ Estructura de carpetas lista
```

### Fase 1 (Hora 1-4)
```
□ SupabaseService funcionando
□ EncryptionService funcionando
□ UsersService funcionando
□ Google Strategy configurada
□ JWT Strategy configurada
□ AuthController con /google y /callback
□ Login completo testeado
```

### Fase 2 (Hora 4-12)
```
□ ConversationsService CRUD completo
□ MessagesService CRUD completo
□ WebSocket Gateway funcionando
□ VoiceService con ElevenLabs
□ Todos los endpoints testeados
```

### Fase 3-4 (Hora 12-24)
```
□ MCPModule integrado de BE-2
□ AgentService integrado de IA-1
□ Deploy en Vercel/Railway
□ Variables de entorno en producción
□ Testing end-to-end
```

---

## Endpoints Finales

```
AUTH
POST   /api/auth/google          → Iniciar OAuth
GET    /api/auth/google/callback → Callback OAuth
GET    /api/auth/me              → Usuario actual
GET    /api/auth/verify          → Verificar token

CONVERSATIONS
POST   /api/conversations        → Crear conversación
GET    /api/conversations        → Listar conversaciones
GET    /api/conversations/:id    → Detalle conversación
PATCH  /api/conversations/:id    → Actualizar título
DELETE /api/conversations/:id    → Eliminar (soft)

MESSAGES
GET    /api/messages/conversation/:id → Mensajes de conversación
POST   /api/messages                  → Crear mensaje

VOICE
POST   /api/voice/transcribe    → Audio → Texto
POST   /api/voice/synthesize    → Texto → Audio

WEBSOCKET
ws://localhost:3001/agent       → Conexión real-time
  → emit 'message'              → Enviar mensaje al agente
  ← on 'agent:thinking'         → Agente procesando
  ← on 'agent:action'           → Agente ejecutando acción
  ← on 'agent:response'         → Respuesta del agente
  ← on 'agent:error'            → Error
```

---

## ¿Preguntas?

Avísame cuando tengas las credenciales de BE-2 y te ayudo con el testing.
