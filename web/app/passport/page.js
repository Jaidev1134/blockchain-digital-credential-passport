"use client";
import { useState } from "react";
import Link from "next/link";
import { config } from "@/lib/config";
import { connectWallet, getEncryptionKeys, writeCredentialRegistry, verifyLink, qrBase } from "@/lib/wallet";
import { readCredentialRegistry, loadCredentials, listForStudent, didFor, encodeDisclosure } from "@/lib/verify";
import { discloseField } from "@/lib/record";
import QrCard from "@/components/QrCard";
import StatusBadge from "@/components/StatusBadge";

const prettyError = (e) => (e?.code === "ACTION_REJECTED" ? "You rejected the request in your wallet." : e?.shortMessage || e?.message || String(e));
const LABEL = { name: "Name", rollNo: "Roll number", degree: "Degree", program: "Program", institution: "Institution", cgpa: "CGPA", graduationYear: "Graduation year" };

export default function PassportPage() {
  const [wallet, setWallet] = useState(null);
  const [keys, setKeys] = useState(null);
  const [keyOnChain, setKeyOnChain] = useState(null);
  const [creds, setCreds] = useState(null);
  const [error, setError] = useState("");
  const [copied, setCopied] = useState("");
  const [busy, setBusy] = useState("");
  const [share, setShare] = useState({}); // credentialHash -> selected field

  async function load(w, k) {
    const hashes = await listForStudent(w.address);
    setCreds(await loadCredentials(hashes, k.secretKey));
  }

  async function open() {
    setError("");
    try {
      setBusy("open");
      const w = await connectWallet();
      setWallet(w);
      const k = await getEncryptionKeys(w.signer); // free signature -> the key that opens your records
      setKeys(k);
      setKeyOnChain((await readCredentialRegistry().encryptionKeys(w.address)) === k.publicKeyHex);
      await load(w, k);
    } catch (e) {
      setError(prettyError(e));
    }
    setBusy("");
  }

  async function publishKey() {
    setError(""); setBusy("key");
    try {
      await (await writeCredentialRegistry(wallet.signer).registerEncryptionKey(keys.publicKeyHex)).wait();
      setKeyOnChain(true);
    } catch (e) {
      setError(prettyError(e));
    }
    setBusy("");
  }

  async function copy(text, id) {
    try { await navigator.clipboard.writeText(text); setCopied(id); setTimeout(() => setCopied(""), 1500); } catch {}
  }

  return (
    <>
      <h1>Student passport</h1>
      <p className="muted">Your credentials are stored on the blockchain, encrypted. Only your wallet (and the university that issued them) can open them. No database is involved.</p>

      <div className="card">
        {!wallet ? (
          <div className="row spread">
            <div><h3>Open my passport</h3><p className="muted small" style={{ margin: 0 }}>You will sign one free message. It creates the key that decrypts your records. No transaction and no gas.</p></div>
            <button className="btn" onClick={open} disabled={busy === "open"}>{busy === "open" ? "Opening…" : "Connect MetaMask"}</button>
          </div>
        ) : (
          <div>
            <div className="wallet"><span className="dot" /> <b>Signed in</b> <span className="mono">{wallet.address}</span></div>
            <p className="muted small" style={{ margin: "8px 0 0" }}>Your DID: <span className="mono">{didFor(wallet.address)}</span></p>
            {keys && (
              <div className="note">
                <b>Your encryption key</b> (public, safe to share): <span className="mono">{keys.publicKeyHex}</span>
                <div className="row" style={{ marginTop: 8 }}>
                  {keyOnChain
                    ? <span className="small">✓ Published on-chain. The university finds it automatically.</span>
                    : <button className="btn btn-sm" onClick={publishKey} disabled={busy === "key"}>{busy === "key" ? "Publishing…" : "Publish on-chain (needs a little test ETH)"}</button>}
                  <button className="btn btn-ghost btn-sm" onClick={() => copy(keys.publicKeyHex, "key")}>{copied === "key" ? "Copied" : "Copy key for the university"}</button>
                </div>
              </div>
            )}
          </div>
        )}
        {error && <p className="error">{error}</p>}
      </div>

      {creds && creds.length === 0 && (
        <div className="card"><h3>No credentials yet</h3><p className="muted">Nothing has been issued to this wallet on {config.networkName}. Give the university your wallet address and your encryption key above.</p></div>
      )}

      {creds?.map((c) => {
        if (c.locked) {
          return (
            <div className="card" key={c.credentialHash}>
              <div className="row spread"><h3>🔒 Encrypted credential</h3><StatusBadge status={c.status} /></div>
              <p className="muted small">This record ({c.recordBytes} bytes) cannot be opened with your key. Hash <span className="mono">{c.credentialHash}</span></p>
            </div>
          );
        }
        const link = verifyLink(c.jwt);
        const field = share[c.credentialHash] || "";
        const disclosure = field ? `${qrBase()}/verify#${encodeDisclosure(c.credentialHash, discloseField(c.fields, c.masterSalt, field))}` : "";
        return (
          <div className="card" key={c.credentialHash}>
            <div className="cred">
              <div>
                <div className="row spread"><h3>{c.fields.degree} · {c.fields.program}</h3><StatusBadge status={c.status} /></div>
                <table className="kv"><tbody>
                  <tr><th>Name</th><td>{c.fields.name}</td></tr>
                  <tr><th>Roll number</th><td>{c.fields.rollNo || "-"}</td></tr>
                  <tr><th>Institution</th><td>{c.fields.institution}</td></tr>
                  <tr><th>CGPA / Year</th><td>{c.fields.cgpa ?? "-"} · {c.fields.graduationYear ?? "-"}</td></tr>
                  <tr><th>Issued</th><td>{new Date(c.issuedAt * 1000).toLocaleString()}</td></tr>
                  <tr><th>Credential hash</th><td className="mono">{c.credentialHash}</td></tr>
                  <tr><th>Stored on-chain</th><td>{c.recordBytes.toLocaleString()} encrypted bytes, decrypted in your browser</td></tr>
                </tbody></table>
                <div className="row" style={{ marginTop: 12 }}>
                  <Link className="btn btn-sm" href={`/verify#${c.jwt}`}>Verify this credential</Link>
                  <button className="btn btn-ghost btn-sm" onClick={() => copy(link, c.credentialHash)}>{copied === c.credentialHash ? "Copied" : "Copy share link"}</button>
                </div>
                <label className="field" style={{ marginTop: 14 }}>
                  <span>Share only one field (selective disclosure)</span>
                  <select value={field} onChange={(e) => setShare((s) => ({ ...s, [c.credentialHash]: e.target.value }))}>
                    <option value="">Whole credential</option>
                    {Object.keys(c.fields).map((f) => <option key={f} value={f}>{LABEL[f] || f} only</option>)}
                  </select>
                </label>
                {field && (
                  <div className="row">
                    <Link className="btn btn-ghost btn-sm" href={disclosure.slice(qrBase().length)}>Check this proof</Link>
                    <button className="btn btn-ghost btn-sm" onClick={() => copy(disclosure, `f-${c.credentialHash}`)}>{copied === `f-${c.credentialHash}` ? "Copied" : "Copy proof link"}</button>
                  </div>
                )}
              </div>
              <QrCard value={field ? disclosure : link} size={260} filename={`credential-${c.credentialHash.slice(2, 10)}${field ? `-${field}` : ""}.png`} />
            </div>
          </div>
        );
      })}
    </>
  );
}
