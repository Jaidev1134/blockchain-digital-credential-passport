# Metrics - hardhat (chainId 31337)

10 runs, 2026-12-04T08:00:11.355Z

## Gas and cost
| Operation | Gas used | Fee (ETH, mean) |
|---|---|---|
| Deploy IssuerRegistry | 553761 | - |
| Deploy CredentialRegistry | 375299 | - |
| Deploy EthereumDIDRegistry | 1126562 | - |
| issue() | 81250 | 0.000106478524715752 |
| revoke() | 37394 | 0.000041488412497505 |
| verify() (read-only call) | 0 | 0 |

Mean gas price during issue(): 1.3060354603 gwei. On-chain storage per credential: 64 bytes (2 slots).

## Time (ms)
| Metric | Mean | Median | Min | Max |
|---|---|---|---|---|
| Sign credential (off-chain) | 5.05 | 1.54 | 1.06 | 36.9 |
| issue() confirmation | 10.38 | 10.03 | 7.66 | 16.49 |
| revoke() confirmation | 8.42 | 8.39 | 8.13 | 8.71 |
| Verify (valid credential) | 7.95 | 7.7 | 5.4 | 16.6 |
| Verify (revoked credential) | 6.38 | 5.6 | 5.3 | 8 |

## Size
Signed credential (JWT): 849 characters. Full QR payload: 878 characters.

## Detection accuracy
| Case | Correct result |
|---|---|
| Genuine credentials accepted as VALID | 5/5 (100%) |
| Tampered credentials flagged TAMPERED | 20/20 (100%) |
| Forged-issuer credentials flagged UNKNOWN_ISSUER | 5/5 (100%) |
| Revoked credentials flagged REVOKED | 5/5 (100%) |
