import { Controller, Get, Req, UseGuards } from '@nestjs/common';
import { SupabaseGuard } from './guards';
import { AuthService } from './auth.service';

@Controller('auth')
export class AuthController {
  constructor(private readonly authService: AuthService) {}

  @UseGuards(SupabaseGuard)
  @Get('me')
  me(@Req() req) {
    return req.user;
  }

  @UseGuards(SupabaseGuard)
  @Get('logout')
  logout() {
    return { message: 'Logout handled by frontend (token deleted)' };
  }

  @Get('login/google')
  getGoogleLoginUrl() {
    return this.authService.getGoogleLoginUrl();
  }
}
