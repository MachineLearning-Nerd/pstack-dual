import { Buffer } from "node:buffer";
import fs from "node:fs";
import path from "node:path";
import { pathToFileURL } from "node:url";
import { inspect } from "node:util";
import { checkView } from "./frontends/view.ts";
import { checkLeanView } from "./lean/frontends/view.ts";
import { shortName } from "./lean/ir.ts";
import { compileLean } from "./lean/pipeline.ts";
import { extractFacts } from "./lean/run.ts";
import { compile } from "./pipeline.ts";
import { check, messageOf } from "./run.ts";

const [mode, stage, ...rest] = process.argv.slice(2);

try {
  const draft = path.join(stage, "draft");
  let exit: number;

  if (mode === "lean") {
    const [leanFile, theorem, tacticsFlag, viewFile] = rest;
    const view = checkLeanView(
      viewFile ? await import(pathToFileURL(path.resolve(viewFile)).href) : {},
      inspect,
    );
    const replay = Boolean(process.env.STATECHART_LEAN_REPLAY);
    const facts = await extractFacts({ file: leanFile, theorem });
    // Include provenance on each human-readable artifact, even when a view supplies titles.
    const replayTitle = (title: string) => "Replay (not fresh verification): " + title;
    const displayView = replay ? {
      ...view,
      title: {
        lemmas: replayTitle(view.title?.lemmas ?? `${shortName(facts.target)} - lemmas`),
        proof: replayTitle(view.title?.proof ?? `${shortName(facts.target)} - proof`),
      },
    } : view;
    const compiled = compileLean(facts, { view: displayView, tactics: tacticsFlag === "1" });
    if (replay) {
      compiled.files.set("report.md", "> **Replay of saved facts, not fresh verification.** Lean was not run.\n\n" + compiled.report);
    }
    exit = compiled.exit;
    fs.mkdirSync(draft);
    for (const [name, content] of compiled.files) {
      const fd = fs.openSync(path.join(draft, name), "wx");
      try {
        fs.writeSync(fd, Buffer.from(content));
        fs.writeSync(fd, "\n");
      } finally {
        fs.closeSync(fd);
      }
    }
  } else {
    const [specFile, configFile, viewFile] = rest;
    const view = checkView(
      viewFile ? await import(pathToFileURL(path.resolve(viewFile)).href) : {},
      inspect,
    );
    const compiled = compile(await check(specFile, configFile), view);
    exit = compiled.exit;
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
  }

  fs.renameSync(draft, path.join(stage, "done"));
  process.exit(exit);
} catch (error) {
  console.error(messageOf(error));
  process.exit(2);
}
