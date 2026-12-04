# Next Phase Plan: Student Data on the Blockchain

Status as of 4 Dec 2026, after Review 2. **Update (same day): steps 1–4 are built and tested locally; step 0 and step 5 need the team's machine (new keys, Sepolia).**

## 1. Where the project stands

| Part | State |
|---|---|
| `IssuerRegistry`, `CredentialRegistry` (Solidity) | Done, 14 tests, deployed and source-verified on Sepolia |
| DID + signed W3C credential (JWT) + 4-state verifier | Done (`blockchain/lib/credential.js`, `web/lib/verify.js`) |
| Web app: `/issuer`, `/passport`, `/verify` | Done, runs against Sepolia on localhost |
| Metrics (gas, confirmation, verify time, accuracy) | Done, local + Sepolia (`blockchain/metrics/results-sepolia.md`) |
| Student/issuer credential list | **JSON file** on the web server (`web/lib/store.js` -> `web/data/credentials.json`) |
| On-chain per credential | 64 bytes: issuer, issuedAt, revokedAt, hash of student DID. No student details |

## 2. Teacher's suggestion: put the whole student record on the blockchain

### Options compared

| Option | What goes on-chain | Readable by anyone? | Privacy / DPDP Act | Gas per credential (estimate) | Verdict |
|---|---|---|---|---|---|
| A. Plain text on-chain | Name, roll no, CGPA, degree as text | Yes, forever, on Etherscan | Fails: personal data public and impossible to delete | ~0.7–1M local, ~2–3M Sepolia | Reject |
| B. Hash only (current) | 64-byte fingerprint | Nothing personal | Strong | 79.5k local / 257k Sepolia | Keeps a database, which the teacher wants gone |
| **C. Encrypted full record on-chain + per-field commitments** | Whole credential, encrypted for the student and issuer; a Merkle root of salted field hashes; the existing hash | Only ciphertext and hashes are visible; the student/issuer can decrypt | Good: nothing readable on-chain; deleting the key makes the data unreadable ("crypto-shredding") | ~0.9–1.2M local, ~2.5–3.5M Sepolia (to be measured) | **Recommended** |

### Decision: Option C

- The **whole student record is on the blockchain**, as the teacher asked. It is shown in contract storage on Etherscan, and the app decrypts and displays it.
- **The database is removed.** The passport and the issuer list are rebuilt from the chain. A lost or hacked server no longer loses or leaks records.
- **No plain personal data is public.** Putting a CGPA and name in plain text on a public chain cannot be undone and breaks the DPDP Act's right to erasure. Encryption avoids that.
- **Per-field commitments** let the student prove one field (for example "CGPA = 8.11") against the chain without revealing the rest. This is *selective disclosure*, which none of the 7 surveyed papers implement on-chain.

Line to use with the teacher: *"The full record is on the chain, but locked. Anyone can see that it exists, who issued it and that it has not changed; only the student and the university can open it."*

Honest trade-off for the slides: storing ~1.2 KB on-chain costs roughly 10–15x the gas of the hash-only design. Issuing is rare, verifying stays free, and the fee on Sepolia is negligible. We will measure both designs and show them side by side.

## 3. Design changes

### 3.1 Contracts (new version, redeploy)

`CredentialRegistry` v2:

```solidity
struct Credential {
    address issuer; uint40 issuedAt; uint40 revokedAt;   // slot 0 (unchanged)
    bytes32 subjectHash;                                 // slot 1 (unchanged)
    bytes32 fieldsRoot;                                  // NEW: Merkle root of salted field hashes
}
mapping(bytes32 => Credential) credentials;
mapping(bytes32 => bytes) encryptedRecord;              // NEW: ciphertext of the full credential
mapping(bytes32 => bytes32[]) bySubject;                // NEW: student index (replaces the DB)
bytes32[] allCredentials;                               // NEW: issuer list (replaces the DB)

function issue(bytes32 credentialHash, bytes32 subjectHash, bytes32 fieldsRoot, bytes calldata encrypted) external;
function getRecord(bytes32 credentialHash) external view returns (bytes memory);
function credentialsOf(bytes32 subjectHash) external view returns (bytes32[] memory);
function verifyField(bytes32 credentialHash, bytes32 leaf, bytes32[] calldata proof) external view returns (bool);
```

- `subjectHash` becomes `indexed` in `CredentialIssued`.
- `verify()` keeps its current outputs, so the 4-state verifier still works.
- `IssuerRegistry`: add an optional `transferAdmin` (admin is `immutable` today, so a leaked admin key cannot be replaced; see section 5).
- Read functions use mappings, not `eth_getLogs`, so Alchemy's 10-block log limit doesn't matter.

### 3.2 Encryption (off-chain, in the browser)

