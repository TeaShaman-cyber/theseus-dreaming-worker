import { createVercelPilotHandler } from '../src/runtime/vercel-pilot.ts';

export const config = {
  runtime: 'nodejs',
  maxDuration: 300,
};

export default createVercelPilotHandler();
