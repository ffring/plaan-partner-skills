import test from "node:test";
import assert from "node:assert/strict";
import { readAccount } from "./read.mjs";

const fake = "pcpa_" + "A".repeat(32);
test("read only the requested personal endpoint without following redirects", async () => {
  const data = await readAccount("offers?product=iskra", fake, async (url, options) => {
    assert.equal(url, "https://go.plaan.ai/cpa/api/me/offers?product=iskra");
    assert.equal(options.redirect, "error");
    assert.equal(options.headers.Authorization, "Bearer " + fake);
    return Response.json({ ok: true, offers: [] });
  });
  assert.deepEqual(data, {ok:true, offers:[]});
});
test("wrong destinations and invalid keys never make requests", async () => {
  let calls = 0;
  const request = async () => { calls++; return Response.json({}); };
  for (const path of ["../admin/offers", "https://example.org", "offers/../summary", "admin", "//example.org"]) {
    await assert.rejects(readAccount(path, fake, request));
  }
  await assert.rejects(readAccount("offers", "bad", request));
  assert.equal(calls,0);
});
test("reports rate limits without exposing response data", async () => {
  await assert.rejects(readAccount("stats", fake, async () => new Response("sensitive", {status:429,headers:{"Retry-After":"12"}})), {message:"HTTP 429 · Retry-After 12"});
});
