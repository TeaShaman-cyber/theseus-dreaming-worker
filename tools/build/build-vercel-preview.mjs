import { mkdir, rm, writeFile } from 'node:fs/promises';
import { createRequire } from 'node:module';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const require = createRequire(import.meta.url);
const root = fileURLToPath(new URL('../../', import.meta.url));

export async function buildVercelPreview(outputDirectory = resolve(root, '.vercel/output')) {
  const { build } = require('esbuild');
  const bundle = await build({
    absWorkingDir: root,
    entryPoints: ['api/pilot.ts'],
    outfile: 'index.cjs',
    bundle: true,
    platform: 'node',
    target: 'node22',
    format: 'cjs',
    external: ['pg-native'],
    write: false,
  });
  const out = resolve(outputDirectory);
  await mkdir(dirname(out), { recursive: true });
  await mkdir(out);
  try {
    const fn = join(out, 'functions/api/pilot.func');
    await mkdir(fn, { recursive: true });
    await writeFile(join(fn, 'index.cjs'), bundle.outputFiles[0].contents);
    await writeFile(join(fn, '.vc-config.json'), JSON.stringify({
      runtime: 'nodejs22.x',
      handler: 'index.cjs',
      launcherType: 'Nodejs',
      shouldAddHelpers: false,
      regions: ['fra1'],
      maxDuration: 300,
    }) + '\n');
    await writeFile(join(out, 'config.json'), '{"version":3}\n');
    return out;
  } catch (error) {
    await rm(out, { recursive: true, force: true });
    throw error;
  }
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  console.log(await buildVercelPreview());
}