1. **Student encryption key.** On first visit to `/passport`, the student signs a fixed message in MetaMask ("Credential Passport encryption key v1"). The signature is deterministic, so `keccak256(signature)` gives the same X25519 private key every time. The matching public key is saved on-chain in a small `StudentKeys` mapping (one transaction, student pays a tiny fee) or sent to the issuer.
2. **Issuer encrypts.** `/issuer` encrypts the signed credential (JWT) with a random AES-256-GCM key, then wraps that key for the student's public key and for the issuer's own key (NaCl box / `tweetnacl`). The bundle goes in `encrypted`.
3. **Student decrypts.** `/passport` calls `credentialsOf(hash(studentDID))`, fetches each `getRecord`, re-derives the key from a signature and decrypts. No server involved.
4. **Verifier.** Unchanged: the QR still carries the signed JWT. The verify page can also show a "stored on-chain (encrypted)" panel with the ciphertext size.

MetaMask's own `eth_getEncryptionPublicKey`/`eth_decrypt` are deprecated, so we do not use them.

### 3.3 Selective disclosure (per-field Merkle root)

- Each field becomes a leaf `keccak256(fieldName, value, salt)` with a random 16-byte salt (stops guessing CGPA by brute force).
- The issuer signs the root inside the credential and stores it on-chain.
- The passport gets a "Share one field" button: QR with `{credentialHash, field, value, salt, proof}`.
- `/verify` checks the proof with the free `verifyField` call and shows "CGPA 8.11: proven by Amrita, on-chain".

### 3.4 Web app

| File | Change |
|---|---|
| `web/lib/store.js`, `web/app/api/credentials/route.js` | **Delete.** Lists come from the chain |
| `web/lib/crypto.js` (new) | Key derivation, encrypt, decrypt, Merkle tree + proofs |
| `web/app/issuer/page.js` | Encrypt + build root before `issue()`; list from `allCredentials` |
| `web/app/passport/page.js` | Derive key, read from chain, decrypt, "share one field" QR |
| `web/app/verify/page.js` | New "field proof" mode; panel showing the encrypted on-chain bytes |
| `web/app/chain/page.js` (new, optional) | "Blockchain explorer" view: raw slots + ciphertext + decoded record, for the demo |
| `web/app/api/sign/route.js` | Adds salts and `fieldsRoot` to the signed credential |

### 3.5 Scripts, tests, metrics

- Tests: issue with record, `credentialsOf`, `getRecord`, `verifyField` true/false, wrong proof, revoke still works. Target 100% line coverage again.
- `show-storage.js`: also print the ciphertext's slot range and length, and show that it is unreadable.
- `metrics.js`: add **hash-only vs encrypted-on-chain** gas and confirmation time, ciphertext size, encrypt/decrypt time, field-proof verify time.
- `demo-flow.js`: add steps "student decrypts from chain" and "prove only CGPA".

## 4. Work plan

Deadline unknown here: adjust the days once you confirm the final review date.

| Step | Work | Owner (suggested) | Effort |
|---|---|---|---|
| 0 | **Security clean-up** (section 5): new keys, remove committed secrets and build files | Ram | 0.5 day. Files removed from the repo; **new keys still to do** |
| 1 | Contracts v2 + tests + local deploy | Contracts lead | **Done**: 23 tests, 100% lines |
| 2 | `record.js`: key derivation, encrypt/decrypt, Merkle proofs, tests | Jaidev | **Done** |
| 3 | Issuer + passport pages on the chain; delete the JSON store | Manogna | **Done**: 12/12 browser checks |
| 4 | Selective-disclosure QR + verify mode (raw storage panel instead of a separate `/chain` page) | Jaidev | **Done** |
| 5 | Sepolia redeploy, Etherscan verify, demo + storage + metrics runs | Ram | 0.5 day |
| 6 | Slides: "Option A/B/C" comparison, new architecture, new metrics; report; demo video | All | 1 day |

Cut line if time runs short: steps 0, 1, 2, 3, 5 are the must-haves (whole record on-chain, no database). Step 4 (selective disclosure) is the first thing to drop.

## 5. Security issues found in the repo (fix first)

1. **`web/.env.local` is committed to this public repo** and holds `ISSUER_PRIVATE_KEY` and the Alchemy URL. That key is also the Sepolia **admin** of `IssuerRegistry`. Anyone can now approve fake issuers or revoke your credentials before the demo.
   - Create a new MetaMask test account, fund it from the faucet, and use it for the v2 deploy (redeploy is needed anyway).
   - Regenerate the Alchemy key.
   - `git rm --cached web/.env.local` and add `.env.local` to `.gitignore`. The old key stays in git history, so treat it as burned for good.
2. **`web/.next/` (119 build files) is committed.** Remove it and add `web/.next/` and `web/data/` to `.gitignore`.
3. Use separate accounts for **admin** and **issuer** in v2, so the demo shows "admin approves university" as its own step.

## 6. New slides for the next review

- Teacher's question answered: table from section 2 (plain vs hash-only vs encrypted).
- Updated architecture: database box removed; chain holds hash + encrypted record + field root.
- Storage demo: Etherscan Read Contract -> `getRecord` shows ciphertext; app shows the decrypted record.
- Selective disclosure demo: share only CGPA.
- Metrics: hash-only vs on-chain record, side by side.
- Security: crypto-shredding for erasure, salted leaves against guessing, key rotation.
