# Demo script (about 10 minutes, version 2)

Run on **Sepolia** so the panel sees a real public blockchain. Keep a local run (`npm run node` + `npm run demo:local`) as a backup in case Wi-Fi fails.

**Before the panel:** deploy v2 with a fresh key, verify the contracts, run `npm run metrics:sepolia` once, and open these tabs:
1. Etherscan → CredentialRegistry → **Contract** tab (verified source code)
2. Etherscan → CredentialRegistry → **Read Contract** tab
3. Etherscan → CredentialRegistry → **Events** tab
4. Terminal in `blockchain/`
5. `metrics/results-sepolia.md` (has the v1 vs v2 table)
6. The web app: `/passport` signed in as the student (key published), `/issuer` as the university

| # | Show | Say |
|---|---|---|
| 1 | Etherscan Contract tab | "Two contracts on Sepolia with verified source." Point at `issue`, `getRecord`, `verifyField`, `revoke`. |
| 2 | `/passport` (student) | "The student signs one free message; that creates their encryption key. They publish the public half on-chain." |
| 3 | `/issuer` (university) | Fill the form; the student's key is found on-chain. Click **Sign, encrypt & store on blockchain**. "The full record is encrypted for the student and the university, then stored on-chain." |
| 4 | Issue tx on Etherscan | Block, gas used (~1M+), fee, **Input Data**: the hash, the field root and a long ciphertext. "This is the student's whole record, but nobody can read it." |
| 5 | `/passport` | Refresh: the credential appears, decrypted in the browser. "No database: the list and the record come from the chain." |
| 6 | `/verify` (whole credential) | Scan or upload the QR → **Valid**. Open **Show raw blockchain storage**: 3 struct slots + the encrypted record's 40 slots. |
| 7 | `/verify` demo tools | **Simulate tampering** → **Tampered**. |
| 8 | `/passport` → "CGPA only" | Scan the field QR → **Field proven: CGPA = …**, other fields hidden. **Simulate tampering: change the value** → proof fails. |
| 9 | Terminal: `npm run demo:sepolia` step 9 (saved output) | Fake university → **Unknown issuer**. |
| 10 | `/issuer` → Revoke | Revoke tx → `/verify` shows **Revoked**. |
| 10b | `/issuer` → **Correct** (optional) | Change the CGPA and click **Issue corrected credential & revoke the old one** (two MetaMask confirmations). "Nothing on the chain is edited: a new credential is issued and the old one revoked." Old QR → **Revoked**, new QR → **Valid**. |
| 11 | `npm run storage:sepolia` | Raw slots, the ciphertext slots, and the record decrypted with the university's key. |
| 12 | Etherscan Read Contract / Events | `getRecord(hash)` shows the ciphertext; `credentialsOf`; `CredentialIssued` / `CredentialRevoked` history. |
| 13 | Metrics table | v1 vs v2 gas, confirmation time, decrypt time, field-proof time, 100% detection. |

## Backup answers
- **"What if the university entered the wrong CGPA?"** Records on the blockchain cannot be edited. The issuer page's **Correct** button issues a new credential with the fixed data and then revokes the old one, so the old QR shows **Revoked** and only the corrected one is **Valid**. Every change stays visible in the history. (Future work: one contract call that does both and links the old credential to its replacement.)
- **"Why is confirmation about 12 s on Sepolia but milliseconds locally?"** Sepolia makes a new block every 12 seconds; a local chain mines instantly.
- **"Is verification really free?"** Yes. `verify()`, `getRecord()` and `verifyField()` are `view` calls, so they send no transaction.
- **"Why is issuing 13x more expensive than before?"** It now stores ~1.3 KB on-chain instead of 64 bytes. That is the price of having no database; issuing is rare and verifying stays free.
