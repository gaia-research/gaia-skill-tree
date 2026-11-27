// node decrypt.cjs <32-byte key file> <capsule file> <new .tar.gz file>
// AES-256-GCM: [12-byte IV][ciphertext][16-byte authentication tag].
const fs = require('node:fs');
const crypto = require('node:crypto');
const [keyFile, capsule, output] = process.argv.slice(2);
const data = fs.readFileSync(capsule);
const decipher = crypto.createDecipheriv('aes-256-gcm', fs.readFileSync(keyFile), data.subarray(0, 12));
decipher.setAuthTag(data.subarray(-16));
const archive = Buffer.concat([decipher.update(data.subarray(12, -16)), decipher.final()]);
fs.writeFileSync(output, archive, { mode: 0o600, flag: 'wx' });
