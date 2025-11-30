import { Injectable, UnauthorizedException } from '@nestjs/common';
import { createClient } from '@supabase/supabase-js';
import { PrismaService } from '../prisma/prisma.service';
import { UserService } from '../modules/user/user.service';
import { timezone } from 'src/common/helpers';

@Injectable()
export class AuthService {
  private supabase: any;

  constructor(private prisma: PrismaService) {
    this.supabase = createClient(
      process.env.SUPABASE_URL!,
      process.env.SUPABASE_SERVICE_ROLE_KEY!,
    );
  }

  getGoogleLoginUrl() {
    const baseUrl = `${process.env.SUPABASE_URL}/auth/v1/authorize`;
    const provider = 'google';
    const redirectTo = process.env.GOOGLE_REDIRECT_URL 
      ?? 'http://localhost:3000/callback';
    const url = `${baseUrl}?provider=${provider}&redirect_to=${encodeURIComponent(
      redirectTo,
    )}`;
    return { url };
  }

  async validateToken(token: string) {
    if (!token)
      throw new UnauthorizedException('Token no enviado');
    const { data, error } = await this.supabase.auth.getUser(token);
    if (error || !data.user)
      throw new UnauthorizedException('Token inválido');
    const supaUser = data.user;
    const user = await this.syncUser(supaUser);
    return user;
  }

  private async syncUser(supaUser: any) {
    return this.prisma.user.upsert({
      where: { id: supaUser.id },
      update: {
        email: supaUser.email,
        name: supaUser.user_metadata.full_name,
        avatar_url: supaUser.user_metadata.avatar_url,
        provider: supaUser.app_metadata.provider,
        updated_at: timezone(),
      },
      create: {
        id: supaUser.id,
        email: supaUser.email,
        name: supaUser.user_metadata.full_name,
        avatar_url: supaUser.user_metadata.avatar_url,
        provider: supaUser.app_metadata.provider,
        created_at: timezone(),
        updated_at: timezone(),
      },
    });
  }
}
