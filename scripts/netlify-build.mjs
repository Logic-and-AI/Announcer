import { cp, mkdir, rm, writeFile } from 'node:fs/promises';

const root = new URL('../', import.meta.url);
const output = new URL('dist/', root);
await mkdir(output, { recursive: true });
await cp(new URL('public/', root), output, { recursive: true });

const repositoryUrl = process.env.REPOSITORY_URL ?? '';
const netlifyRepository = repositoryUrl
  .replace(/^(?:https:\/\/github\.com\/|git@github\.com:|ssh:\/\/git@github\.com\/)/, '')
  .replace(/\/$/, '')
  .replace(/\.git$/, '');
const repository = process.env.ANNOUNCEMENTS_REPOSITORY || netlifyRepository;
const redirects = new URL('_redirects', output);

if (repository) {
  if (!/^[\w.-]+\/[\w.-]+$/.test(repository)) {
    throw new Error('Set ANNOUNCEMENTS_REPOSITORY to the public GitHub repository as OWNER/REPO.');
  }
  const [owner, name] = repository.split('/').map(encodeURIComponent);
  const snapshot = `https://raw.githubusercontent.com/${owner}/${name}/announcements-data/announcements.json`;
  await writeFile(redirects, `/announcements.json ${snapshot} 200\n`);
} else {
  await rm(redirects, { force: true });
}
