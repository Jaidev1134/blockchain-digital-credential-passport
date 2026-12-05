// Security attack injection and analysis.
//   npx hardhat run scripts/attack-demo.js                       (in-process chain)
//   npx hardhat run scripts/attack-demo.js --network localhost   (or sepolia)
//
// Attack 1 - Unauthorized revocation (broken access control, SWC-105 / OWASP SC01):
//   a copy of the registry with the access check removed from revoke() is deployed,
//   and a wallet that is NOT a university revokes genuine student credentials.
//   The same attack is then run against the real CredentialRegistry, where it fails.
// Attack 2 - Dictionary attack on unsalted field hashes (privacy):
//   when a student shares ONE field, the Merkle proof carries the hashes of other fields.
//   Without salts, an attacker recovers a hidden field (CGPA) by trying every value.
const fs = require("fs");
const path = require("path");
const hre = require("hardhat");
const { ethers } = hre;
const { setup, issueFor } = require("../lib/setup");
const { verifyCredentialJwt } = require("../lib/credential");
const { discloseField, fieldLeaf, checkFieldProof } = require("../lib/record");

const N = Number(process.env.ATTACK_N || 5);
const line = (s = "") => console.log(s);
const head = (s) => line(`\n=== ${s} ===`);
const ms = (t0) => +(performance.now() - t0).toFixed(1);

const student = (i) => ({
  studentName: `Student ${i + 1}`,
  rollNo: `BL.EN.U4CSE232${String(i + 10).padStart(2, "0")}`,
  degree: "B.Tech",
  program: "Computer Science and Engineering",
  institution: "Amrita Vishwa Vidyapeetham, Bengaluru",
  cgpa: (7 + i * 0.37).toFixed(2),
  graduationYear: 2027,
});

async function statuses(creds, registry, ctx) {
  const out = {};
  for (const c of creds) {
    const r = await verifyCredentialJwt(c.jwt, { resolver: ctx.resolver, credentialRegistry: registry });
    out[r.status] = (out[r.status] || 0) + 1;
  }
  return out;
}
const fmt = (s) => Object.entries(s).map(([k, v]) => `${v} ${k}`).join(", ");

async function attack1(ctx, results) {
  head("Attack 1: unauthorized revocation (access control removed from revoke)");
  const vulnerable = await (await ethers.getContractFactory("VulnerableCredentialRegistry", ctx.issuerWallet)).deploy(await ctx.issuerRegistry.getAddress());
  await vulnerable.waitForDeployment();
  line(`  Vulnerable registry deployed : ${await vulnerable.getAddress()}`);
  line(`  Real registry                : ${await ctx.credentialRegistry.getAddress()}`);

  // The university issues N genuine credentials into BOTH registries.
  const creds = [];
  for (let i = 0; i < N; i++) {
    const { cred, sendIssue } = await issueFor(ctx, ethers.Wallet.createRandom(), student(i), { send: false });
    await (await sendIssue()).wait();
    await (await vulnerable.issue(cred.credentialHash, cred.subjectHash, cred.fieldsRoot, cred.encryptedRecord)).wait();
    creds.push(cred);
  }
  line(`  University issued ${N} genuine credentials into each registry.`);
  const beforeV = await statuses(creds, vulnerable, ctx);
  const beforeR = await statuses(creds, ctx.credentialRegistry, ctx);
  line(`  Before attack  - vulnerable: ${fmt(beforeV)} | real: ${fmt(beforeR)}`);

  // Attacker: a fresh wallet with a little ETH, never approved as an issuer.
  const attacker = ethers.Wallet.createRandom().connect(ethers.provider);
  await (await ctx.admin.sendTransaction({ to: attacker.address, value: ethers.parseEther(hre.network.name === "sepolia" ? "0.01" : "1") })).wait();
  line(`  Attacker wallet: ${attacker.address} (approved issuer? ${await ctx.issuerRegistry.isActiveIssuer(attacker.address)})`);

  // --- run the attack on the vulnerable registry ---
  const t0 = performance.now();
  let gas = 0n, fee = 0n;
  for (const c of creds) {
    const rc = await (await vulnerable.connect(attacker).revoke(c.credentialHash)).wait();
    gas += rc.gasUsed; fee += rc.gasUsed * rc.gasPrice;
  }
  const attackMs = ms(t0);
  const afterV = await statuses(creds, vulnerable, ctx);
  line(`  Vulnerable: attacker revoked ${N}/${N} credentials in ${attackMs} ms, total gas ${gas}, fee ${ethers.formatEther(fee)} ETH`);
  line(`  After attack   - vulnerable: ${fmt(afterV)}   <- genuine students now look REVOKED to every employer`);

  // Detection: every revocation event names who sent it; compare with the credential's issuer.
  const events = await vulnerable.queryFilter(vulnerable.filters.CredentialRevoked());
  let flagged = 0;
  for (const e of events) {
    const onChain = await vulnerable.verify(e.args.credentialHash);
    if (ethers.getAddress(e.args.issuer) !== ethers.getAddress(onChain.issuer)) flagged++;
  }
  line(`  Detection (event monitor): ${flagged}/${events.length} revocations sent by a wallet other than the issuer -> flagged`);

  // --- the same attack on the real registry ---
  let blocked = 0, error = "";
  for (const c of creds) {
    try {
      await (await ctx.credentialRegistry.connect(attacker).revoke(c.credentialHash)).wait();
    } catch (e) {
      blocked++;
      const m = /custom error '([^']+)'/.exec(e.message || "");
      error = e.revert?.name ? `${e.revert.name}()` : m ? m[1] : e.shortMessage || e.message;
    }
  }
  // An insider: a second, properly approved university tries to revoke another university's credential.
  const rogue = ethers.Wallet.createRandom().connect(ethers.provider);
  await (await ctx.admin.sendTransaction({ to: rogue.address, value: ethers.parseEther(hre.network.name === "sepolia" ? "0.01" : "1") })).wait();
  await (await ctx.issuerRegistry.addIssuer(rogue.address, "Rogue College", `did:ethr:${ethers.toQuantity(ctx.chainId)}:${rogue.address}`)).wait();
  let insiderBlocked = false;
  try { await (await ctx.credentialRegistry.connect(rogue).revoke(creds[0].credentialHash)).wait(); } catch { insiderBlocked = true; }
  const afterR = await statuses(creds, ctx.credentialRegistry, ctx);
  line(`  Real registry : ${blocked}/${N} attacker revocations rejected (${error}); approved-but-different university blocked: ${insiderBlocked}`);
  line(`  After attack   - real: ${fmt(afterR)}`);

  results.attack1 = {
    credentials: N, attacker: attacker.address,
    vulnerable: { before: beforeV, after: afterV, revokedByAttacker: N, attackMs, totalGas: Number(gas), feeEth: ethers.formatEther(fee), flaggedByMonitor: flagged },
    real: { before: beforeR, after: afterR, rejected: blocked, revertError: error, insiderBlocked },
  };
}

