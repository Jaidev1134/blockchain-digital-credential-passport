// Shows exactly what is stored on the blockchain for a credential, by reading
// the contract's raw storage slots and its event logs.
//   npx hardhat run scripts/show-storage.js --network localhost|sepolia
// Uses the credential from the last demo-flow run, or set CRED_HASH=0x...
const fs = require("fs");
const path = require("path");
const hre = require("hardhat");
const { ethers } = hre;
const { setup, issueFor } = require("../lib/setup");
const { decryptRecord } = require("../lib/record");

const coder = ethers.AbiCoder.defaultAbiCoder();

function line(label, value) {
  console.log(`  ${label.padEnd(26)} ${value}`);
}
function ts(n) {
  return n === 0n ? "0 (not set)" : `${n} (${new Date(Number(n) * 1000).toISOString()})`;
}

async function pickCredential(ctx) {
  if (process.env.CRED_HASH) return process.env.CRED_HASH;
  const file = path.join(__dirname, "..", "out", `demo-result-${ctx.network}.json`);
  if (ctx.network !== "hardhat" && fs.existsSync(file)) return JSON.parse(fs.readFileSync(file, "utf8")).credentialHash;

  console.log("  No earlier credential found on this network, issuing one now...");
  const { cred, tx } = await issueFor(ctx, ethers.Wallet.createRandom(), { studentName: "Demo Student", degree: "B.Tech", program: "CSE", institution: "Amrita", cgpa: "8.5", graduationYear: 2027 });
  await tx.wait();
  return cred.credentialHash;
}

