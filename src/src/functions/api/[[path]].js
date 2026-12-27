import { proxyTo } from "../../cloudflare/proxy.js";

const ROUTES = [
  {
    prefix: "/api/interactions",
    origin: "https://discord-ai-manager-ar.vercel.app"
  },
  {
    prefix: "/api/register-now",
    origin: "https://discord-ai-manager-ar.vercel.app"
  },
  {
    prefix: "/api/discord-auth",
    origin: "https://discord-ai-manager-6yyn00n7i-omarward2050-8936.vercel.app"
  },
  {
    prefix: "/api/admin-access",
    origin: "https://discord-ai-manager-6yyn00n7i-omarward2050-8936.vercel.app"
  },
  {
    prefix: "/api/bot-guilds",
    origin: "https://discord-ai-manager-6yyn00n7i-omarward2050-8936.vercel.app"
  },
  {
    prefix: "/api/studio",
    origin: "https://discord-ai-manager-6yyn00n7i-omarward2050-8936.vercel.app"
  },
  {
    prefix: "/api/health",
    origin: "https://discord-ai-manager-qjj6uqoot-omarward2050-8936.vercel.app"
  },
  {
    prefix: "/api/control",
    origin: "https://discord-ai-manager-qjj6uqoot-omarward2050-8936.vercel.app"
  },
  {
    prefix: "/api/image-generation",
    origin: "https://discord-ai-manager-qjj6uqoot-omarward2050-8936.vercel.app"
  },
  {
    prefix: "/api/bot-servers",
    origin: "https://discord-ai-manager-qjj6uqoot-omarward2050-8936.vercel.app"
  }
];

export async function onRequest({ request }) {
  const { pathname } = new URL(request.url);
  const route = ROUTES.find(({ prefix }) =>
    pathname === prefix || pathname.startsWith(prefix + "/")
  );

  if (!route) {
    return Response.json(
      { ok: false, error: "مسار API غير معروف على Cloudflare." },
      { status: 404 }
    );
  }

  try {
    return await proxyTo(route.origin, request);
  } catch (error) {
    console.error("Cloudflare API proxy error:", error);
    return Response.json(
      { ok: false, error: "تعذر الاتصال بخدمة API الخلفية." },
      { status: 502 }
    );
  }
}
