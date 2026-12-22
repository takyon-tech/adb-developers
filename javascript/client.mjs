/** A server-side client for key-authenticated workspace operations. */
export class Workspace {
  #url;
  #key;
  #session;
  constructor(baseUrl, apiKey) {
    const url = new URL(baseUrl);
    if (url.protocol !== "https:" || url.username || url.password || url.search || url.hash || !apiKey) {
      throw new Error("Expected an HTTPS workspace URL and API key");
    }
    this.#url = url.href.replace(/\/+$/, "");
    this.#key = apiKey;
  }
  async #request(path, body) {
    const response = await fetch(this.#url + path, {
      method: body === undefined ? "GET" : "POST",
      headers: {Authorization: "Bearer " + this.#key, Accept: "application/json",
        ...(body === undefined ? {} : {"Content-Type": "application/json"})},
      body: JSON.stringify(body), redirect: "error", signal: AbortSignal.timeout(120000)
    });
    if (!response.ok) throw new Error("Workspace HTTP " + response.status);
    return response.json();
  }
  async bind() {
    this.#session = undefined;
    const session = await this.#request("/v1/sessions", {});
    this.#session = segment(session.session_id);
    return session;
  }
  #queries() {
    if (!this.#session) throw new Error("Call bind() first");
    return "/v1/sessions/" + this.#session + "/queries";
  }
  execute(sql, params = [], limit = 100) {
    return this.#request(this.#queries(), {sql, params, limit});
  }
  page(id, offset, limit = 100) {
    const qs = new URLSearchParams({offset: String(offset), limit: String(limit)});
    return this.#request(this.#queries() + "/" + segment(id) + "?" + qs);
  }
  cancel(id) {
    return this.#request(this.#queries() + "/" + segment(id) + "/cancel", {});
  }
  validate(plan) { return this.#request("/v1/context/validate", {plan}); }
  explain(plan) { return this.#request("/v1/context/explain", {plan}); }
  async run(plan) {
    const result = await this.#request("/v1/context/run", {plan});
    if (result.registered === false || !result.manifest_id) {
      throw new Error("Check run status before retrying. Evidence unavailable.");
    }
    return result;
  }
  manifest(id) { return this.#request("/v1/context/manifests/" + segment(id)); }
}

function segment(value) {
  if (typeof value !== "string" || !value.trim() || [".", ".."].includes(value)) {
    throw new Error("Missing or invalid identifier");
  }
  return encodeURIComponent(value);
}