async function main() {
  const ctx = await setup(hre);
  const provider = ethers.provider;
  const registryAddr = ctx.deployment.contracts.CredentialRegistry;
  const credHash = await pickCredential(ctx);

  console.log("\n=== Contract on-chain ===");
  line("CredentialRegistry", registryAddr);
  if (ctx.addressLink(registryAddr)) line("Etherscan", ctx.addressLink(registryAddr));
  line("Deployed bytecode size", `${(await provider.getCode(registryAddr)).length / 2 - 1} bytes`);

  console.log("\n=== Contract-level storage slots ===");
  console.log("  slot 0 = mapping credentials (values live at hashed slots, below)");
  line("slot 1 totalIssued", BigInt(await provider.getStorage(registryAddr, 1)).toString());
  line("slot 2 totalRevoked", BigInt(await provider.getStorage(registryAddr, 2)).toString());
  console.log("  slot 3 = mapping encryptedRecords, slot 4 = student index, slot 5 = issuer index, slot 6 = encryption keys");

  console.log("\n=== Where this credential is stored ===");
  line("Credential hash (key)", credHash);
  const base = BigInt(ethers.keccak256(coder.encode(["bytes32", "uint256"], [credHash, 0])));
  console.log("  Slot = keccak256(abi.encode(key, 0))  (Solidity's rule for mapping entries)");
  line("Struct slot 0", ethers.toBeHex(base, 32));
  line("Struct slot 1", ethers.toBeHex(base + 1n, 32));
  line("Struct slot 2", ethers.toBeHex(base + 2n, 32));

  const raw0 = await provider.getStorage(registryAddr, base);
  const raw1 = await provider.getStorage(registryAddr, base + 1n);
  const raw2 = await provider.getStorage(registryAddr, base + 2n);
  console.log("\n=== Raw 32-byte words read with eth_getStorageAt ===");
  line("slot 0 raw", raw0);
  line("slot 1 raw", raw1);
  line("slot 2 raw", raw2);

  // slot 0 layout (right to left): issuer [0..20) | issuedAt [20..25) | revokedAt [25..30)
  const w = BigInt(raw0);
  const issuer = ethers.getAddress(ethers.toBeHex(w & ((1n << 160n) - 1n), 20));
  const issuedAt = (w >> 160n) & ((1n << 40n) - 1n);
  const revokedAt = (w >> 200n) & ((1n << 40n) - 1n);
  console.log("\n=== Decoded ===");
  line("issuer (20 bytes)", issuer);
  line("issuedAt (5 bytes)", ts(issuedAt));
  line("revokedAt (5 bytes)", ts(revokedAt));
  line("subjectHash (32 bytes)", raw1);
  line("fieldsRoot (32 bytes)", raw2);
  line("Status", revokedAt === 0n ? "ACTIVE" : "REVOKED");

  const v = await ctx.credentialRegistry.verify(credHash);
  line("Matches verify() call", v.issuer === issuer && v.subjectHash === raw1 ? "yes" : "NO");

  console.log("\n=== The full student record (encrypted) ===");
  // A `bytes` value in a mapping: slot keccak256(key, 3) holds length*2+1, the data starts at keccak256(thatSlot).
  const recSlot = BigInt(ethers.keccak256(coder.encode(["bytes32", "uint256"], [credHash, 3])));
  const lenWord = BigInt(await provider.getStorage(registryAddr, recSlot));
  const length = Number((lenWord - 1n) / 2n);
  const dataStart = BigInt(ethers.keccak256(ethers.toBeHex(recSlot, 32)));
  const words = Math.ceil(length / 32);
  line("Length slot", `${ethers.toBeHex(recSlot, 32)} -> ${length} bytes`);
  line("Data slots", `${words} slots starting at ${ethers.toBeHex(dataStart, 32)}`);
  let rawRecord = "0x";
  for (let i = 0; i < words; i++) rawRecord += (await provider.getStorage(registryAddr, dataStart + BigInt(i))).slice(2);
  rawRecord = rawRecord.slice(0, 2 + length * 2);
  for (let i = 0; i < Math.min(3, words); i++) line(`data slot ${i} raw`, "0x" + rawRecord.slice(2 + i * 64, 2 + (i + 1) * 64));
  if (words > 3) console.log(`  ${"".padEnd(26)} ... ${words - 3} more slots`);
  const [, viaCall] = await ctx.credentialRegistry.getRecord(credHash);
  line("Matches getRecord() call", viaCall === rawRecord ? "yes" : "NO");
  line("As text", JSON.stringify(Buffer.from(rawRecord.slice(2, 82), "hex").toString("latin1")) + "...  (unreadable)");
  const opened = decryptRecord(rawRecord, ctx.issuerKeys.secretKey);
  if (opened) {
    const subject = JSON.parse(Buffer.from(opened.jwt.split(".")[1], "base64url")).vc.credentialSubject;
    console.log("  Decrypted with the university's key:");
    for (const [k, v] of Object.entries(subject)) console.log(`    ${k.padEnd(15)} ${v}`);
  } else {
    console.log("  (Not issued by this university's key, so it cannot be opened here.)");
  }

  console.log("\n=== What a stranger sees on Etherscan ===");
  console.log("  Hashes, timestamps, the issuer address and ciphertext. No readable name, roll number or CGPA.");

  console.log("\n=== Event log for this credential ===");
  // Free RPC plans cap eth_getLogs at ~10 blocks per call, so start at the block of the
  // issue transaction (taken from the demo result) and scan forward in small chunks.
  let from = Number(process.env.FROM_BLOCK || 0);
  try {
    const summary = JSON.parse(fs.readFileSync(path.join(__dirname, "..", "out", `demo-result-${ctx.network}.json`), "utf8"));
    const rc = await provider.getTransactionReceipt(summary.issueTx);
    if (rc) from = rc.blockNumber;
  } catch {}
  const latest = await provider.getBlockNumber();
  const issued = [], revoked = [];
  const CHUNK = 9, MAX_BLOCKS = 600;
  for (let a = from; a <= Math.min(latest, from + MAX_BLOCKS); a += CHUNK + 1) {
    const b = Math.min(a + CHUNK, latest);
    issued.push(...(await ctx.credentialRegistry.queryFilter(ctx.credentialRegistry.filters.CredentialIssued(credHash), a, b)));
    revoked.push(...(await ctx.credentialRegistry.queryFilter(ctx.credentialRegistry.filters.CredentialRevoked(credHash), a, b)));
  }
  for (const e of [...issued, ...revoked].sort((a, b) => a.blockNumber - b.blockNumber)) {
    console.log(`  block ${e.blockNumber}  ${e.fragment.name.padEnd(18)} tx ${e.transactionHash}`);
    if (ctx.txLink(e.transactionHash)) console.log(`  ${"".padEnd(30)}${ctx.txLink(e.transactionHash)}`);
  }
}

main().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
