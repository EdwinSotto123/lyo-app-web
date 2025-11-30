// src/mcp/mcp.service.ts
import { Injectable } from '@nestjs/common';
import { google } from 'googleapis';
import { OAuth2Client } from 'google-auth-library';
import { ConfigService } from '@nestjs/config';

@Injectable()
export class MCPService {
    private oauth2Client: OAuth2Client;

    constructor(private configService: ConfigService) {
        this.oauth2Client = new google.auth.OAuth2(
            this.configService.get('GOOGLE_CLIENT_ID'),
            this.configService.get('GOOGLE_CLIENT_SECRET'),
            this.configService.get('GOOGLE_REDIRECT_URI'),
        );
    }

    createClientForUser(accessToken: string, refreshToken?: string): OAuth2Client {
        const client = new google.auth.OAuth2(
            this.configService.get('GOOGLE_CLIENT_ID'),
            this.configService.get('GOOGLE_CLIENT_SECRET'),
        );

        client.setCredentials({
            access_token: accessToken,
            refresh_token: refreshToken,
        });

        return client;
    }

    // Ejecutar cualquier tool del agente
    async executeTool(
        toolName: string,
        args: any,
        userAuth: OAuth2Client,
    ): Promise<any> {
        const tools: Record<string, Function> = {
            gmail_list_emails: () => this.listEmails(args, userAuth),
            gmail_get_email: () => this.getEmail(args, userAuth),
            gmail_send_email: () => this.sendEmail(args, userAuth),
            gmail_search_emails: () => this.searchEmails(args, userAuth),
            calendar_today: () => this.getTodayEvents(userAuth),
            calendar_list_events: () => this.listEvents(args, userAuth),
            calendar_create_event: () => this.createEvent(args, userAuth),
        };

        const toolFn = tools[toolName];
        if (!toolFn) {
            throw new Error(`Tool no encontrado: ${toolName}`);
        }

        return toolFn();
    }

    // ============ GMAIL TOOLS ============

    async listEmails(args: any, auth: OAuth2Client) {
        const gmail = google.gmail({ version: 'v1', auth });

        const response = await gmail.users.messages.list({
            userId: 'me',
            q: args.query || '',
            maxResults: args.maxResults || 10,
        });

        const messages = response.data.messages || [];

        const emails = await Promise.all(
            messages.slice(0, 10).map(async (msg) => {
                const detail = await gmail.users.messages.get({
                    userId: 'me',
                    id: msg.id!,
                    format: 'metadata',
                    metadataHeaders: ['From', 'Subject', 'Date'],
                });

                const headers = detail.data.payload?.headers || [];
                return {
                    id: msg.id,
                    from: headers.find((h) => h.name === 'From')?.value,
                    subject: headers.find((h) => h.name === 'Subject')?.value,
                    date: headers.find((h) => h.name === 'Date')?.value,
                    snippet: detail.data.snippet,
                };
            }),
        );

        return { emails, count: emails.length };
    }

    async getEmail(args: { emailId: string }, auth: OAuth2Client) {
        const gmail = google.gmail({ version: 'v1', auth });

        const response = await gmail.users.messages.get({
            userId: 'me',
            id: args.emailId,
            format: 'full',
        });

        const headers = response.data.payload?.headers || [];

        let body = '';
        if (response.data.payload?.body?.data) {
            body = Buffer.from(response.data.payload.body.data, 'base64').toString();
        } else if (response.data.payload?.parts) {
            const textPart = response.data.payload.parts.find(
                (p) => p.mimeType === 'text/plain',
            );
            if (textPart?.body?.data) {
                body = Buffer.from(textPart.body.data, 'base64').toString();
            }
        }

        return {
            id: response.data.id,
            from: headers.find((h) => h.name === 'From')?.value,
            to: headers.find((h) => h.name === 'To')?.value,
            subject: headers.find((h) => h.name === 'Subject')?.value,
            date: headers.find((h) => h.name === 'Date')?.value,
            body,
        };
    }

