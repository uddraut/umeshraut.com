import { copyFile, lstat, mkdir, readdir, readFile, rm } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const root = fileURLToPath(new URL('../', import.meta.url));
const output = path.resolve(root, 'dist');
const publicFiles = ['index.html', 'styles.css', 'app.js', 'login.html', 'login.css'];
const assetExtensions = new Set([
  '.png', '.jpg', '.jpeg', '.webp', '.avif', '.gif', '.svg', '.ico',
  '.woff', '.woff2', '.ttf', '.otf', '.mp4', '.webm', '.pdf',
]);

async function collectAssets(directory = 'assets') {
  for (const entry of await readdir(path.join(root, directory), { withFileTypes: true })) {
    if (entry.name.startsWith('.')) continue;
    const relative = path.posix.join(directory, entry.name);
    if (entry.isSymbolicLink()) throw new Error(`Asset links are not supported: ${relative}`);
    if (entry.isDirectory()) await collectAssets(relative);
    else if (entry.isFile() && assetExtensions.has(path.extname(entry.name).toLowerCase())) publicFiles.push(relative);
  }
}

await collectAssets();
const publicPaths = new Set(publicFiles.map(file => `/${file}`));

// Fail before changing the output if a page asset would be missing on AWS.
for (const file of publicFiles.filter(file => /\.(html|css)$/.test(file))) {
  const source = await readFile(path.join(root, file), 'utf8');
  const references = file.endsWith('.html')
    ? [...source.matchAll(/(?:src|href)\s*=\s*["'](\/[^"']*)["']/g)].map(match => match[1])
    : [...source.matchAll(/url\(\s*["']?(\/[^\s"')]+)["']?\s*\)/g)].map(match => match[1]);
  for (const reference of references) {
    const pathname = reference.split(/[?#]/)[0];
    if (!publicPaths.has(pathname)) throw new Error(`${file} references an unpublished file: ${pathname}`);
  }
}

// Only replace this project's generated dist directory, never a linked folder.
if (path.relative(root, output) !== 'dist') throw new Error('Unexpected build output directory.');
const existing = await lstat(output).catch(error => {
  if (error.code === 'ENOENT') return null;
  throw error;
});
if (existing && (!existing.isDirectory() || existing.isSymbolicLink())) {
  throw new Error('Build output must be a regular directory.');
}
await rm(output, { recursive: true, force: true });
await mkdir(output, { recursive: true });
for (const file of publicFiles) {
  const destination = path.join(output, file);
  await mkdir(path.dirname(destination), { recursive: true });
  await copyFile(path.join(root, file), destination);
}
console.log(`Built ${publicFiles.length} public files in dist/. Ready for AWS Amplify Hosting.`);
