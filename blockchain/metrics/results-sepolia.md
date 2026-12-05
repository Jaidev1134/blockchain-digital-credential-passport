# Metrics - sepolia (chainId 11155111)

5 runs, 2026-12-04T08:59:36.597Z

## Gas and cost
| Operation | Gas used | Fee (ETH, mean) |
|---|---|---|
| Deploy IssuerRegistry | 4090917 | - |
| Deploy CredentialRegistry | 5970247 | - |
| issue() | 5246524.4 | 0.000004596733899484 |
| revoke() | 42413 | 3.2228854089e-8 |
| verify() (read-only call) | 0 | 0 |

Mean gas price during issue(): 0.0008761484 gwei. On-chain storage per credential: about 1472 bytes (3 struct slots + encrypted record + 2 index entries).

## v1 (hash only) vs v2 (full encrypted record on-chain)
| Metric | v1 hash only | v2 full record |
|---|---|---|
| issue() gas | 257076.4 | 5246524.4 (20.4x) |
| revoke() gas | 42371.6 | 42413 |
| issue() confirmation, median (ms) | 12041.46 | 18335.29 |
| Verify, median (ms) | 166.6 | 423.7 |
| Bytes on-chain per credential | 64 | ~1472 |
| Database needed | yes | no |


## Time (ms)
| Metric | Mean | Median | Min | Max |
|---|---|---|---|---|
| Sign + encrypt credential (off-chain) | 23.07 | 14.36 | 10.97 | 60.89 |
| issue() confirmation | 17359.25 | 18335.29 | 8077.54 | 30225.13 |
| revoke() confirmation | 11453.12 | 12498.69 | 10407.55 | 12498.69 |
| Verify (valid credential) | 433.88 | 423.7 | 369.8 | 514.3 |
| Verify (revoked credential) | 404.25 | 408.7 | 399.8 | 408.7 |
| Student reads + decrypts record from chain | 279.64 | 283.14 | 258.01 | 295.64 |
| verifyField() selective-disclosure check | 137.77 | 138.43 | 128.05 | 142.69 |

## Size
Signed credential (JWT): 964 characters. Full QR payload: 993 characters. Encrypted record on-chain: 1280 bytes.

## Detection accuracy
| Case | Correct result |
|---|---|
| Genuine credentials accepted as VALID | 3/3 (100%) |
| Tampered credentials flagged TAMPERED | 20/20 (100%) |
| Forged-issuer credentials flagged UNKNOWN_ISSUER | 5/5 (100%) |
| Revoked credentials flagged REVOKED | 2/2 (100%) |
