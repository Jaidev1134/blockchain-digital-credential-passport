# Report text. Markup: **bold**, *italic*, `code`.
TITLE = "Blockchain-Based Digital Credential Passport Using DID, Encrypted On-Chain Records and QR Verification"
TEAM = [("BL.EN.U4CSE23211", "BANDARU RAM JAYADEEP"), ("BL.EN.U4CSE23214", "BULLE MANOGNA"), ("BL.EN.U4CSE23223", "JAIDEV SHARMA")]
GUIDE = "Ms. Shalini Tiwari"

ABSTRACT = (
    "Academic certificates are still verified by e-mail, phone calls or paid agencies, which takes days, and paper or PDF "
    "certificates are easy to forge. This project builds a Digital Credential Passport on the Ethereum Sepolia blockchain. "
    "A university, approved in an on-chain IssuerRegistry, signs each credential as a W3C Verifiable Credential with its "
    "decentralized identifier (did:ethr) and stores it through a CredentialRegistry smart contract. Following our guide's "
    "suggestion, the whole student record is kept on the blockchain instead of in a database, but encrypted: the signed "
    "credential is sealed with NaCl public-key encryption so that only the student and the university can open it, while a "
    "hash, a revocation status and a Merkle root of salted per-field hashes stay public. The student opens the record in the "
    "browser with a MetaMask-derived key and shares it as a QR code, or shares a single field such as the CGPA with a Merkle "
    "proof. An employer scans the QR and gets one of four results (Valid, Tampered, Unknown issuer, Revoked) in under half a "
    "second, without a wallet or gas. On Sepolia, issuing costs 5.25 million gas and about 18 s to confirm, verification takes "
    "424 ms, and all genuine, tampered, forged-issuer and revoked test credentials were classified correctly. We also injected "
    "an access-control vulnerability (unauthorized revocation) and a dictionary attack on unsalted field hashes, measured their "
    "effect, and showed how the deployed contract and salting prevent them."
)

CH1 = {
    "1.1 Introduction to Digital Credential Verification": [
        "Academic certificates are still verified by e-mail or paid background-check agencies, which takes days, and printed or PDF "
        "certificates are easy to edit. The student owns the achievement but has no portable proof that a third party can check alone. "
        "A public blockchain gives a shared, tamper-evident ledger that no single party can quietly change. Combined with decentralized "
        "identifiers (DIDs) and W3C Verifiable Credentials (VCs), a university can sign a certificate with a key bound to its public "
        "identity, anchor it on-chain, and let anyone confirm its authenticity, issuer and revocation status in seconds.",
    ],
    "1.2 Motivation": [
        "Our Review 2 version stored only a 64-byte fingerprint per credential on-chain and kept the credential list in a server database. "
        "Our guide suggested keeping the whole student information on the blockchain instead. Writing names and CGPAs in plain text on a "
        "public chain would expose them forever and conflict with India's DPDP Act, 2023, so this work stores the full record on-chain "
        "in encrypted form and removes the database.",
    ],
    "1.3 Objectives": [
        ("bullets", [
            "Deploy smart contracts on Ethereum Sepolia that approve issuers and issue, revoke and verify credentials.",
            "Issue W3C Verifiable Credentials signed with did:ethr identities.",
            "Store the complete student record on-chain, encrypted for the student and the university only, with no database.",
            "Let a student prove one field (for example the CGPA) without revealing the others, and verify by QR with no wallet or gas.",
            "Inject a security attack, analyse its effect and show the fix; measure gas, time and detection accuracy.",
        ]),
    ],
}

