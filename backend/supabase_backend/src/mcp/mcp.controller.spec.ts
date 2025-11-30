import { Test, TestingModule } from '@nestjs/testing';
import { MCPController } from './mcp.controller';
import { MCPService } from './mcp.service';
import { OAuth2Client } from 'google-auth-library';

describe('MCPController', () => {
  let controller: MCPController;
  let service: MCPService;

  const mockMCPService = {
    getToolsSchema: jest.fn(),
    createClientForUser: jest.fn(),
    executeTool: jest.fn(),
  };

  beforeEach(async () => {
    const module: TestingModule = await Test.createTestingModule({
      controllers: [MCPController],
      providers: [
        {
          provide: MCPService,
          useValue: mockMCPService,
        },
      ],
    }).compile();

    controller = module.get<MCPController>(MCPController);
    service = module.get<MCPService>(MCPService);
  });

  afterEach(() => {
    jest.clearAllMocks();
  });

  it('should be defined', () => {
    expect(controller).toBeDefined();
  });

  describe('getTools', () => {
    it('should return tools schema', () => {
      const mockSchema = [
        {
          name: 'gmail_list_emails',
          description: 'Lista los emails',
          parameters: {},
        },
      ];

      mockMCPService.getToolsSchema.mockReturnValue(mockSchema);

      const result = controller.getTools();

      expect(result).toEqual(mockSchema);
      expect(service.getToolsSchema).toHaveBeenCalled();
    });
  });

  describe('executeTool', () => {
    it('should return error when no accessToken is provided', async () => {
      const body = {
        tool: 'gmail_list_emails',
        args: { maxResults: 5 },
      };
      const req = {};

      const result = await controller.executeTool(body, req);

      expect(result).toEqual({
        error: 'No authentication provided',
        message: 'Provide accessToken and refreshToken in body, or authenticate with JWT',
      });
      expect(service.createClientForUser).not.toHaveBeenCalled();
      expect(service.executeTool).not.toHaveBeenCalled();
    });

    it('should execute tool with tokens from body', async () => {
      const body = {
        tool: 'gmail_list_emails',
        args: { maxResults: 5 },
        accessToken: 'access-token-123',
        refreshToken: 'refresh-token-456',
      };
      const req = {};

      const mockOAuth2Client = {} as OAuth2Client;
      const mockResult = { emails: [], count: 0 };

      mockMCPService.createClientForUser.mockReturnValue(mockOAuth2Client);
      mockMCPService.executeTool.mockResolvedValue(mockResult);

      const result = await controller.executeTool(body, req);

      expect(service.createClientForUser).toHaveBeenCalledWith(
        'access-token-123',
        'refresh-token-456'
      );
      expect(service.executeTool).toHaveBeenCalledWith(
        'gmail_list_emails',
        { maxResults: 5 },
        mockOAuth2Client
      );
      expect(result).toEqual(mockResult);
    });

    it('should execute tool with tokens from req.user', async () => {
      const body = {
        tool: 'calendar_today',
        args: {},
      };
      const req = {
        user: {
          googleAccessToken: 'user-access-token',
          googleRefreshToken: 'user-refresh-token',
        },
      };

      const mockOAuth2Client = {} as OAuth2Client;
      const mockResult = { events: [], count: 0 };

      mockMCPService.createClientForUser.mockReturnValue(mockOAuth2Client);
      mockMCPService.executeTool.mockResolvedValue(mockResult);

      const result = await controller.executeTool(body, req);

      expect(service.createClientForUser).toHaveBeenCalledWith(
        'user-access-token',
        'user-refresh-token'
      );
      expect(service.executeTool).toHaveBeenCalledWith(
        'calendar_today',
        {},
        mockOAuth2Client
      );
      expect(result).toEqual(mockResult);
    });

    it('should prefer tokens from body over req.user', async () => {
      const body = {
        tool: 'gmail_send_email',
        args: {
          to: 'test@example.com',
          subject: 'Test',
          body: 'Test body',
        },
        accessToken: 'body-access-token',
        refreshToken: 'body-refresh-token',
      };
      const req = {
        user: {
          googleAccessToken: 'user-access-token',
          googleRefreshToken: 'user-refresh-token',
        },
      };

      const mockOAuth2Client = {} as OAuth2Client;
      const mockResult = { success: true, messageId: '123' };

      mockMCPService.createClientForUser.mockReturnValue(mockOAuth2Client);
      mockMCPService.executeTool.mockResolvedValue(mockResult);

      await controller.executeTool(body, req);

      expect(service.createClientForUser).toHaveBeenCalledWith(
        'body-access-token',
        'body-refresh-token'
      );
    });

    it('should handle executeTool errors', async () => {
      const body = {
        tool: 'invalid_tool',
        args: {},
        accessToken: 'access-token-123',
      };
      const req = {};

      const mockOAuth2Client = {} as OAuth2Client;
      const error = new Error('Tool no encontrado: invalid_tool');

      mockMCPService.createClientForUser.mockReturnValue(mockOAuth2Client);
      mockMCPService.executeTool.mockRejectedValue(error);

      await expect(controller.executeTool(body, req)).rejects.toThrow(error);
    });
  });

  describe('testEmails', () => {
    it('should return example for testing emails', async () => {
      const result = await controller.testEmails();

      expect(result).toHaveProperty('message');
      expect(result).toHaveProperty('example');
      expect(result.example).toHaveProperty('tool', 'gmail_list_emails');
      expect(result.example).toHaveProperty('args');
      expect(result.example).toHaveProperty('accessToken');
      expect(result.example).toHaveProperty('refreshToken');
    });
  });

  describe('testCalendar', () => {
    it('should return example for testing calendar', async () => {
      const result = await controller.testCalendar();

      expect(result).toHaveProperty('message');
      expect(result).toHaveProperty('example');
      expect(result.example).toHaveProperty('tool', 'calendar_today');
      expect(result.example).toHaveProperty('args');
      expect(result.example).toHaveProperty('accessToken');
      expect(result.example).toHaveProperty('refreshToken');
    });
  });
});