    async sendEmail(
        args: { to: string; subject: string; body: string },
        auth: OAuth2Client,
    ) {
        const gmail = google.gmail({ version: 'v1', auth });

        const message = [
            `To: ${args.to}`,
            `Subject: ${args.subject}`,
            'Content-Type: text/plain; charset=utf-8',
            '',
            args.body,
        ].join('\n');

        const encodedMessage = Buffer.from(message)
            .toString('base64')
            .replace(/\+/g, '-')
            .replace(/\//g, '_')
            .replace(/=+$/, '');

        const response = await gmail.users.messages.send({
            userId: 'me',
            requestBody: { raw: encodedMessage },
        });

        return {
            success: true,
            messageId: response.data.id,
            message: `Email enviado a ${args.to}`,
        };
    }

    async searchEmails(args: { query: string }, auth: OAuth2Client) {
        return this.listEmails({ query: args.query, maxResults: 20 }, auth);
    }

    // ============ CALENDAR TOOLS ============

    async getTodayEvents(auth: OAuth2Client) {
        const now = new Date();
        const startOfDay = new Date(now.getFullYear(), now.getMonth(), now.getDate());
        const endOfDay = new Date(startOfDay.getTime() + 24 * 60 * 60 * 1000);

        return this.listEvents(
            {
                timeMin: startOfDay.toISOString(),
                timeMax: endOfDay.toISOString(),
            },
            auth,
        );
    }

    async listEvents(
        args: { timeMin?: string; timeMax?: string; maxResults?: number },
        auth: OAuth2Client,
    ) {
        const calendar = google.calendar({ version: 'v3', auth });

        const now = new Date();
        const nextWeek = new Date(now.getTime() + 7 * 24 * 60 * 60 * 1000);

        const response = await calendar.events.list({
            calendarId: 'primary',
            timeMin: args.timeMin || now.toISOString(),
            timeMax: args.timeMax || nextWeek.toISOString(),
            maxResults: args.maxResults || 10,
            singleEvents: true,
            orderBy: 'startTime',
        });

        const events = (response.data.items || []).map((event) => ({
            id: event.id,
            summary: event.summary,
            description: event.description,
            start: event.start?.dateTime || event.start?.date,
            end: event.end?.dateTime || event.end?.date,
            attendees: event.attendees?.map((a) => a.email),
            location: event.location,
            meetLink: event.hangoutLink,
        }));

        return { events, count: events.length };
    }

    async createEvent(
        args: {
            summary: string;
            description?: string;
            startDateTime: string;
            endDateTime: string;
            attendees?: string[];
        },
        auth: OAuth2Client,
    ) {
        const calendar = google.calendar({ version: 'v3', auth });

        const event = {
            summary: args.summary,
            description: args.description,
            start: { dateTime: args.startDateTime, timeZone: 'America/Lima' },
            end: { dateTime: args.endDateTime, timeZone: 'America/Lima' },
            attendees: args.attendees?.map((email) => ({ email })),
        };

        const response = await calendar.events.insert({
            calendarId: 'primary',
            requestBody: event,
            sendUpdates: 'all',
        });

        return {
            success: true,
            eventId: response.data.id,
            message: `Evento "${args.summary}" creado`,
            link: response.data.htmlLink,
        };
    }

    // Tools disponibles para el agente
    getToolsSchema() {
        return [
            {
                name: 'gmail_list_emails',
                description: 'Lista los emails recientes del usuario. Usa query para filtrar.',
                parameters: {
                    type: 'object',
                    properties: {
                        query: { type: 'string', description: 'Filtro de búsqueda (ej: "is:unread", "from:juan@email.com")' },
                        maxResults: { type: 'number', description: 'Máximo de resultados' },
                    },
                },
            },
            {
                name: 'gmail_get_email',
                description: 'Obtiene el contenido completo de un email',
                parameters: {
                    type: 'object',
                    properties: {
                        emailId: { type: 'string', description: 'ID del email' },
                    },
                    required: ['emailId'],
                },
            },
            {
                name: 'gmail_send_email',
                description: 'Envía un email a un destinatario',
                parameters: {
                    type: 'object',
                    properties: {
                        to: { type: 'string', description: 'Email del destinatario' },
                        subject: { type: 'string', description: 'Asunto' },
                        body: { type: 'string', description: 'Contenido del email' },
                    },
                    required: ['to', 'subject', 'body'],
                },
            },
            {
                name: 'calendar_today',
                description: 'Obtiene todos los eventos del día de hoy',
                parameters: { type: 'object', properties: {} },
            },
            {
                name: 'calendar_list_events',
                description: 'Lista eventos en un rango de fechas',
                parameters: {
                    type: 'object',
                    properties: {
                        timeMin: { type: 'string', description: 'Fecha inicio (ISO 8601)' },
                        timeMax: { type: 'string', description: 'Fecha fin (ISO 8601)' },
                    },
                },
            },
            {
                name: 'calendar_create_event',
                description: 'Crea un nuevo evento en el calendario',
                parameters: {
                    type: 'object',
                    properties: {
                        summary: { type: 'string', description: 'Título del evento' },
                        startDateTime: { type: 'string', description: 'Inicio (ISO 8601)' },
                        endDateTime: { type: 'string', description: 'Fin (ISO 8601)' },
                        attendees: { type: 'array', items: { type: 'string' }, description: 'Emails de invitados' },
                    },
                    required: ['summary', 'startDateTime', 'endDateTime'],
                },
            },
        ];
    }
}