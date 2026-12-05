import path from 'node:path';
import { pathToFileURL } from 'node:url';

const project = path.resolve(process.argv[2]);
const skill = path.resolve('skills/directing-stickman-videos/scripts');
const { loadProject } = await import(pathToFileURL(path.join(skill, 'autopilot-core.mjs')));
const { render } = await import(pathToFileURL(path.join(skill, 'autopilot-render.mjs')));

const loaded = loadProject(project, {});
const result = await render(loaded, { full: true, replace: true });
console.log(JSON.stringify(result, null, 2));
