// bz 壁纸站计数后端：记录每张壁纸的浏览/下载次数（只存日期+类型+次数，无用户信息）
// 路由 bz.aabbbcc.cc.cd/api/* → 本 Worker；存储为 D1 表 hits(date, type, n)
const CORS = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
  "Access-Control-Allow-Headers": "Content-Type",
  "Access-Control-Max-Age": "86400",
};
function json(obj, status) {
  return new Response(JSON.stringify(obj), {
    status: status || 200,
    headers: { "Content-Type": "application/json", "Cache-Control": "no-store", ...CORS },
  });
}

export default {
  async fetch(request, env) {
    if (request.method === "OPTIONS") {
      return new Response(null, { status: 204, headers: CORS });
    }
    const url = new URL(request.url);
    if (url.pathname === "/api/hit" && request.method === "POST") {
      let body;
      try { body = await request.json(); } catch (e) { return json({ ok: false }, 400); }
      const date = String((body && body.date) || "");
      const type = body && body.type;
      if (!/^\d{4}-\d{2}-\d{2}$/.test(date) || (type !== "view" && type !== "dl")) {
        return json({ ok: false }, 400);
      }
      await env.DB.prepare(
        "INSERT INTO hits(date, type, n) VALUES(?1, ?2, 1) " +
        "ON CONFLICT(date, type) DO UPDATE SET n = n + 1"
      ).bind(date, type).run();
      return json({ ok: true });
    }
    if (url.pathname === "/api/stats" && request.method === "GET") {
      const totals = { view: 0, dl: 0 };
      const t = await env.DB.prepare(
        "SELECT type, COALESCE(SUM(n), 0) AS s FROM hits GROUP BY type").all();
      for (const r of t.results || []) totals[r.type] = r.s;
      const top = async (type) => {
        const r = await env.DB.prepare(
          "SELECT date, n FROM hits WHERE type = ?1 ORDER BY n DESC, date DESC LIMIT 10"
        ).bind(type).all();
        return (r.results || []).map((x) => [x.date, x.n]);
      };
      return json({ totals: totals, topView: await top("view"), topDl: await top("dl") });
    }
    return json({ ok: false }, 404);
  },
};
