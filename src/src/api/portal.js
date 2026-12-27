export const config = { runtime: 'edge' };

export default async function handler(request) {
  const target = new URL('/admin.html', request.url);
  return Response.redirect(target, 307);
}
