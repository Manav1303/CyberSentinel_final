import { resolve } from "node:path";
import { pathToFileURL } from "node:url";

export function verifyApiOrigin(value, hosted) {
  if (hosted !== "true" && hosted !== "false") throw Error("Invalid REQUIRE_HOSTED_API flag.");
  let url;
  try {
    url = new URL(value);
  } catch {
    throw Error("Set VITE_API_BASE_URL to the API origin.");
  }
  const host = url.hostname.replace(/\.$/, "");
  const local = host === "localhost" || host.endsWith(".localhost") ||
    /^127\./.test(host) || ["0.0.0.0", "[::1]", "[::]"].includes(host);
  if (url.origin !== value || !["http:", "https:"].includes(url.protocol) ||
      url.port === "0" || url.hostname.includes("*") ||
      (hosted === "true" && (url.protocol !== "https:" || local))) {
    throw Error("Use an explicit API origin without credentials, path or trailing slash. Hosted builds require HTTPS.");
  }
}

if (process.argv[1] && import.meta.url === pathToFileURL(resolve(process.argv[1])).href) {
  verifyApiOrigin(process.env.VITE_API_BASE_URL, process.env.REQUIRE_HOSTED_API);
}
