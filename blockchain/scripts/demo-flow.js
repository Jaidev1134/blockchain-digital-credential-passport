// End-to-end demo of the credential lifecycle, printed step by step.
//   npx hardhat run scripts/demo-flow.js --network localhost|sepolia
const fs = require("fs");
const path = require("path");
const QRCode = require("qrcode");
const hre = require("hardhat");
const { ethers } = hre;
const { setup, issueFor } = require("../lib/setup");
const { issueCredential, verifyCredentialJwt, tamperJwt, makeIssuer, hashSubject } = require("../lib/credential");
const { decryptRecord, discloseField, keyPairFromWallet } = require("../lib/record");

const OUT = path.join(__dirname, "..", "out");
const VERIFY_URL = process.env.VERIFY_BASE_URL || "http://localhost:3000/verify";

function step(n, title) {
  console.log(`\n=== Step ${n}: ${title} ===`);
}
function show(result) {
  console.log(`  Result : ${result.status}`);
  console.log(`  Reason : ${result.reason}`);
  console.log(`  Time   : ${result.timingsMs.total} ms (signature ${result.timingsMs.signature} ms, chain ${result.timingsMs.chain ?? "-"} ms)`);
}
async function txSummary(ctx, label, tx) {
  const t0 = Date.now();
  const rc = await tx.wait();
  const fee = rc.gasUsed * rc.gasPrice;
  console.log(`  ${label} tx : ${rc.hash}`);
  console.log(`  Block     : ${rc.blockNumber}   Gas used: ${rc.gasUsed}   Fee: ${ethers.formatEther(fee)} ETH   Confirmed in ${Date.now() - t0} ms`);
  const link = ctx.txLink(rc.hash);
  if (link) console.log(`  Etherscan : ${link}`);
  return rc;
}

