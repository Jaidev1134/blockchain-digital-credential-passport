// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import "../IssuerRegistry.sol";

/// @title VulnerableCredentialRegistry  -- DELIBERATELY INSECURE, FOR THE ATTACK DEMO ONLY
/// @notice A copy of CredentialRegistry's issue/revoke/verify logic with ONE injected bug:
///         revoke() does not check who is calling it (broken access control,
///         SWC-105 / OWASP Smart Contract Top 10 "SC01: Access Control").
///         Any wallet can therefore revoke any student's genuine credential.
///         Used by scripts/attack-demo.js and test/Attack.test.js. Never deploy this for real use.
contract VulnerableCredentialRegistry {
    struct Credential {
        address issuer;
        uint40 issuedAt;
        uint40 revokedAt;
        bytes32 subjectHash;
        bytes32 fieldsRoot;
    }

    IssuerRegistry public immutable issuerRegistry;
    mapping(bytes32 => Credential) private credentials;
    uint256 public totalIssued;
    uint256 public totalRevoked;

    event CredentialIssued(bytes32 indexed credentialHash, address indexed issuer, bytes32 indexed subjectHash, uint256 recordBytes);
    event CredentialRevoked(bytes32 indexed credentialHash, address indexed issuer);

    error NotActiveIssuer();
    error AlreadyIssued();
    error NotFound();
    error AlreadyRevoked();

    constructor(IssuerRegistry registry) {
        issuerRegistry = registry;
    }

    function issue(bytes32 credentialHash, bytes32 subjectHash, bytes32 fieldsRoot, bytes calldata encryptedRecord) external {
        if (!issuerRegistry.isActiveIssuer(msg.sender)) revert NotActiveIssuer();
        if (credentials[credentialHash].issuer != address(0)) revert AlreadyIssued();
        credentials[credentialHash] = Credential(msg.sender, uint40(block.timestamp), 0, subjectHash, fieldsRoot);
        totalIssued++;
        emit CredentialIssued(credentialHash, msg.sender, subjectHash, encryptedRecord.length);
    }

    /// @dev INJECTED VULNERABILITY: the line
    ///        if (c.issuer != msg.sender) revert NotOriginalIssuer();
    ///      from the real contract is missing, so msg.sender is never checked.
    function revoke(bytes32 credentialHash) external {
        Credential storage c = credentials[credentialHash];
        if (c.issuer == address(0)) revert NotFound();
        if (c.revokedAt != 0) revert AlreadyRevoked();
        c.revokedAt = uint40(block.timestamp);
        totalRevoked++;
        emit CredentialRevoked(credentialHash, msg.sender);
    }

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
}
