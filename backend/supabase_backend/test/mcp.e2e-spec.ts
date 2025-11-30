import { Test, TestingModule } from '@nestjs/testing';
import { INestApplication } from '@nestjs/common';
import * as request from 'supertest';
import { App } from 'supertest/types';
import { AppModule } from './../src/app.module';
import { MCPService } from '../src/mcp/mcp.service';

describe('MCP Controller (e2e)', () => {
  let app: INestApplication<App>;
  let mcpService: MCPService;

  beforeEach(async () => {
    const moduleFixture: TestingModule = await Test.createTestingModule({
      imports: [AppModule],
    }).compile();

    app = moduleFixture.createNestApplication();
    mcpService = moduleFixture.get<MCPService>(MCPService);
    await app.init();
  });

  afterEach(async () => {
    await app.close();
  });

  describe('GET /mcp/tools', () => {
    it('should return the tools schema', () => {
      return request(app.getHttpServer())
        .get('/mcp/tools')
        .expect(200)
        .expect((res) => {
          expect(Array.isArray(res.body)).toBe(true);
          expect(res.body.length).toBeGreaterThan(0);
          expect(res.body[0]).toHaveProperty('name');
          expect(res.body[0]).toHaveProperty('description');
        });
    });
  });

  describe('POST /mcp/execute', () => {
    it('should return error when no accessToken is provided', () => {
      return request(app.getHttpServer())
        .post('/mcp/execute')
        .send({
          tool: 'gmail_list_emails',
          args: { maxResults: 5 },
        })
        .expect(201)
        .expect((res) => {
          expect(res.body).toHaveProperty('error');
          expect(res.body.error).toBe('No authentication provided');
        });
    });

    it('should return error when tool does not exist', async () => {
      // Mock para evitar llamadas reales a Google
      jest.spyOn(mcpService, 'executeTool').mockRejectedValue(
        new Error('Tool no encontrado: invalid_tool')
      );

      return request(app.getHttpServer())
        .post('/mcp/execute')
        .send({
          tool: 'invalid_tool',
          args: {},
          accessToken: 'fake-access-token',
          refreshToken: 'fake-refresh-token',
        })
        .expect(500);
    });

    it('should execute gmail_list_emails with valid tokens', async () => {
      // Mock del resultado esperado
      const mockEmails = {
        emails: [
          {
            id: '123',
            from: 'test@example.com',
            subject: 'Test Email',
            date: 'Mon, 1 Jan 2024 12:00:00 +0000',
            snippet: 'This is a test email',
          },
        ],
        count: 1,
      };

      jest.spyOn(mcpService, 'executeTool').mockResolvedValue(mockEmails);

      return request(app.getHttpServer())
        .post('/mcp/execute')
        .send({
          tool: 'gmail_list_emails',
          args: { maxResults: 5 },
          accessToken: 'fake-access-token',
          refreshToken: 'fake-refresh-token',
        })
        .expect(201)
        .expect((res) => {
          expect(res.body).toHaveProperty('emails');
          expect(res.body).toHaveProperty('count');
          expect(Array.isArray(res.body.emails)).toBe(true);
        });
    });

    it('should execute calendar_today with valid tokens', async () => {
      // Mock del resultado esperado
      const mockEvents = {
        events: [
          {
            id: '456',
            summary: 'Test Meeting',
            start: '2024-01-01T10:00:00Z',
            end: '2024-01-01T11:00:00Z',
          },
        ],
        count: 1,
      };

      jest.spyOn(mcpService, 'executeTool').mockResolvedValue(mockEvents);

      return request(app.getHttpServer())
        .post('/mcp/execute')
        .send({
          tool: 'calendar_today',
          args: {},
          accessToken: 'fake-access-token',
          refreshToken: 'fake-refresh-token',
        })
        .expect(201)
        .expect((res) => {
          expect(res.body).toHaveProperty('events');
          expect(res.body).toHaveProperty('count');
          expect(Array.isArray(res.body.events)).toBe(true);
        });
    });

    it('should execute gmail_send_email with valid tokens', async () => {
      const mockResponse = {
        success: true,
        messageId: '789',
        message: 'Email enviado a test@example.com',
      };

      jest.spyOn(mcpService, 'executeTool').mockResolvedValue(mockResponse);

      return request(app.getHttpServer())
        .post('/mcp/execute')
        .send({
          tool: 'gmail_send_email',
          args: {
            to: 'test@example.com',
            subject: 'Test Subject',
            body: 'Test body content',
          },
          accessToken: 'fake-access-token',
          refreshToken: 'fake-refresh-token',
        })
        .expect(201)
        .expect((res) => {
          expect(res.body).toHaveProperty('success', true);
          expect(res.body).toHaveProperty('messageId');
          expect(res.body).toHaveProperty('message');
        });
    });

    it('should execute calendar_create_event with valid tokens', async () => {
      const mockResponse = {
        success: true,
        eventId: '999',
        message: 'Evento "Team Meeting" creado',
        link: 'https://calendar.google.com/event/999',
      };

      jest.spyOn(mcpService, 'executeTool').mockResolvedValue(mockResponse);

      return request(app.getHttpServer())
        .post('/mcp/execute')
        .send({
          tool: 'calendar_create_event',
          args: {
            summary: 'Team Meeting',
            startDateTime: '2024-01-15T10:00:00Z',
            endDateTime: '2024-01-15T11:00:00Z',
            attendees: ['colleague@example.com'],
          },
          accessToken: 'fake-access-token',
          refreshToken: 'fake-refresh-token',
        })
        .expect(201)
        .expect((res) => {
          expect(res.body).toHaveProperty('success', true);
          expect(res.body).toHaveProperty('eventId');
          expect(res.body).toHaveProperty('message');
          expect(res.body).toHaveProperty('link');
        });
    });
  });

  describe('GET /mcp/test/emails', () => {
    it('should return example for testing emails', () => {
      return request(app.getHttpServer())
        .get('/mcp/test/emails')
        .expect(200)
        .expect((res) => {
          expect(res.body).toHaveProperty('message');
          expect(res.body).toHaveProperty('example');
          expect(res.body.example).toHaveProperty('tool', 'gmail_list_emails');
        });
    });
  });

  describe('GET /mcp/test/calendar', () => {
    it('should return example for testing calendar', () => {
      return request(app.getHttpServer())
        .get('/mcp/test/calendar')
        .expect(200)
        .expect((res) => {
          expect(res.body).toHaveProperty('message');
          expect(res.body).toHaveProperty('example');
          expect(res.body.example).toHaveProperty('tool', 'calendar_today');
        });
    });
  });
});