async function main() {
  fs.mkdirSync(OUT, { recursive: true });
  const ctx = await setup(hre);
  const { issuer, credentialRegistry, resolver, chainId } = ctx;

  step(1, "Identities (DIDs)");
  const student = ethers.Wallet.createRandom();
  console.log(`  Issuer  DID: ${issuer.did}`);
  console.log(`  Student DID: did:ethr:${ethers.toQuantity(chainId)}:${student.address}`);

  step(2, "University signs the credential and encrypts the full record (off-chain)");
  const t0 = performance.now();
  const { cred, studentKeys, studentDid, tx } = await issueFor(ctx, student, {
    studentName: process.env.STUDENT_NAME || "B Ram Jayadeep",
    rollNo: "BL.EN.U4CSE23211",
    degree: "B.Tech",
    program: "Computer Science and Engineering",
    institution: "Amrita Vishwa Vidyapeetham, Bengaluru",
    cgpa: "8.11",
    graduationYear: 2027,
  });
  console.log(`  Signed JWT length     : ${cred.jwt.length} characters`);
  console.log(`  Encrypted record      : ${ethers.dataLength(cred.encryptedRecord)} bytes (for the student + the university)`);
  console.log(`  Credential hash       : ${cred.credentialHash}`);
  console.log(`  Subject hash          : ${cred.subjectHash}`);
  console.log(`  Fields Merkle root    : ${cred.fieldsRoot}  (${Object.keys(cred.fields).length} fields)`);
  console.log(`  Prepared in           : ${(performance.now() - t0).toFixed(1)} ms`);

  step(3, "Store it on Ethereum: hash + field root + encrypted record (transaction)");
  const issueRc = await txSummary(ctx, "issue()", tx);

  step(4, "Student opens the passport straight from the blockchain (no database)");
  const list = await credentialRegistry.credentialsOf(hashSubject(studentDid));
  const [rootOnChain, encOnChain] = await credentialRegistry.getRecord(list[list.length - 1]);
  console.log(`  credentialsOf(student) : ${list.length} credential(s)`);
  console.log(`  On-chain bytes (start) : ${encOnChain.slice(0, 66)}...  <- unreadable ciphertext`);
  const opened = decryptRecord(encOnChain, studentKeys.secretKey);
  const subject = JSON.parse(Buffer.from(opened.jwt.split(".")[1], "base64url")).vc.credentialSubject;
  console.log(`  Decrypted with the student's wallet key:`);
  for (const [k, v] of Object.entries(subject)) console.log(`    ${k.padEnd(15)} ${v}`);
  const stranger = await keyPairFromWallet(ethers.Wallet.createRandom());
  console.log(`  Stranger's key opens it? ${decryptRecord(encOnChain, stranger.secretKey) ? "YES (bug!)" : "no"}`);

  step(5, "Student gets a QR code");
  const qrText = `${VERIFY_URL}#${cred.jwt}`;
  await QRCode.toFile(path.join(OUT, "credential-qr.png"), qrText, { errorCorrectionLevel: "L", width: 600 });
  fs.writeFileSync(path.join(OUT, "credential.jwt"), cred.jwt);
  console.log(`  QR payload: ${qrText.length} characters -> out/credential-qr.png`);

  step(6, "Verifier scans the QR - genuine credential");
  show(await verifyCredentialJwt(cred.jwt, { resolver, credentialRegistry }));

  step(7, "Selective disclosure: student shares ONLY the CGPA");
  const d = discloseField(cred.fields, opened.masterSalt, "cgpa");
  const ok = await credentialRegistry.verifyField(cred.credentialHash, d.field, d.value, d.salt, d.proof);
  console.log(`  Shared  : cgpa = ${d.value}  (+ salt and ${d.proof.length} proof hashes; name, roll no, etc. stay hidden)`);
  console.log(`  verifyField() on-chain: ${ok ? "PROVEN" : "NOT PROVEN"}  (root ${rootOnChain.slice(0, 10)}...)`);
  const lie = await credentialRegistry.verifyField(cred.credentialHash, d.field, "9.90", d.salt, d.proof);
  console.log(`  Same proof claiming cgpa = 9.90: ${lie ? "PROVEN (bug!)" : "NOT PROVEN"}`);

  step(8, "Attacker edits the CGPA in the QR from 8.11 to 9.90");
  const tampered = tamperJwt(cred.jwt, (p) => (p.vc.credentialSubject.cgpa = "9.90"));
  show(await verifyCredentialJwt(tampered, { resolver, credentialRegistry }));

  step(9, "Attacker signs a fake degree with their own key");
  const fakeIssuer = makeIssuer(ethers.Wallet.createRandom().privateKey, chainId);
  const fake = await issueCredential(fakeIssuer, { studentDid, studentName: "B Ram Jayadeep", degree: "M.Tech", program: "CSE", institution: "Fake University", cgpa: "10.0", graduationYear: 2027 });
  show(await verifyCredentialJwt(fake.jwt, { resolver, credentialRegistry }));

  step(10, "University revokes the credential");
  const revokeRc = await txSummary(ctx, "revoke()", await credentialRegistry.revoke(cred.credentialHash));
  show(await verifyCredentialJwt(cred.jwt, { resolver, credentialRegistry }));

  const summary = {
    network: ctx.network,
    contracts: ctx.deployment.contracts,
    issuerDid: issuer.did,
    studentDid,
    studentPrivateKey: ctx.network === "sepolia" ? undefined : student.privateKey, // throwaway local key, for decrypt demos
    credentialHash: cred.credentialHash,
    fieldsRoot: cred.fieldsRoot,
    issueTx: issueRc.hash,
    revokeTx: revokeRc.hash,
    jwt: cred.jwt,
    cgpaDisclosure: d,
  };
  fs.writeFileSync(path.join(OUT, `demo-result-${ctx.network}.json`), JSON.stringify(summary, null, 2));
  console.log(`\nSaved out/demo-result-${ctx.network}.json. Next: npm run storage:${ctx.network === "sepolia" ? "sepolia" : "local"}`);
}

main().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