# Literature table rows: (title, venue+year, methodology, tools, limitations)
LIT = [
    ("S. A. Sultana, C. Rupa, R. P. Malleswari, T. R. Gadekallu, “IPFS-Blockchain Smart Contracts Based Conceptual Framework to Reduce Certificate Frauds in the Academic Field”",
     "Information (MDPI), vol. 14, no. 8, 2023",
     "Certificates are encrypted and stored on IPFS; the content identifier is recorded by Ethereum smart contracts with modules to issue, verify, revoke and view; verification through MetaMask.",
     "Ethereum, Solidity, IPFS, MetaMask, content hashing",
     "Admin-centric; no DIDs or W3C VCs; conceptual framework with availability depending on IPFS pinning; no QR-based check."),
    ("O. S. Saleh, O. Ghazali, N. B. Idris, “A New Privacy Preserving Protocol for Academic Certificates on Hyperledger Fabric”",
     "Int. J. Advanced Computer Science and Applications (IJACSA), vol. 14, no. 2, 2023",
     "Decentralised Control Verification Privacy-Centered (DCVPC) protocol: each university gets a private channel, ledger access is restricted and the holder controls who may verify.",
     "Hyperledger Fabric (permissioned), channels, chaincode, access-control lists",
     "Verifiers must be admitted to the permissioned network; proof-of-concept without performance results; no QR or student wallet."),
    ("T. Rahman, S. I. Mouno, A. M. Raatul, A. K. al Azad, N. Mansoor, “Verifi-Chain: A Credentials Verifier using Blockchain and IPFS”",
     "Inventive Communication and Computational Technologies (ICICCT), Springer LNNS, 2023 (arXiv:2307.05797)",
     "Certificates are uploaded to a database, approved by an administrator, moved to IPFS, and their hash is written to an Ethereum contract; companies request access to view them.",
     "Ethereum smart contracts, IPFS, hashing",
     "Still depends on a central database and administrator; no issuer signature, revocation or role-based access."),
    ("R. A. Jaafar, S. N. Alsaad, M. N. Al-Kabi, “Educational Certificate Verification System: Enhancing Security and Authenticity using Ethereum Blockchain and IPFS”",
     "Al-Mustansiriyah Journal of Science, vol. 35, no. 1, 2024",
     "Solidity contracts store certificate details; files are kept on IPFS; a verifier scans a QR code that retrieves the record from Ethereum in real time.",
     "Ethereum (Ropsten testnet), Solidity, IPFS, QR codes",
     "Ropsten is deprecated; no DID or signed VC, so the verifier trusts the stored record; data on IPFS is not encrypted per student."),
    ("N. Chotikakamthorn, A. M. San, C. Sathitwiriyawong, “On-Chain Verifiable Credential with Applications in Education”",
     "ECTI Trans. Computer and Information Technology, vol. 18, no. 3, 2024",
     "A W3C VC is split into a reusable template and value arrays; full or partial on-chain issuance; a compact VC fingerprint fits in a QR on a paper certificate.",
     "Bitcoin testnet, W3C VC data model, QR codes",
     "Bitcoin's limited scripting leaves revocation as future work; small data capacity; no selective disclosure of single fields."),
    ("M. Fartitchou, I. Lamaakal, K. El Makkaoui, Z. El Allali, Y. Maleh, “BlockMEDC: Blockchain Smart Contracts System for Securing Moroccan Higher Education Digital Certificates”",
     "IEEE Access, 2025",
     "Role-based workflow (professor, dean, president, certification authority) in Solidity contracts to add institutions, issue and validate diplomas; documents on IPFS.",
     "Ethereum, Solidity, IPFS, role-based access control",
     "Institution-centric: students hold no DID or VC; personal data stays with the institution; no selective disclosure."),
    ("A. Birawinata, S. Sauda, “Self-Sovereign Identity Using WalletConnect for Issuing, Verifying, and Revoking Academic Credentials”",
     "Sinkron: Jurnal dan Penelitian Teknik Informatika, vol. 10, no. 4, 2026",
     "Passwordless WalletConnect login, did:ethr identities and W3C VC 2.0 credentials; only hashes and status on Sepolia; the QR links to a verification URL.",
     "Ethereum Sepolia, did:ethr, W3C VC 2.0, WalletConnect, MetaMask",
     "QR depends on the issuer's server; student data remains in the school database; no field-level disclosure."),
]

GAP = (
    "Table 2.1 shows that each system solves part of the problem. IPFS-based systems [1], [3], [4], [6] still keep the "
    "student data under an administrator, permissioned designs [2] shut out ordinary verifiers, and the SSI systems [5], [7] "
    "either lack revocation or keep the record in a server database. None stores the complete record on a public chain "
    "while keeping it private, and none lets a student prove a single field. Our system combines DIDs, signed VCs, an "
    "Ethereum registry with revocation, the full record encrypted on-chain with no database, per-field selective disclosure "
    "and QR verification, and it measures the cost of doing so."
)

