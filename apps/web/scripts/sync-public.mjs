import { cpSync, existsSync, rmSync } from "node:fs";
import { resolve } from "node:path";

const root = resolve(import.meta.dirname, "..");
const outDir = resolve(root, "out");
const publicDir = resolve(root, "public");

if (!existsSync(outDir)) {
  throw new Error("Missing Next.js static export directory: apps/web/out");
}

rmSync(publicDir, { recursive: true, force: true });
cpSync(outDir, publicDir, { recursive: true });
console.log("Synced apps/web/out -> apps/web/public");
