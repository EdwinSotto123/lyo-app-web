import { Module } from '@nestjs/common';
import { AppController } from './app.controller';
import { AppService } from './app.service';
import { PrismaModule } from './prisma/prisma.module';
import { AuthModule } from './auth/auth.module';
import { UserModule } from './modules/user/user.module';
import { MCPModule } from './mcp/mcp.module';

@Module({
  imports: [PrismaModule, AuthModule, UserModule, MCPModule],
  controllers: [AppController],
  providers: [AppService],
})
export class AppModule { }
