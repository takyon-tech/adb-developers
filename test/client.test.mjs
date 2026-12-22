import assert from "node:assert/strict";
import { test } from "node:test";
import { Workspace } from "../javascript/client.mjs";

test("service session, query, page, cancel and evidence", async t => {
  const replies = [{session_id:"reader one"}, {query_id:"q1"}, {rows:[]}, {cancelled:true},
                   {valid:true}, {ok:true}, {manifest_id:"m1"}, {manifest_id:"m1"}, {registered:false}];
  const paths = [];
  t.mock.method(globalThis, "fetch", async (url, options) => {
    assert.equal(options.redirect, "error");
    assert.equal(options.headers.Authorization, "Bearer fixture");
    paths.push(new URL(url).pathname);
    return {ok:true, json:async () => replies.shift()};
  });
  const client = new Workspace("https://workspace.example", "fixture");
  assert.throws(() => client.execute("SELECT 1"));
  await client.bind();
  const page = await client.execute("SELECT month FROM sales");
  await client.page(page.query_id, 3);
  await client.cancel(page.query_id);
  assert.equal(paths[1], "/v1/sessions/reader%20one/queries");
  assert.equal(paths[3], paths[1] + "/q1/cancel");
  await client.validate({});
  await client.explain({});
  const run = await client.run({});
  assert.equal((await client.manifest(run.manifest_id)).manifest_id, "m1");
  await assert.rejects(client.run({}), /Evidence unavailable/);
  assert.equal(replies.length, 0);
});
