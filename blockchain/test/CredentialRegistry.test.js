const { expect } = require("chai");
const { ethers } = require("hardhat");
const { loadFixture, time } = require("@nomicfoundation/hardhat-toolbox/network-helpers");

const h = (s) => ethers.keccak256(ethers.toUtf8Bytes(s));
const ROOT = h("fields root");
const RECORD = "0x01abcdef";
const record = require("../lib/record");

describe("Credential Passport contracts", function () {
  async function deployFixture() {
    const [admin, university, otherUniversity, outsider] = await ethers.getSigners();

    const issuerRegistry = await ethers.deployContract("IssuerRegistry");
    const credentialRegistry = await ethers.deployContract("CredentialRegistry", [await issuerRegistry.getAddress()]);

    await issuerRegistry.addIssuer(university.address, "Amrita Vishwa Vidyapeetham", `did:ethr:0x7a69:${university.address}`);
    await issuerRegistry.addIssuer(otherUniversity.address, "Other University", `did:ethr:0x7a69:${otherUniversity.address}`);

    const credHash = h("signed.credential.jwt");
    const subjectHash = h("did:ethr:0x7a69:0xStudent");
    return { admin, university, otherUniversity, outsider, issuerRegistry, credentialRegistry, credHash, subjectHash };
  }

  describe("IssuerRegistry", function () {
    it("sets the deployer as admin", async function () {
      const { issuerRegistry, admin } = await loadFixture(deployFixture);
      expect(await issuerRegistry.admin()).to.equal(admin.address);
    });

    it("stores issuer details and emits IssuerAdded", async function () {
      const { issuerRegistry, outsider } = await loadFixture(deployFixture);
      await expect(issuerRegistry.addIssuer(outsider.address, "New College", "did:ethr:x"))
        .to.emit(issuerRegistry, "IssuerAdded")
        .withArgs(outsider.address, "New College", "did:ethr:x");
      const issuer = await issuerRegistry.getIssuer(outsider.address);
      expect(issuer.name).to.equal("New College");
      expect(issuer.active).to.equal(true);
    });

    it("blocks non-admins from adding issuers", async function () {
      const { issuerRegistry, outsider } = await loadFixture(deployFixture);
      await expect(issuerRegistry.connect(outsider).addIssuer(outsider.address, "Fake", "did"))
        .to.be.revertedWithCustomError(issuerRegistry, "NotAdmin");
    });

    it("rejects adding an issuer twice", async function () {
      const { issuerRegistry, university } = await loadFixture(deployFixture);
      await expect(issuerRegistry.addIssuer(university.address, "Again", "did"))
        .to.be.revertedWithCustomError(issuerRegistry, "AlreadyActive");
    });

    it("lets the admin remove an issuer", async function () {
      const { issuerRegistry, university } = await loadFixture(deployFixture);
      await expect(issuerRegistry.removeIssuer(university.address))
        .to.emit(issuerRegistry, "IssuerRemoved").withArgs(university.address);
      expect(await issuerRegistry.isActiveIssuer(university.address)).to.equal(false);
      await expect(issuerRegistry.removeIssuer(university.address))
        .to.be.revertedWithCustomError(issuerRegistry, "NotActive");
    });
  });

  describe("Admin hand-over", function () {
    it("lets the admin transfer the role and locks out the old admin", async function () {
      const { issuerRegistry, admin, outsider } = await loadFixture(deployFixture);
      await expect(issuerRegistry.transferAdmin(outsider.address))
        .to.emit(issuerRegistry, "AdminTransferred").withArgs(admin.address, outsider.address);
      expect(await issuerRegistry.admin()).to.equal(outsider.address);
      await expect(issuerRegistry.addIssuer(admin.address, "x", "y")).to.be.revertedWithCustomError(issuerRegistry, "NotAdmin");
      await issuerRegistry.connect(outsider).addIssuer(admin.address, "x", "y");
    });

    it("rejects the zero address and non-admin callers", async function () {
      const { issuerRegistry, outsider } = await loadFixture(deployFixture);
      await expect(issuerRegistry.transferAdmin(ethers.ZeroAddress)).to.be.revertedWithCustomError(issuerRegistry, "ZeroAddress");
      await expect(issuerRegistry.connect(outsider).transferAdmin(outsider.address)).to.be.revertedWithCustomError(issuerRegistry, "NotAdmin");
    });
  });

  describe("Issuing", function () {
    it("anchors a credential hash and emits CredentialIssued", async function () {
      const { credentialRegistry, university, credHash, subjectHash } = await loadFixture(deployFixture);
      await expect(credentialRegistry.connect(university).issue(credHash, subjectHash, ROOT, RECORD))
        .to.emit(credentialRegistry, "CredentialIssued")
        .withArgs(credHash, university.address, subjectHash, 4);

      const r = await credentialRegistry.verify(credHash);
      expect(r.exists).to.equal(true);
      expect(r.issuer).to.equal(university.address);
      expect(r.revoked).to.equal(false);
      expect(r.issuerActive).to.equal(true);
      expect(r.subjectHash).to.equal(subjectHash);
      expect(await credentialRegistry.totalIssued()).to.equal(1n);
    });

    it("rejects issuers that are not approved", async function () {
      const { credentialRegistry, outsider, credHash, subjectHash } = await loadFixture(deployFixture);
      await expect(credentialRegistry.connect(outsider).issue(credHash, subjectHash, ROOT, RECORD))
        .to.be.revertedWithCustomError(credentialRegistry, "NotActiveIssuer");
    });

    it("rejects issuing the same credential twice", async function () {
      const { credentialRegistry, university, otherUniversity, credHash, subjectHash } = await loadFixture(deployFixture);
      await credentialRegistry.connect(university).issue(credHash, subjectHash, ROOT, RECORD);
      await expect(credentialRegistry.connect(otherUniversity).issue(credHash, subjectHash, ROOT, RECORD))
        .to.be.revertedWithCustomError(credentialRegistry, "AlreadyIssued");
    });
  });

  describe("Revoking", function () {
    it("lets the original issuer revoke and records the time", async function () {
      const { credentialRegistry, university, credHash, subjectHash } = await loadFixture(deployFixture);
      await credentialRegistry.connect(university).issue(credHash, subjectHash, ROOT, RECORD);
      await time.increase(60);
      await expect(credentialRegistry.connect(university).revoke(credHash))
        .to.emit(credentialRegistry, "CredentialRevoked").withArgs(credHash, university.address);

      const r = await credentialRegistry.verify(credHash);
      expect(r.revoked).to.equal(true);
      expect(r.revokedAt).to.be.greaterThan(r.issuedAt);
      expect(await credentialRegistry.totalRevoked()).to.equal(1n);
    });

    it("blocks other issuers from revoking", async function () {
      const { credentialRegistry, university, otherUniversity, credHash, subjectHash } = await loadFixture(deployFixture);
      await credentialRegistry.connect(university).issue(credHash, subjectHash, ROOT, RECORD);
      await expect(credentialRegistry.connect(otherUniversity).revoke(credHash))
        .to.be.revertedWithCustomError(credentialRegistry, "NotOriginalIssuer");
    });

    it("rejects revoking unknown or already revoked credentials", async function () {
      const { credentialRegistry, university, credHash, subjectHash } = await loadFixture(deployFixture);
      await expect(credentialRegistry.connect(university).revoke(credHash))
        .to.be.revertedWithCustomError(credentialRegistry, "NotFound");
      await credentialRegistry.connect(university).issue(credHash, subjectHash, ROOT, RECORD);
      await credentialRegistry.connect(university).revoke(credHash);
      await expect(credentialRegistry.connect(university).revoke(credHash))
        .to.be.revertedWithCustomError(credentialRegistry, "AlreadyRevoked");
    });
  });

  describe("Verifying", function () {
    it("returns exists=false for unknown hashes", async function () {
      const { credentialRegistry } = await loadFixture(deployFixture);
      const r = await credentialRegistry.verify(h("never issued"));
      expect(r.exists).to.equal(false);
      expect(r.issuerActive).to.equal(false);
    });

    it("flags credentials whose issuer was later removed", async function () {
      const { issuerRegistry, credentialRegistry, university, credHash, subjectHash } = await loadFixture(deployFixture);
      await credentialRegistry.connect(university).issue(credHash, subjectHash, ROOT, RECORD);
      await issuerRegistry.removeIssuer(university.address);
      const r = await credentialRegistry.verify(credHash);
      expect(r.exists).to.equal(true);
      expect(r.issuerActive).to.equal(false);
    });
  });

  describe("Full record on-chain (v2)", function () {
    it("stores the encrypted record and field root, readable with getRecord", async function () {
      const { credentialRegistry, university, credHash, subjectHash } = await loadFixture(deployFixture);
      await credentialRegistry.connect(university).issue(credHash, subjectHash, ROOT, RECORD);
      const [root, rec] = await credentialRegistry.getRecord(credHash);
      expect(root).to.equal(ROOT);
      expect(rec).to.equal(RECORD);
    });

    it("indexes credentials by student and by issuer (replaces the database)", async function () {
      const { credentialRegistry, university, otherUniversity, subjectHash } = await loadFixture(deployFixture);
      await credentialRegistry.connect(university).issue(h("a"), subjectHash, ROOT, RECORD);
      await credentialRegistry.connect(otherUniversity).issue(h("b"), subjectHash, ROOT, RECORD);
      await credentialRegistry.connect(university).issue(h("c"), h("other student"), ROOT, RECORD);
      expect(await credentialRegistry.credentialsOf(subjectHash)).to.deep.equal([h("a"), h("b")]);
      expect(await credentialRegistry.credentialsIssuedBy(university.address)).to.deep.equal([h("a"), h("c")]);
    });

    it("rejects empty and oversized records", async function () {
      const { credentialRegistry, university, credHash, subjectHash } = await loadFixture(deployFixture);
      await expect(credentialRegistry.connect(university).issue(credHash, subjectHash, ROOT, "0x"))
        .to.be.revertedWithCustomError(credentialRegistry, "EmptyRecord");
      await expect(credentialRegistry.connect(university).issue(credHash, subjectHash, ROOT, "0x" + "ab".repeat(4097)))
        .to.be.revertedWithCustomError(credentialRegistry, "RecordTooLarge");
    });

    it("lets a wallet register its encryption public key", async function () {
      const { credentialRegistry, outsider } = await loadFixture(deployFixture);
      const pk = h("public key");
      await expect(credentialRegistry.connect(outsider).registerEncryptionKey(pk))
        .to.emit(credentialRegistry, "EncryptionKeyRegistered").withArgs(outsider.address, pk);
      expect(await credentialRegistry.encryptionKeys(outsider.address)).to.equal(pk);
      await expect(credentialRegistry.registerEncryptionKey(ethers.ZeroHash))
        .to.be.revertedWithCustomError(credentialRegistry, "EmptyKey");
    });

    it("round-trips a real encrypted record for the student and the issuer only", async function () {
      const { credentialRegistry, university, outsider, credHash, subjectHash } = await loadFixture(deployFixture);
      const studentKp = await record.keyPairFromWallet(outsider);
      const issuerKp = await record.keyPairFromWallet(university);
      expect(record.publicKeyHex(await record.keyPairFromWallet(outsider))).to.equal(record.publicKeyHex(studentKp)); // deterministic
      const data = { v: 1, jwt: "header.payload.signature", masterSalt: h("salt") };
      const enc = record.encryptRecord(data, [record.publicKeyHex(studentKp), record.publicKeyHex(issuerKp)]);
      await credentialRegistry.connect(university).issue(credHash, subjectHash, ROOT, enc);
      const [, stored] = await credentialRegistry.getRecord(credHash);
      expect(record.decryptRecord(stored, studentKp.secretKey)).to.deep.equal(data);
      expect(record.decryptRecord(stored, issuerKp.secretKey)).to.deep.equal(data);
      const stranger = await record.keyPairFromWallet((await ethers.getSigners())[5]);
      expect(record.decryptRecord(stored, stranger.secretKey)).to.equal(null);
    });
  });

  describe("Selective disclosure (verifyField)", function () {
    const fields = { name: "Ram", rollNo: "BL.EN.U4CSE23211", degree: "B.Tech", program: "CSE", institution: "Amrita", cgpa: "8.11", graduationYear: 2027 };

    async function issuedWithTree() {
      const f = await loadFixture(deployFixture);
      const tree = record.buildFieldTree(fields);
      await f.credentialRegistry.connect(f.university).issue(f.credHash, f.subjectHash, tree.root, RECORD);
      return { ...f, tree };
    }

    it("proves every single field on-chain and off-chain", async function () {
      const { credentialRegistry, credHash, tree } = await issuedWithTree();
      for (const name of Object.keys(fields)) {
        const d = record.discloseField(fields, tree.masterSalt, name);
        expect(record.checkFieldProof(d, tree.root)).to.equal(true);
        expect(await credentialRegistry.verifyField(credHash, d.field, d.value, d.salt, d.proof)).to.equal(true);
      }
    });

    it("rejects an edited value, a wrong salt and an unknown credential", async function () {
      const { credentialRegistry, credHash, tree } = await issuedWithTree();
      const d = record.discloseField(fields, tree.masterSalt, "cgpa");
      expect(await credentialRegistry.verifyField(credHash, "cgpa", "9.90", d.salt, d.proof)).to.equal(false);
      expect(await credentialRegistry.verifyField(credHash, "cgpa", d.value, h("guess"), d.proof)).to.equal(false);
      expect(await credentialRegistry.verifyField(h("nope"), "cgpa", d.value, d.salt, d.proof)).to.equal(false);
      expect(record.checkFieldProof({ ...d, value: "9.90" }, tree.root)).to.equal(false);
    });
  });

  describe("Storage layout (used by the storage demo)", function () {
    it("packs issuer, issuedAt and revokedAt into one slot, then subjectHash and fieldsRoot", async function () {
      const { credentialRegistry, university, credHash, subjectHash } = await loadFixture(deployFixture);
      await credentialRegistry.connect(university).issue(credHash, subjectHash, ROOT, RECORD);
      const addr = await credentialRegistry.getAddress();
      const base = BigInt(ethers.keccak256(ethers.AbiCoder.defaultAbiCoder().encode(["bytes32", "uint256"], [credHash, 0])));
      const slot0 = await ethers.provider.getStorage(addr, base);
      const slot1 = await ethers.provider.getStorage(addr, base + 1n);
      expect(ethers.getAddress("0x" + slot0.slice(-40))).to.equal(university.address);
      expect(slot1).to.equal(subjectHash);
      expect(await ethers.provider.getStorage(addr, base + 2n)).to.equal(ROOT);
      expect(await ethers.provider.getStorage(addr, 1)).to.equal(ethers.toBeHex(1, 32)); // totalIssued
    });
  });
});
