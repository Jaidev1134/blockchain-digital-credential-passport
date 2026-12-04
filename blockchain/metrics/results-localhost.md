# Metrics - localhost (chainId 31337)

10 runs, 2026-12-04T08:00:27.373Z

## Gas and cost
| Operation | Gas used | Fee (ETH, mean) |
|---|---|---|
| Deploy IssuerRegistry | 602647 | - |
| Deploy CredentialRegistry | 859365 | - |
| Deploy EthereumDIDRegistry | 1126562 | - |
| issue() | 1105064 | 0.00113813268627651 |
| revoke() | 34019 | 0.000034385523937805 |
| verify() (read-only call) | 0 | 0 |

Mean gas price during issue(): 1.0299247799 gwei. On-chain storage per credential: about 1472 bytes (3 struct slots + encrypted record + 2 index entries).

## v1 (hash only) vs v2 (full encrypted record on-chain)
| Metric | v1 hash only | v2 full record |
|---|---|---|
| issue() gas | 81250 | 1105064 (13.6x) |
| revoke() gas | 37394 | 34019 |
| issue() confirmation, median (ms) | 10.03 | 25.17 |
| Verify, median (ms) | 7.7 | 11.7 |
| Bytes on-chain per credential | 64 | ~1472 |
| Database needed | yes | no |


## Time (ms)
| Metric | Mean | Median | Min | Max |
|---|---|---|---|---|
| Sign + encrypt credential (off-chain) | 12.96 | 10.51 | 6.68 | 39.85 |
| issue() confirmation | 26.69 | 25.17 | 21.93 | 36.29 |
| revoke() confirmation | 16.62 | 16.65 | 13.47 | 19.48 |
| Verify (valid credential) | 14.16 | 11.7 | 8.9 | 37.9 |
| Verify (revoked credential) | 8.74 | 8.9 | 6.3 | 11.3 |
| Student reads + decrypts record from chain | 7.57 | 7.64 | 6.68 | 8.61 |
| verifyField() selective-disclosure check | 2.77 | 2.79 | 2.31 | 3.15 |

## Size
Signed credential (JWT): 958 characters. Full QR payload: 987 characters. Encrypted record on-chain: 1274 bytes.

## Detection accuracy
| Case | Correct result |
|---|---|
| Genuine credentials accepted as VALID | 5/5 (100%) |
| Tampered credentials flagged TAMPERED | 20/20 (100%) |
| Forged-issuer credentials flagged UNKNOWN_ISSUER | 5/5 (100%) |
| Revoked credentials flagged REVOKED | 5/5 (100%) |
