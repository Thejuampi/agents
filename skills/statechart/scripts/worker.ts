import { Buffer } from "node:buffer";
import fs from "node:fs";
import path from "node:path";
import { pathToFileURL } from "node:url";
import { inspect } from "node:util";
import { checkView } from "./frontends/view.ts";
import { compile } from "./pipeline.ts";
import { check, messageOf } from "./run.ts";

// Keep the old invocation working for callers already in flight.
const args = process.argv.slice(2);
const [stage, specFile, configFile, viewFile] = args[0] === "tla" ? args.slice(1) : args;

try {
  if (!specFile?.endsWith(".tla")) throw new Error("Give one SPEC.tla.");
  const draft = path.join(stage, "draft");
  const view = checkView(
    viewFile ? await import(pathToFileURL(path.resolve(viewFile)).href) : {},
    inspect,
  );
  const compiled = compile(await check(specFile, configFile), view);
  const exit = compiled.exit;
  fs.mkdirSync(draft);
  for (const [name, parts] of compiled.files) {
    const fd = fs.openSync(path.join(draft, name), "wx");
    try {
      for (const part of parts)
        fs.writeSync(fd, typeof part === "string" ? Buffer.from(part) : part);
      fs.writeSync(fd, "\n");
    } finally {
      fs.closeSync(fd);
    }
  }

  fs.renameSync(draft, path.join(stage, "done"));
  process.exit(exit);
} catch (error) {
  console.error(messageOf(error));
  process.exit(2);
}
