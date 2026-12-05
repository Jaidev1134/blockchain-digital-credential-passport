// The "whole student record on-chain" layer:
//   1. Each wallet derives an encryption key pair from a MetaMask signature (no new secret to store).
//   2. The issuer encrypts the full signed credential for the student AND for itself.
//   3. Every field gets a salted hash; their Merkle root goes on-chain for selective disclosure.
// The same code lives in web/lib/record.js (ES module version) - keep the two in sync.
const nacl = require("tweetnacl");
const { ethers } = require("ethers");

const KEY_MESSAGE =
  "Credential Passport - encryption key v1\n\n" +
  "Signing this message creates the key that opens your credentials stored on the blockchain.\n" +
  "It is free (no transaction, no gas). Only sign it on the Credential Passport site.";

const FORMAT_VERSION = 1;
const coder = ethers.AbiCoder.defaultAbiCoder();

// ---------- keys ----------

/** X25519 key pair from a wallet signature of KEY_MESSAGE. Same wallet -> same signature -> same key. */
function keyPairFromSignature(signature) {
  const seed = ethers.getBytes(ethers.keccak256(signature));
  return nacl.box.keyPair.fromSecretKey(seed);
}

/** Convenience for scripts that hold a private key directly (ethers signs deterministically, like MetaMask). */
async function keyPairFromWallet(wallet) {
  return keyPairFromSignature(await wallet.signMessage(KEY_MESSAGE));
}

const publicKeyHex = (kp) => ethers.hexlify(kp.publicKey);

// ---------- encryption ----------
// Layout: [version 1][ephemeral pubkey 32][nonce 24][recipient count 1]
//         count x [key nonce 24][boxed content key 48][ciphertext ...]

/** Encrypt a JS object for one or more X25519 public keys (hex or bytes). Returns 0x-hex bytes. */
function encryptRecord(obj, recipientPublicKeys) {
  if (!recipientPublicKeys.length) throw new Error("No recipients to encrypt for.");
  const contentKey = nacl.randomBytes(32);
  const nonce = nacl.randomBytes(24);
  const ciphertext = nacl.secretbox(new TextEncoder().encode(JSON.stringify(obj)), nonce, contentKey);
  const eph = nacl.box.keyPair();
  const parts = [Uint8Array.of(FORMAT_VERSION), eph.publicKey, nonce, Uint8Array.of(recipientPublicKeys.length)];
  for (const pk of recipientPublicKeys) {
    const kn = nacl.randomBytes(24);
    parts.push(kn, nacl.box(contentKey, kn, ethers.getBytes(pk), eph.secretKey));
  }
  parts.push(ciphertext);
  return ethers.hexlify(ethers.concat(parts));
}

/** Decrypt with an X25519 secret key. Returns the object, or null if this key is not a recipient. */
function decryptRecord(hexOrBytes, secretKey) {
  const b = ethers.getBytes(hexOrBytes);
  if (b[0] !== FORMAT_VERSION) throw new Error(`Unknown record format ${b[0]}`);
  const ephPub = b.slice(1, 33);
  const nonce = b.slice(33, 57);
  const count = b[57];
  let off = 58;
  let contentKey = null;
  for (let i = 0; i < count; i++, off += 72) {
    contentKey = contentKey || nacl.box.open(b.slice(off + 24, off + 72), b.slice(off, off + 24), ephPub, secretKey);
  }
  if (!contentKey) return null;
  const plain = nacl.secretbox.open(b.slice(off), nonce, contentKey);
  if (!plain) throw new Error("Record is corrupted.");
  return JSON.parse(new TextDecoder().decode(plain));
}

// ---------- selective disclosure (salted field hashes + Merkle root) ----------

const fieldValue = (v) => (v === undefined || v === null ? "" : String(v));

/** Per-field salt derived from one master salt, so sharing one field never reveals the others' salts. */
const fieldSalt = (masterSalt, field) => ethers.keccak256(coder.encode(["bytes32", "string"], [masterSalt, field]));

/** Leaf = keccak256(abi.encode(field, value, salt)) - identical to CredentialRegistry.verifyField. */
const fieldLeaf = (field, value, salt) => ethers.keccak256(coder.encode(["string", "string", "bytes32"], [field, fieldValue(value), salt]));

const hashPair = (a, b) => (BigInt(a) < BigInt(b) ? ethers.keccak256(ethers.concat([a, b])) : ethers.keccak256(ethers.concat([b, a])));

/** Build the tree. fields = { name: value, ... }. Returns { root, masterSalt, leaves: {field: leaf} }. */
function buildFieldTree(fields, masterSalt = ethers.hexlify(nacl.randomBytes(32))) {
  const names = Object.keys(fields).sort();
  const leaves = {};
  for (const n of names) leaves[n] = fieldLeaf(n, fields[n], fieldSalt(masterSalt, n));
  const layers = [names.map((n) => leaves[n])];
  while (layers[layers.length - 1].length > 1) {
    const cur = layers[layers.length - 1];
    const next = [];
    for (let i = 0; i < cur.length; i += 2) next.push(i + 1 < cur.length ? hashPair(cur[i], cur[i + 1]) : cur[i]);
    layers.push(next);
  }
  return { root: layers[layers.length - 1][0] || ethers.ZeroHash, masterSalt, leaves, layers, names };
}

/** Everything a verifier needs to check one field: { field, value, salt, proof }. */
function discloseField(fields, masterSalt, field) {
  const { layers, names } = buildFieldTree(fields, masterSalt);
  let idx = names.indexOf(field);
  if (idx < 0) throw new Error(`No field "${field}" in this credential.`);
  const proof = [];
  for (let l = 0; l < layers.length - 1; l++) {
    const sib = idx % 2 ? idx - 1 : idx + 1;
    if (sib < layers[l].length) proof.push(layers[l][sib]);
    idx = Math.floor(idx / 2);
  }
  return { field, value: fieldValue(fields[field]), salt: fieldSalt(masterSalt, field), proof };
}

/** Off-chain check of a disclosure against a root (the contract's verifyField does the same). */
function checkFieldProof({ field, value, salt, proof }, root) {
  let node = fieldLeaf(field, value, salt);
  for (const p of proof) node = hashPair(node, p);
  return node === root;
}

module.exports = {
  KEY_MESSAGE,
  keyPairFromSignature,
  keyPairFromWallet,
  publicKeyHex,
  encryptRecord,
  decryptRecord,
  buildFieldTree,
  discloseField,
  checkFieldProof,
  fieldLeaf,
  fieldSalt,
};
