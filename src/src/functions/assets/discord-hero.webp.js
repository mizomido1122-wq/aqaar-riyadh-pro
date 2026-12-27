import { proxyTo } from "../../cloudflare/proxy.js";

export async function onRequest({ request }) {
  try {
    return await proxyTo(
      "https://discord-ai-manager-6yyn00n7i-omarward2050-8936.vercel.app",
      request
    );
  } catch {
    return new Response("Image unavailable", { status: 502 });
  }
}
