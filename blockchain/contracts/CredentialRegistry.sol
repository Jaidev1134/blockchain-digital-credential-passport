// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import "./IssuerRegistry.sol";

/// @title CredentialRegistry (v2)
/// @notice Stores every issued credential on-chain:
///         - its fingerprint (keccak256 hash), issuer, timestamps and revocation status,
///         - the FULL student record, encrypted so only the student and the university can read it,
///         - a Merkle root of the record's fields, so a student can prove ONE field (e.g. CGPA)
///           without revealing the rest (selective disclosure).
///         Nothing readable about the student is public: only hashes and ciphertext.
contract CredentialRegistry {
    // 3 storage slots per credential:
    //   slot 0 -> issuer (20 bytes) + issuedAt (5 bytes) + revokedAt (5 bytes) = 30 bytes
    //   slot 1 -> subjectHash (32 bytes)
    //   slot 2 -> fieldsRoot (32 bytes)
    struct Credential {
        address issuer;       // wallet that issued it
        uint40 issuedAt;      // block timestamp of issue
        uint40 revokedAt;     // 0 = valid, otherwise block timestamp of revocation
        bytes32 subjectHash;  // keccak256 of the student's DID (not the DID itself)
        bytes32 fieldsRoot;   // Merkle root of keccak256(field, value, salt) for every field
    }

    uint256 public constant MAX_RECORD_BYTES = 4096;

    IssuerRegistry public immutable issuerRegistry;
    mapping(bytes32 => Credential) private credentials;          // slot 0: credentialHash => record
    uint256 public totalIssued;                                   // slot 1
    uint256 public totalRevoked;                                  // slot 2
    mapping(bytes32 => bytes) private encryptedRecords;           // slot 3: credentialHash => ciphertext
    mapping(bytes32 => bytes32[]) private subjectCredentials;     // slot 4: subjectHash => credential hashes
    mapping(address => bytes32[]) private issuerCredentials;      // slot 5: issuer => credential hashes
    mapping(address => bytes32) public encryptionKeys;            // slot 6: wallet => X25519 public key

    event CredentialIssued(bytes32 indexed credentialHash, address indexed issuer, bytes32 indexed subjectHash, uint256 recordBytes);
    event CredentialRevoked(bytes32 indexed credentialHash, address indexed issuer);
    event EncryptionKeyRegistered(address indexed owner, bytes32 publicKey);

    error NotActiveIssuer();
    error AlreadyIssued();
    error NotFound();
    error NotOriginalIssuer();
    error AlreadyRevoked();
    error EmptyRecord();
    error RecordTooLarge();
    error EmptyKey();

    constructor(IssuerRegistry registry) {
        issuerRegistry = registry;
    }

    /// @notice A wallet (student or university) publishes the public key others encrypt records to.
    function registerEncryptionKey(bytes32 publicKey) external {
        if (publicKey == bytes32(0)) revert EmptyKey();
        encryptionKeys[msg.sender] = publicKey;
        emit EncryptionKeyRegistered(msg.sender, publicKey);
    }

    /// @notice An approved issuer stores a credential: hash, field root and the encrypted full record.
    function issue(bytes32 credentialHash, bytes32 subjectHash, bytes32 fieldsRoot, bytes calldata encryptedRecord) external {
        if (!issuerRegistry.isActiveIssuer(msg.sender)) revert NotActiveIssuer();
        if (credentials[credentialHash].issuer != address(0)) revert AlreadyIssued();
        if (encryptedRecord.length == 0) revert EmptyRecord();
        if (encryptedRecord.length > MAX_RECORD_BYTES) revert RecordTooLarge();

        credentials[credentialHash] = Credential(msg.sender, uint40(block.timestamp), 0, subjectHash, fieldsRoot);
        encryptedRecords[credentialHash] = encryptedRecord;
        subjectCredentials[subjectHash].push(credentialHash);
        issuerCredentials[msg.sender].push(credentialHash);
        totalIssued++;
        emit CredentialIssued(credentialHash, msg.sender, subjectHash, encryptedRecord.length);
    }

    /// @notice Only the issuer that created a credential can revoke it.
    function revoke(bytes32 credentialHash) external {
        Credential storage c = credentials[credentialHash];
        if (c.issuer == address(0)) revert NotFound();
        if (c.issuer != msg.sender) revert NotOriginalIssuer();
        if (c.revokedAt != 0) revert AlreadyRevoked();

        c.revokedAt = uint40(block.timestamp);
        totalRevoked++;
        emit CredentialRevoked(credentialHash, msg.sender);
    }

    /// @notice Free (no gas) read used by verifiers.
    function verify(bytes32 credentialHash)
        external
        view
        returns (bool exists, address issuer, uint40 issuedAt, bool revoked, uint40 revokedAt, bool issuerActive, bytes32 subjectHash)
    {
        Credential memory c = credentials[credentialHash];
        exists = c.issuer != address(0);
        issuer = c.issuer;
        issuedAt = c.issuedAt;
        revoked = c.revokedAt != 0;
        revokedAt = c.revokedAt;
        issuerActive = exists && issuerRegistry.isActiveIssuer(c.issuer);
        subjectHash = c.subjectHash;
    }

    /// @notice The encrypted full record and the field root (free read).
    function getRecord(bytes32 credentialHash) external view returns (bytes32 fieldsRoot, bytes memory encryptedRecord) {
        return (credentials[credentialHash].fieldsRoot, encryptedRecords[credentialHash]);
    }

    /// @notice All credentials of one student (by hash of their DID). Replaces the database.
    function credentialsOf(bytes32 subjectHash) external view returns (bytes32[] memory) {
        return subjectCredentials[subjectHash];
    }

    /// @notice All credentials an issuer has created.
    function credentialsIssuedBy(address issuer) external view returns (bytes32[] memory) {
        return issuerCredentials[issuer];
    }

    /// @notice Selective disclosure: is `field = value` part of this credential?
    ///         leaf = keccak256(abi.encode(field, value, salt)); pairs are hashed in sorted order.
    function verifyField(bytes32 credentialHash, string calldata field, string calldata value, bytes32 salt, bytes32[] calldata proof)
        external
        view
        returns (bool)
    {
        bytes32 root = credentials[credentialHash].fieldsRoot;
        if (root == bytes32(0)) return false;
        bytes32 node = keccak256(abi.encode(field, value, salt));
        for (uint256 i = 0; i < proof.length; i++) {
            bytes32 p = proof[i];
            node = node < p ? keccak256(abi.encodePacked(node, p)) : keccak256(abi.encodePacked(p, node));
        }
        return node == root;
    }
}
