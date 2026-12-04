export const issuerRegistryAbi = [
  "function admin() view returns (address)",
  "function isActiveIssuer(address) view returns (bool)",
  "function getIssuer(address) view returns (tuple(string name, string did, bool active, uint40 addedAt))",
];

export const credentialRegistryAbi = [
  "function issue(bytes32 credentialHash, bytes32 subjectHash, bytes32 fieldsRoot, bytes encryptedRecord)",
  "function revoke(bytes32 credentialHash)",
  "function registerEncryptionKey(bytes32 publicKey)",
  "function encryptionKeys(address) view returns (bytes32)",
  "function verify(bytes32 credentialHash) view returns (bool exists, address issuer, uint40 issuedAt, bool revoked, uint40 revokedAt, bool issuerActive, bytes32 subjectHash)",
  "function getRecord(bytes32 credentialHash) view returns (bytes32 fieldsRoot, bytes encryptedRecord)",
  "function credentialsOf(bytes32 subjectHash) view returns (bytes32[])",
  "function credentialsIssuedBy(address issuer) view returns (bytes32[])",
  "function verifyField(bytes32 credentialHash, string field, string value, bytes32 salt, bytes32[] proof) view returns (bool)",
  "function totalIssued() view returns (uint256)",
  "function totalRevoked() view returns (uint256)",
];
