import { access, readFile, readdir, rename, rm, writeFile } from 'node:fs/promises';
import { join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

async function exists(path) {
  try { await access(path); return true; }
  catch { return false; }
}

/** Normalize @vercel/node's source-named output to the established /api/pilot route. */
export async function normalizeVercelOutput(outputDirectory = resolve('.vercel/output')) {
  const functionsDirectory = join(outputDirectory, 'functions');
  const sourceFunction = join(functionsDirectory, 'api', 'pilot.ts.func');
  const targetFunction = join(functionsDirectory, 'api', 'pilot.func');
  if (!(await exists(sourceFunction)) || await exists(targetFunction))
    throw new Error('VERCEL_PILOT_FUNCTION_PATH');

  const configPath = join(sourceFunction, '.vc-config.json');
  const config = JSON.parse(await readFile(configPath, 'utf8'));
  if (config.runtime !== 'nodejs22.x' || config.maxDuration !== 300 ||
      typeof config.handler !== 'string' || !config.handler.startsWith('api/'))
    throw new Error('VERCEL_PILOT_FUNCTION_CONFIG');
  if (!(await exists(join(sourceFunction, config.handler))))
    throw new Error('VERCEL_PILOT_HANDLER_MISSING');

  await rename(sourceFunction, targetFunction);
  config.regions = ['fra1'];
  await writeFile(join(targetFunction, '.vc-config.json'), JSON.stringify(config, null, 2) + '\n');

  await writeFile(join(outputDirectory, 'config.json'), JSON.stringify({ version: 3 }, null, 2) + '\n');
  await rm(join(outputDirectory, 'builds.json'), { force: true });
  await rm(join(outputDirectory, 'diagnostics'), { recursive: true, force: true });

  const topLevel = (await readdir(outputDirectory)).sort();
  if (JSON.stringify(topLevel) !== JSON.stringify(['config.json', 'functions']))
    throw new Error('VERCEL_OUTPUT_SHAPE');
  const functionEntries = await readdir(functionsDirectory);
  if (functionEntries.length !== 1 || functionEntries[0] !== 'api')
    throw new Error('VERCEL_FUNCTION_SET');
  const apiEntries = await readdir(join(functionsDirectory, 'api'));
  if (apiEntries.length !== 1 || apiEntries[0] !== 'pilot.func')
    throw new Error('VERCEL_API_ROUTE_SET');

  return {
    functionPath: 'functions/api/pilot.func',
    handler: config.handler,
    runtime: config.runtime,
    regions: config.regions,
    maxDuration: config.maxDuration,
  };
}

const invoked = process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url);
if (invoked) {
  const result = await normalizeVercelOutput();
  process.stdout.write(JSON.stringify(result) + '\n');
}