async function attack2(ctx, results) {
  head("Attack 2: dictionary attack on field hashes (selective disclosure)");
  const { cred } = await issueFor(ctx, ethers.Wallet.createRandom(), { ...student(0), cgpa: "8.11" }, { send: false });
  const fields = cred.fields;
  const names = Object.keys(fields).sort();
  line(`  Fields (sorted): ${names.join(", ")}. The student shares ONLY "degree"; CGPA stays hidden.`);
  const guesses = [];
  for (let i = 0; i <= 1000; i++) guesses.push((i / 100).toFixed(2));

  // (a) Injected weakness: every salt is zero.
  const leaves = names.map((n) => fieldLeaf(n, fields[n], ethers.ZeroHash));
  const siblingOfDegree = leaves[names.indexOf("cgpa")]; // degree's sibling in the tree is the cgpa leaf
  let t0 = performance.now(), tries = 0, found = null;
  for (const g of guesses) { tries++; if (fieldLeaf("cgpa", g, ethers.ZeroHash) === siblingOfDegree) { found = g; break; } }
  const unsaltedMs = ms(t0);
  line(`  Unsalted : hidden CGPA recovered = ${found} after ${tries} guesses in ${unsaltedMs} ms`);

  // (b) Our real scheme: per-field salt from a secret 256-bit master salt.
  const d = discloseField(fields, cred.masterSalt, "degree");
  const ok = checkFieldProof(d, cred.fieldsRoot);
  t0 = performance.now(); let hit = null;
  for (const g of guesses) for (const p of d.proof) if (fieldLeaf("cgpa", g, ethers.ZeroHash) === p || fieldLeaf("cgpa", g, d.salt) === p) hit = g;
  const saltedMs = ms(t0);
  line(`  Salted   : disclosure still verifies (${ok}); same ${guesses.length} guesses (also with the revealed degree salt) found ${hit ?? "nothing"} in ${saltedMs} ms`);
  line(`             the CGPA salt is unknown: 1,001 values x 2^256 salts - infeasible.`);
  results.attack2 = { guesses: guesses.length, unsalted: { recovered: found, tries, ms: unsaltedMs }, salted: { proofValid: ok, recovered: hit, ms: saltedMs } };
}

async function main() {
  const ctx = await setup(hre, { log: () => {} });
  line(`Network: ${ctx.network} (chainId ${ctx.chainId})`);
  const results = { network: ctx.network, at: new Date().toISOString() };
  await attack1(ctx, results);
  await attack2(ctx, results);

  const dir = path.join(__dirname, "..", "metrics");
  fs.mkdirSync(dir, { recursive: true });
  fs.writeFileSync(path.join(dir, `attack-results-${ctx.network}.json`), JSON.stringify(results, null, 2));
  const a = results.attack1, b = results.attack2;
  fs.writeFileSync(path.join(dir, `attack-results-${ctx.network}.md`), [
    `# Security attack results (${ctx.network})`, "",
    "| Attack | Vulnerable version | Our contract / scheme |", "|---|---|---|",
    `| Unauthorized revocation by a non-issuer wallet | ${a.vulnerable.revokedByAttacker}/${a.credentials} genuine credentials revoked (${a.vulnerable.attackMs} ms, ${a.vulnerable.totalGas.toLocaleString()} gas); verifier then shows ${fmt(a.vulnerable.after)} | ${a.real.rejected}/${a.credentials} rejected with \`${a.real.revertError}\`; still ${fmt(a.real.after)} |`,
    `| Insider: another approved university revokes | Would succeed | Rejected: ${a.real.insiderBlocked} |`,
    `| Detection by event monitor | ${a.vulnerable.flaggedByMonitor}/${a.credentials} malicious revocations flagged | - |`,
    `| Dictionary attack on hidden CGPA from a "degree only" proof | Recovered ${b.unsalted.recovered} in ${b.unsalted.tries} guesses (${b.unsalted.ms} ms) | Not recovered (${b.guesses} guesses, ${b.salted.ms} ms); proof still valid |`,
    "",
  ].join("\n"));
  line(`\nSaved metrics/attack-results-${ctx.network}.json and .md`);
}

main().catch((e) => { console.error(e); process.exitCode = 1; });
