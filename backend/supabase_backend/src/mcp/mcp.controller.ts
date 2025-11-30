// src/mcp/mcp.controller.ts
import { Controller, Get, Post, Body, Req } from '@nestjs/common';
import { MCPService } from './mcp.service';
// TODO: Descomentar cuando se implemente el sistema de autenticación
// import { JwtAuthGuard } from '../auth/jwt-auth.guard';
// @UseGuards(JwtAuthGuard)

@Controller('mcp')
export class MCPController {
    constructor(private mcpService: MCPService) { }

    @Get('tools')
    getTools() {
        return this.mcpService.getToolsSchema();
    }

    @Post('execute')
    async executeTool(
        @Body() body: { tool: string; args: any; accessToken?: string; refreshToken?: string },
        @Req() req: any,
    ) {
        // Permitir tokens desde el body para pruebas, o desde req.user si está autenticado
        const accessToken = body.accessToken || req.user?.googleAccessToken;
        const refreshToken = body.refreshToken || req.user?.googleRefreshToken;

        if (!accessToken) {
            return {
                error: 'No authentication provided',
                message: 'Provide accessToken and refreshToken in body, or authenticate with JWT',
            };
        }

        const userAuth = this.mcpService.createClientForUser(accessToken, refreshToken);
        return this.mcpService.executeTool(body.tool, body.args, userAuth);
    }

    // Endpoints de prueba directos
    @Get('test/emails')
    async testEmails() {
        return {
            message: 'Para probar emails, usa POST /mcp/execute con accessToken y refreshToken',
            example: {
                tool: 'gmail_list_emails',
                args: { maxResults: 5 },
                accessToken: 'your-google-access-token',
                refreshToken: 'your-google-refresh-token'
            }
        };
    }

    @Get('test/calendar')
    async testCalendar() {
        return {
            message: 'Para probar calendar, usa POST /mcp/execute con accessToken y refreshToken',
            example: {
                tool: 'calendar_today',
                args: {},
                accessToken: 'your-google-access-token',
                refreshToken: 'your-google-refresh-token'
            }
        };
    }
}