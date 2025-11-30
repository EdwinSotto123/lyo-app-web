// src/mcp/mcp.module.ts
import { Module } from '@nestjs/common';
import { ConfigModule } from '@nestjs/config';
import { MCPService } from './mcp.service';
import { MCPController } from './mcp.controller';

@Module({
  imports: [ConfigModule],
  providers: [MCPService],
  controllers: [MCPController],
  exports: [MCPService],
})
export class MCPModule {}