SW = [
    ("Smart contracts", "Solidity 0.8.24, Hardhat 2 (compile, test, coverage, gas report)"),
    ("Blockchain network", "Ethereum Sepolia testnet (chain ID 11155111); local Hardhat node for testing"),
    ("Wallet", "MetaMask browser extension"),
    ("Identity and credentials", "did:ethr, ERC-1056 EthereumDIDRegistry, did-jwt 9, did-jwt-vc 5, ethr-did-resolver 14"),
    ("Cryptography", "keccak256, ES256K (secp256k1) signatures, tweetnacl 1.0.3 (X25519 + XSalsa20-Poly1305)"),
    ("Web application", "Next.js 14, React 18, ethers.js 6"),
    ("QR codes", "qrcode (generation); zxing-wasm and html5-qrcode (camera and image scanning)"),
    ("Explorer / node access", "Etherscan (verified source code), public Sepolia RPC endpoint"),
    ("Runtime", "Node.js 18 or later, any modern browser"),
]

CONTRACT_FUNCS = [
    ("IssuerRegistry", "addIssuer(address, name, did)", "onlyAdmin", "Approves a university and records its DID"),
    ("IssuerRegistry", "removeIssuer / transferAdmin", "onlyAdmin", "Withdraws approval; hands the admin role to a new wallet"),
    ("IssuerRegistry", "isActiveIssuer(address)", "view (free)", "Used by CredentialRegistry and by verifiers"),
    ("CredentialRegistry", "registerEncryptionKey(bytes32)", "any wallet", "Publishes the wallet's X25519 public key"),
    ("CredentialRegistry", "issue(hash, subjectHash, fieldsRoot, record)", "approved issuer", "Stores struct, encrypted record (≤ 4 KB) and indexes; rejects duplicates"),
    ("CredentialRegistry", "revoke(hash)", "original issuer only", "Sets revokedAt; emits CredentialRevoked"),
    ("CredentialRegistry", "verify(hash)", "view (free)", "exists, issuer, revoked, issuerActive, subjectHash"),
    ("CredentialRegistry", "getRecord / credentialsOf / credentialsIssuedBy", "view (free)", "Read the encrypted record and the per-student and per-issuer lists"),
    ("CredentialRegistry", "verifyField(hash, field, value, salt, proof)", "view (free)", "Checks a one-field Merkle proof against fieldsRoot"),
]

OPTIONS = [
    ("A. Plain text on-chain", "Name, roll no., CGPA as text", "Yes, forever on Etherscan", "Fails: public and cannot be erased", "Rejected"),
    ("B. Hash only (Review 2)", "64-byte fingerprint", "Nothing personal", "Strong, but a database is still needed", "Superseded"),
    ("C. Encrypted record + field commitments", "Whole signed credential (encrypted), hash, Merkle root", "Only ciphertext and hashes", "Good: only student and university can decrypt; deleting keys makes data unreadable", "Chosen"),
]

SEPOLIA = [
    ("issue() gas", "257,076", "5,246,524 (20.4×)"),
    ("revoke() gas", "42,372", "42,413"),
    ("issue() fee (Sepolia gas price ≈ 0.00088 gwei)", "-", "0.0000046 ETH"),
    ("issue() confirmation, median", "12.0 s", "18.3 s"),
    ("Verification, median", "167 ms", "424 ms"),
    ("Read + decrypt record from chain, median", "-", "283 ms"),
    ("verifyField() one-field proof, median", "-", "138 ms"),
    ("Bytes on-chain per credential", "64", "≈ 1,472"),
    ("Database needed", "Yes", "No"),
]

ACCURACY = [
    ("Genuine credentials accepted as VALID", "3/3"),
    ("Tampered credentials flagged TAMPERED", "20/20"),
    ("Forged-issuer credentials flagged UNKNOWN ISSUER", "5/5"),
    ("Revoked credentials flagged REVOKED", "2/2"),
]

