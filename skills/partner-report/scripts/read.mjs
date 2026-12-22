// Personal read-only API. No arbitrary URL, token argument, redirects or credential logging.
export async function readAccount(path, token, request = fetch) {
  if (!/^(offers|links|stats|summary|conversions)(\?[^#\s]*)?$/.test(path)) throw new Error("Нужны offers, links, stats, summary или conversions");
  if (!/^pcpa_[A-Za-z0-9]{32}$/.test(token ?? "")) throw new Error("Проверь секрет PLAAN_PARTNER_TOKEN");
  const response = await request("https://go.plaan.ai/cpa/api/me/" + path, {
    headers: { Authorization: "Bearer " + token },
    redirect: "error",
    signal: AbortSignal.timeout(12000),
  });
  if (!response.ok) {
    const wait = response.headers.get("retry-after");
    throw new Error("HTTP " + response.status + (wait ? " · Retry-After " + wait : ""));
  }
  return response.json();
}

if (process.argv[1] && import.meta.url === (await import("node:url")).pathToFileURL(process.argv[1]).href) {
  try {
    const data = await readAccount(process.argv[2] ?? "offers", process.env.PLAAN_PARTNER_TOKEN);
    console.log(JSON.stringify(data, null, 2));
  } catch (error) {
    console.error(error.message);
    process.exitCode = 1;
  }
}
