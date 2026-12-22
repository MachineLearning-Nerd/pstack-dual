"""Portable statechart contracts. No Lean, Lake, upstream script, or network is used."""
from pathlib import Path
import os
import shutil
import subprocess
import tempfile
import unittest

SKILL = Path(__file__).resolve().parents[1] / 'overrides/statechart'
RUNNER = (SKILL / 'scripts/lean/run.ts').read_text(encoding='utf-8')


class StatechartPortabilityTest(unittest.TestCase):
    def test_no_tool_manager_or_custom_extractor(self):
        resolver = RUNNER.split('async function resolveToolchain(', 1)[1].split('function isStrictDescendant', 1)[0]
        self.assertIn('!path.isAbsolute(configured)', resolver)
        self.assertIn('localBinary("lean")', resolver)
        self.assertIn('localBinary("lake")', resolver)
        self.assertIn('await verifyLeanVersion', resolver)
        for unwanted in ['runChild(', 'miseLeanTool', 'process.execPath']:
            self.assertNotIn(unwanted, resolver)
        self.assertNotIn('file: process.execPath', RUNNER)
        for name in ['extractFactsBatch', 'extractFacts']:
            fn = RUNNER.split('export async function ' + name + '(', 1)[1]
            self.assertIn('rejectCustomExtractor();', fn.split('const ', 1)[0])

    def test_guard_order_and_replay(self):
        batch = RUNNER.split('export async function extractFactsBatch(', 1)[1]
        self.assertLess(batch.index('requireScratch(pkg, absFile);'), batch.index('await resolveToolchain('))
        self.assertLess(batch.index('requireScratch(pkg, absFile);'), batch.index('await runChild('))
        single = RUNNER.split('export async function extractFacts(', 1)[1]
        self.assertLess(single.index('return facts;'), single.index('await extractFactsBatch('))
        self.assertIn('not fresh verification', (SKILL / 'SKILL.md').read_text(encoding='utf-8'))

    @unittest.skipUnless(shutil.which('node'), 'Node is optional')
    def test_real_scratch_confinement(self):
        # Evaluate only our small path guard (not unreviewed upstream code or any child tool).
        helper = RUNNER.split('function isStrictDescendant(', 1)[1].split('function rejectCustomExtractor', 1)[0]
        # The two functions use three simple TypeScript annotations and no other TS syntax.
        helper = ('function isStrictDescendant(' + helper).replace(': string', '').replace(': boolean', '').replace(': PackageRoot', '').replace(': void', '')
        code = """
import assert from 'node:assert/strict';
import path from 'node:path';
import fs from 'node:fs';
""" + helper + """
const [root, file, outside] = process.argv.slice(1);
const pkg = { dir: root, hasLakefile: true };
delete process.env.PSTACK_LEAN_SCRATCH_ROOT;
assert.throws(() => requireScratch(pkg, file));
process.env.PSTACK_LEAN_SCRATCH_ROOT = '.';
assert.throws(() => requireScratch(pkg, file));
process.env.PSTACK_LEAN_SCRATCH_ROOT = path.parse(root).root;
assert.throws(() => requireScratch({dir:root, hasLakefile:false}, file));
process.env.PSTACK_LEAN_SCRATCH_ROOT = root;
assert.doesNotThrow(() => requireScratch(pkg, file));
assert.throws(() => requireScratch({dir:path.dirname(root), hasLakefile:true}, file));
assert.throws(() => requireScratch(pkg, outside));
if (fs.existsSync(path.join(root, 'linked.lean'))) {
  assert.throws(() => requireScratch(pkg, path.join(root, 'linked.lean')));
}
"""
        with tempfile.TemporaryDirectory() as raw:
            base = Path(raw)
            root = base / 'copy'
            root.mkdir()
            file = root / 'sample.lean'
            file.touch()
            outside = base / 'outside.lean'
            outside.touch()
            if os.name != 'nt':
                (root / 'linked.lean').symlink_to(outside)
            subprocess.run([shutil.which('node'), '--input-type=module', '-e', code,
                            str(root), str(file), str(outside)], check=True, timeout=8,
                           capture_output=True, text=True)