ATTACK_TABLE = [
    ("Non-issuer wallet revokes 5 genuine credentials", "5/5 revoked in 94 ms (186,356 gas); verifier shows 5 REVOKED", "5/5 rejected with NotOriginalIssuer(); still 5 VALID"),
    ("Another approved university revokes", "Succeeds", "Rejected"),
    ("Event monitor (revoker ≠ issuer)", "5/5 flagged", "Not needed"),
    ("Dictionary attack on hidden CGPA", "Recovered 8.11 after 812 guesses (0.15 s)", "Not recovered in 1,001 guesses; proof still valid"),
]

REFS = [
    "S. A. Sultana, C. Rupa, R. P. Malleswari and T. R. Gadekallu, “IPFS-blockchain smart contracts based conceptual framework to reduce certificate frauds in the academic field,” Information, vol. 14, no. 8, Art. 446, 2023.",
    "O. S. Saleh, O. Ghazali and N. B. Idris, “A new privacy preserving protocol for academic certificates on Hyperledger Fabric,” Int. J. Advanced Computer Science and Applications, vol. 14, no. 2, 2023.",
    "T. Rahman, S. I. Mouno, A. M. Raatul, A. K. al Azad and N. Mansoor, “Verifi-Chain: A credentials verifier using blockchain and IPFS,” in Inventive Communication and Computational Technologies (ICICCT 2023), Springer LNNS, 2023; arXiv:2307.05797.",
    "R. A. Jaafar, S. N. Alsaad and M. N. Al-Kabi, “Educational certificate verification system: Enhancing security and authenticity using Ethereum blockchain and IPFS,” Al-Mustansiriyah Journal of Science, vol. 35, no. 1, pp. 78–87, 2024.",
    "N. Chotikakamthorn, A. M. San and C. Sathitwiriyawong, “On-chain verifiable credential with applications in education,” ECTI Trans. Computer and Information Technology, vol. 18, no. 3, pp. 342–355, 2024.",
    "M. Fartitchou, I. Lamaakal, K. El Makkaoui, Z. El Allali and Y. Maleh, “BlockMEDC: Blockchain smart contracts system for securing Moroccan higher education digital certificates,” IEEE Access, 2025, doi: 10.1109/ACCESS.2025.3546177.",
    "A. Birawinata and S. Sauda, “Self-sovereign identity using WalletConnect for issuing, verifying, and revoking academic credentials,” Sinkron: Jurnal dan Penelitian Teknik Informatika, vol. 10, no. 4, 2026, doi: 10.33395/sinkron.v10i4.16777.",
    "A. Rustemi, F. Dalipi, V. Atanasovski and A. Risteski, “A systematic literature review on blockchain-based systems for academic certificate verification,” IEEE Access, vol. 11, pp. 64679–64696, 2023.",
    "Government of India, “The Digital Personal Data Protection Act, 2023 (No. 22 of 2023),” Ministry of Law and Justice, 2023.",
    "W3C, “Decentralized Identifiers (DIDs) v1.0,” W3C Recommendation, 2022. [Online]. Available: https://www.w3.org/TR/did-core/",
    "W3C, “Verifiable Credentials Data Model v2.0,” W3C Recommendation, 2025. [Online]. Available: https://www.w3.org/TR/vc-data-model-2.0/",
    "P. Braendgaard and J. Torstensson, “ERC-1056: Ethereum lightweight identity,” Ethereum Improvement Proposals, 2018. [Online]. Available: https://eips.ethereum.org/EIPS/eip-1056",
    "OWASP Foundation, “OWASP Smart Contract Top 10 (SC01: Access Control Vulnerabilities),” 2025. [Online]. Available: https://owasp.org/www-project-smart-contract-top-10/",
    "D. J. Bernstein, T. Lange and P. Schwabe, “The security impact of a new cryptographic library (NaCl),” in Progress in Cryptology – LATINCRYPT 2012, Springer LNCS 7533, pp. 159–176, 2012.",
    "Ethereum Foundation, “Networks: Sepolia testnet,” ethereum.org documentation. [Online]. Available: https://ethereum.org/en/developers/docs/networks/",
]
