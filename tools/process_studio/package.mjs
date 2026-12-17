// Persist the process build inputs without placing the source document in Git in cleartext.
import { createCipheriv, createDecipheriv, randomBytes } from 'node:crypto';
import { mkdirSync, readFileSync, readdirSync, writeFileSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { gzipSync, gunzipSync } from 'node:zlib';

const format = Buffer.from('living-studio-process-v1\n');
const [mode, first, second] = process.argv.slice(2);
const secret = process.env.PROCESS_PACKAGE_KEY || '';
if (!/^[a-f0-9]{64}$/i.test(secret)) throw new Error('PROCESS_PACKAGE_KEY deve conter 32 bytes em hexadecimal.');
const key = Buffer.from(secret, 'hex');
const allowed = /^(?:process\.json|map\.json|(?:ilustracoes|retratos)\/[a-zA-Z0-9_.-]+\.webp)$/;

function pack(directory, destination) {
  const names = ['process.json', 'map.json'];
  for (const folder of ['ilustracoes', 'retratos']) {
    names.push(...readdirSync(join(directory, folder)).sort().map(name => folder + '/' + name));
  }
  const files = Object.fromEntries(names.map(name => {
    if (!allowed.test(name)) throw new Error('Arquivo inválido no pacote de processo.');
    return [name, readFileSync(join(directory, name)).toString('base64')];
  }));
  const nonce = randomBytes(12);
  const cipher = createCipheriv('aes-256-gcm', key, nonce);
  cipher.setAAD(format);
  const encrypted = Buffer.concat([cipher.update(gzipSync(JSON.stringify(files))), cipher.final()]);
  writeFileSync(destination, Buffer.concat([format, nonce, cipher.getAuthTag(), encrypted]), {flag: 'wx'});
}

function unpack(source, directory) {
  const blob = readFileSync(source);
  const offset = format.length;
  if (blob.length <= offset + 28 || !format.equals(blob.subarray(0, offset))) throw new Error('Pacote incompatível.');
  const cipher = createDecipheriv('aes-256-gcm', key, blob.subarray(offset, offset + 12));
  cipher.setAAD(format);
  cipher.setAuthTag(blob.subarray(offset + 12, offset + 28));
  const files = JSON.parse(gunzipSync(Buffer.concat([
    cipher.update(blob.subarray(offset + 28)), cipher.final(),
  ])));
  if (!files['process.json'] || !files['map.json'] || Object.keys(files).some(name => !allowed.test(name))) {
    throw new Error('Conteúdo do pacote de processo inválido.');
  }
  const root = resolve(directory);
  mkdirSync(root, {mode: 0o700});
  for (const [name, value] of Object.entries(files)) {
    const target = join(root, name);
    mkdirSync(dirname(target), {recursive: true, mode: 0o700});
    writeFileSync(target, Buffer.from(value, 'base64'), {flag: 'wx', mode: 0o600});
  }
}

if (mode === 'pack' && first && second) pack(first, second);
else if (mode === 'unpack' && first && second) unpack(first, second);
else throw new Error('Uso: node package.mjs pack <diretório> <pacote> ou unpack <pacote> <diretório>');
