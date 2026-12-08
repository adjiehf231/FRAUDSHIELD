import { cookies } from 'next/headers';
import { NextResponse } from 'next/server';

async function proxyToBackend(req: Request, context: { params: Promise<{ path: string[] }> }) {
  const { path } = await context.params;
  const apiOrigin = process.env.FS_API_ORIGIN || 'http://127.0.0.1:8000';
  const url = new URL(req.url);
  const targetUrl = `${apiOrigin}/${path.join('/')}${url.search}`;

  const cookieStore = await cookies();
  const cookieJwt = cookieStore.get('fs_session_jwt')?.value;
  const cookieScope = cookieStore.get('fs_session_scope')?.value;

  const headers = new Headers();
  const contentType = req.headers.get('content-type');
  if (contentType) headers.set('content-type', contentType);
  const idem = req.headers.get('idempotency-key');
  if (idem) headers.set('idempotency-key', idem);

  const clientAuth = req.headers.get('authorization');
  if (clientAuth && !clientAuth.includes('BFF_COOKIE_SESSION')) {
    headers.set('authorization', clientAuth);
  } else if (cookieJwt) {
    headers.set('authorization', `Bearer ${cookieJwt}`);
  }

  const clientScope = req.headers.get('x-scope-id');
  if (clientScope) {
    headers.set('x-scope-id', clientScope);
  } else if (cookieScope) {
    headers.set('x-scope-id', cookieScope);
  }

  const init: RequestInit = {
    method: req.method,
    headers,
    cache: 'no-store',
  };
  if (!['GET', 'HEAD'].includes(req.method)) {
    init.body = await req.arrayBuffer();
  }

  try {
    const upstream = await fetch(targetUrl, init);
    const body = await upstream.arrayBuffer();
    const resHeaders = new Headers();
    const resType = upstream.headers.get('content-type');
    if (resType) resHeaders.set('content-type', resType);
    return new NextResponse(body, { status: upstream.status, headers: resHeaders });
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

export const GET = proxyToBackend;
export const POST = proxyToBackend;
export const PUT = proxyToBackend;
export const PATCH = proxyToBackend;
export const DELETE = proxyToBackend;
