// The injected vulnerability (VulnerableCredentialRegistry) versus the real CredentialRegistry.
const { expect } = require("chai");
const { ethers } = require("hardhat");

describe("Security attack: unauthorized revocation", function () {
  async function deploy() {
    const [admin, university, attacker, otherUniversity] = await ethers.getSigners();
    const issuers = await (await ethers.getContractFactory("IssuerRegistry")).deploy();
    await issuers.addIssuer(university.address, "University", "did:ethr:0x7a69:" + university.address);
    await issuers.addIssuer(otherUniversity.address, "Other", "did:ethr:0x7a69:" + otherUniversity.address);
    const real = await (await ethers.getContractFactory("CredentialRegistry")).deploy(await issuers.getAddress());
    const vulnerable = await (await ethers.getContractFactory("VulnerableCredentialRegistry")).deploy(await issuers.getAddress());
    const hash = ethers.id("credential"), subject = ethers.id("did:ethr:student"), root = ethers.id("root");
    await real.connect(university).issue(hash, subject, root, "0x01");
    await vulnerable.connect(university).issue(hash, subject, root, "0x01");
    return { real, vulnerable, university, attacker, otherUniversity, hash };
  }

  it("vulnerable version: any wallet can revoke a genuine credential", async function () {
    const { vulnerable, attacker, hash } = await deploy();
    await expect(vulnerable.connect(attacker).revoke(hash)).to.emit(vulnerable, "CredentialRevoked").withArgs(hash, attacker.address);
    expect((await vulnerable.verify(hash)).revoked).to.equal(true);
  });

  it("real contract: a non-issuer wallet is rejected", async function () {
    const { real, attacker, hash } = await deploy();
    await expect(real.connect(attacker).revoke(hash)).to.be.revertedWithCustomError(real, "NotOriginalIssuer");
    expect((await real.verify(hash)).revoked).to.equal(false);
  });

  it("real contract: a different approved university is rejected too", async function () {
    const { real, otherUniversity, hash } = await deploy();
    await expect(real.connect(otherUniversity).revoke(hash)).to.be.revertedWithCustomError(real, "NotOriginalIssuer");
  });

  it("real contract: the original university can still revoke", async function () {
    const { real, university, hash } = await deploy();
    await expect(real.connect(university).revoke(hash)).to.emit(real, "CredentialRevoked").withArgs(hash, university.address);
  });
});
