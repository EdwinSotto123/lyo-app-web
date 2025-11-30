import { Test, TestingModule } from '@nestjs/testing';
import { ConfigService } from '@nestjs/config';
import { MCPService } from './mcp.service';
import { OAuth2Client } from 'google-auth-library';

describe('MCPService', () => {
  let service: MCPService;
  let mockOAuth2Client: jest.Mocked<OAuth2Client>;

  const mockConfigService = {
    get: jest.fn((key: string) => {
      const config = {
        GOOGLE_CLIENT_ID: 'mock-client-id',
        GOOGLE_CLIENT_SECRET: 'mock-client-secret',
        GOOGLE_REDIRECT_URI: 'http://localhost:3000/auth/callback',
      };
      return config[key];
    }),
  };

  beforeEach(async () => {
    const module: TestingModule = await Test.createTestingModule({
      providers: [
        MCPService,
        {
          provide: ConfigService,
          useValue: mockConfigService,
        },
      ],
    }).compile();

    service = module.get<MCPService>(MCPService);
    mockOAuth2Client = {
      setCredentials: jest.fn(),
    } as any;
  });

  it('should be defined', () => {
    expect(service).toBeDefined();
  });

  describe('createClientForUser', () => {
    it('should create OAuth2Client with provided tokens', () => {
      const accessToken = 'test-access-token';
      const refreshToken = 'test-refresh-token';

      const client = service.createClientForUser(accessToken, refreshToken);

      expect(client).toBeDefined();
      expect(client).toBeInstanceOf(OAuth2Client);
    });

    it('should create OAuth2Client with only access token', () => {
      const accessToken = 'test-access-token';

      const client = service.createClientForUser(accessToken);

      expect(client).toBeDefined();
      expect(client).toBeInstanceOf(OAuth2Client);
    });
  });

  describe('executeTool', () => {
    it('should throw error for unknown tool', async () => {
      await expect(
        service.executeTool('unknown_tool', {}, mockOAuth2Client)
      ).rejects.toThrow('Tool no encontrado: unknown_tool');
    });

    it('should execute gmail_list_emails', async () => {
      const mockListEmails = jest.fn().mockResolvedValue({
        emails: [],
        count: 0,
      });
      service.listEmails = mockListEmails;

      await service.executeTool('gmail_list_emails', { maxResults: 10 }, mockOAuth2Client);

      expect(mockListEmails).toHaveBeenCalledWith(
        { maxResults: 10 },
        mockOAuth2Client
      );
    });

    it('should execute gmail_get_email', async () => {
      const mockGetEmail = jest.fn().mockResolvedValue({
        id: '123',
        from: 'test@example.com',
        subject: 'Test',
      });
      service.getEmail = mockGetEmail;

      await service.executeTool('gmail_get_email', { emailId: '123' }, mockOAuth2Client);

      expect(mockGetEmail).toHaveBeenCalledWith(
        { emailId: '123' },
        mockOAuth2Client
      );
    });

    it('should execute gmail_send_email', async () => {
      const mockSendEmail = jest.fn().mockResolvedValue({
        success: true,
        messageId: '456',
      });
      service.sendEmail = mockSendEmail;

      const args = {
        to: 'recipient@example.com',
        subject: 'Test Subject',
        body: 'Test Body',
      };

      await service.executeTool('gmail_send_email', args, mockOAuth2Client);

      expect(mockSendEmail).toHaveBeenCalledWith(args, mockOAuth2Client);
    });

    it('should execute gmail_search_emails', async () => {
      const mockSearchEmails = jest.fn().mockResolvedValue({
        emails: [],
        count: 0,
      });
      service.searchEmails = mockSearchEmails;

      await service.executeTool('gmail_search_emails', { query: 'test' }, mockOAuth2Client);

      expect(mockSearchEmails).toHaveBeenCalledWith(
        { query: 'test' },
        mockOAuth2Client
      );
    });

    it('should execute calendar_today', async () => {
      const mockGetTodayEvents = jest.fn().mockResolvedValue({
        events: [],
        count: 0,
      });
      service.getTodayEvents = mockGetTodayEvents;

      await service.executeTool('calendar_today', {}, mockOAuth2Client);

      expect(mockGetTodayEvents).toHaveBeenCalledWith(mockOAuth2Client);
    });

    it('should execute calendar_list_events', async () => {
      const mockListEvents = jest.fn().mockResolvedValue({
        events: [],
        count: 0,
      });
      service.listEvents = mockListEvents;

      const args = {
        timeMin: '2024-01-01T00:00:00Z',
        timeMax: '2024-01-31T23:59:59Z',
      };

      await service.executeTool('calendar_list_events', args, mockOAuth2Client);

      expect(mockListEvents).toHaveBeenCalledWith(args, mockOAuth2Client);
    });

    it('should execute calendar_create_event', async () => {
      const mockCreateEvent = jest.fn().mockResolvedValue({
        success: true,
        eventId: '789',
      });
      service.createEvent = mockCreateEvent;

      const args = {
        summary: 'Test Event',
        startDateTime: '2024-01-15T10:00:00Z',
        endDateTime: '2024-01-15T11:00:00Z',
      };

      await service.executeTool('calendar_create_event', args, mockOAuth2Client);

      expect(mockCreateEvent).toHaveBeenCalledWith(args, mockOAuth2Client);
    });
  });

  describe('getToolsSchema', () => {
    it('should return an array of tool schemas', () => {
      const schema = service.getToolsSchema();

      expect(Array.isArray(schema)).toBe(true);
      expect(schema.length).toBeGreaterThan(0);

      schema.forEach(tool => {
        expect(tool).toHaveProperty('name');
        expect(tool).toHaveProperty('description');
        expect(tool).toHaveProperty('parameters');
      });
    });

    it('should include all expected tools', () => {
      const schema = service.getToolsSchema();
      const toolNames = schema.map(tool => tool.name);

      expect(toolNames).toContain('gmail_list_emails');
      expect(toolNames).toContain('gmail_get_email');
      expect(toolNames).toContain('gmail_send_email');
      expect(toolNames).toContain('calendar_today');
      expect(toolNames).toContain('calendar_list_events');
      expect(toolNames).toContain('calendar_create_event');
    });
  });
});
