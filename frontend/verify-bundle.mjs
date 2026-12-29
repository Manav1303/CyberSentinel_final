import { readdirSync, readFileSync, lstatSync } from "node:fs";
import { join, resolve } from "node:path";
import { pathToFileURL } from "node:url";

// The current dashboard ships only the HTML entry point and its Vite assets.
// Review any new public files before extending the allowed formats.
export function verifyBundle(root) {
  const entries = readdirSync(root, { withFileTypes: true });
  if (entries.length !== 2 || !entries.some(e => e.name === "index.html" && e.isFile()) ||
      !entries.some(e => e.name === "assets" && e.isDirectory())) {
    throw new Error("Unexpected bundle contents or missing entry point.");
  }
  const assets = new Set();
  for (const file of readdirSync(join(root, "assets"), { withFileTypes: true })) {
    if (!file.isFile() || !/^[\w.-]+-[\w-]{8,}\.(js|css)$/.test(file.name) ||
        !lstatSync(join(root, "assets", file.name)).size) {
      throw new Error("Unexpected or empty asset in the production build.");
    }
    assets.add("/assets/" + file.name);
  }
  const html = readFileSync(join(root, "index.html"), "utf8");
  const refs = [...html.matchAll(/\b(?:src|href)="(\/assets\/[^"]+)"/g)].map(match => match[1]);
  if (!html.includes('id="root"') || !refs.some(path => path.endsWith(".js")) ||
      !refs.some(path => path.endsWith(".css")) || refs.some(path => !assets.has(path))) {
    throw new Error("Dashboard entry point or referenced assets are missing.");
  }
  if (new Set(refs).size !== assets.size) {
    throw new Error("Unexpected unreferenced asset in the production build.");
  }
  return assets.size;
}

if (process.argv[1] && import.meta.url === pathToFileURL(resolve(process.argv[1])).href) {
  const count = verifyBundle(process.argv[2] ?? "dist");
  console.log("Verified dashboard entry point and", count, "production assets.");
}
