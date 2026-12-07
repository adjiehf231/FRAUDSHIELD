import { createHmac, randomUUID } from 'node:crypto';
import { NextResponse } from 'next/server';

const DEFAULT_JWT_SECRET = 'local-g0b-p2-api-jwt-secret-min-32-chars';
const DEFAULT_JWT_ISSUER = 'fraudshield-local-auth';
const DEFAULT_JWT_AUDIENCE = 'authenticated';

function b64url(input: Buffer | string): string {
  const buf = typeof input === 'string' ? Buffer.from(input, 'utf8') : input;
  return buf.toString('base64').replace(/=/g, '').replace(/\+/g, '-').replace(/\//g, '_');
}

function mintLocalAnonymousJwt(secret: string): string {
  const now = Math.floor(Date.now() / 1000);
  const header = b64url(JSON.stringify({ alg: 'HS256', typ: 'JWT' }));
  const payload = b64url(
    JSON.stringify({
      sub: randomUUID(),
      iss: DEFAULT_JWT_ISSUER,
      aud: DEFAULT_JWT_AUDIENCE,
      iat: now,
      exp: now + 900,
      is_anonymous: true,
      role: 'authenticated',
    }),
  );
  const signingInput = `${header}.${payload}`;
  const sig = b64url(createHmac('sha256', secret).update(signingInput).digest());
  return `${signingInput}.${sig}`;
}

export async function POST(req: Request) {
  const runtimeMode = (process.env.FS_RUNTIME_MODE ?? '').toUpperCase();
  if (runtimeMode !== 'LOCAL') {
    return NextResponse.json(
      {
        code: 'FORBIDDEN',
        message: 'Local anonymous session minting is disabled unless FS_RUNTIME_MODE=LOCAL is explicitly set.',
      },
      { status: 403 },
    );
  }

  const secret = process.env.FS_API_JWT_SECRET;
  if (!secret) {
    return NextResponse.json(
      {
        code: 'CONFIG_ERROR',
        message: 'FS_API_JWT_SECRET must be explicitly configured for local session minting.',
      },
      { status: 500 },
    );
  }

  let scenarioId = 'g0b-default-v1';
  try {
    const body = await req.json();
    if (typeof body?.scenario_id === 'string' && body.scenario_id.trim()) {
      scenarioId = body.scenario_id.trim();
    }
  } catch {
    // default scenarioId
  }

  const apiOrigin = process.env.FS_API_ORIGIN || 'http://127.0.0.1:8000';
  const jwt = mintLocalAnonymousJwt(secret);

  try {
    const upstream = await fetch(`${apiOrigin}/api/v1/demo/sessions`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        Authorization: `Bearer ${jwt}`,
        'Idempotency-Key': randomUUID(),
      },
      body: JSON.stringify({ scenario_id: scenarioId }),
      cache: 'no-store',
    });
    const data = await upstream.json().catch(() => null);
    if (!upstream.ok) {
      return NextResponse.json(
        data || { code: 'SESSION_ERROR', message: `HTTP ${upstream.status}` },
        { status: upstream.status },
      );
    }
    return NextResponse.json({
      ...data,
      access_token: jwt,
    });
  } catch (err) {
    return NextResponse.json(
      {
        code: 'BACKEND_UNREACHABLE',
        message: err instanceof Error ? err.message : 'FastAPI backend not reachable',
      },
      { status: 502 },
    );
  }
}
