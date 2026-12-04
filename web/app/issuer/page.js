"use client";
import { useCallback, useState } from "react";
import { ethers } from "ethers";
import Link from "next/link";
import { config, txUrl } from "@/lib/config";
import { connectWallet, getAuthHeader, getEncryptionKeys, writeCredentialRegistry, verifyLink } from "@/lib/wallet";
import { getIssuerInfo, readCredentialRegistry, loadCredentials, listForIssuer, addressFromDid, STATUS } from "@/lib/verify";
import { encryptRecord } from "@/lib/record";
import QrCard from "@/components/QrCard";
import StatusBadge from "@/components/StatusBadge";

const STEPS = ["Sign in with your wallet", "University signs the credential", "Encrypt the full record for the student and the university", "Confirm the transaction in MetaMask", "Waiting for the blockchain to confirm"];
const FIX_STEP = "Revoke the old credential (second MetaMask confirmation)";
const isKey = (k) => /^0x[0-9a-fA-F]{64}$/.test(k || "") && !/^0x0{64}$/.test(k);
const prettyError = (e) => (e?.code === "ACTION_REJECTED" ? "You rejected the request in your wallet." : e?.shortMessage || e?.reason || e?.message || String(e));

const emptyForm = { studentAddress: "", studentKey: "", studentName: "", rollNo: "", degree: "B.Tech", program: "Computer Science and Engineering", institution: "", cgpa: "", graduationYear: "2027" };

export default function IssuerPage() {
  const [wallet, setWallet] = useState(null);
  const [info, setInfo] = useState(null);
  const [form, setForm] = useState(emptyForm);
  const [step, setStep] = useState(0);
  const [result, setResult] = useState(null);
  const [list, setList] = useState([]);
  const [error, setError] = useState("");
  const [busyHash, setBusyHash] = useState("");
  const [keyState, setKeyState] = useState({ registered: null, busy: false });
  const [studentKeyFound, setStudentKeyFound] = useState(null);
  const [correcting, setCorrecting] = useState(null); // the credential being corrected: { credentialHash, fields }
  const set = (k) => (e) => setForm((f) => ({ ...f, [k]: e.target.value }));

  // The list comes from the blockchain (credentialsIssuedBy) and is decrypted with the university's key.
  const refresh = useCallback(async (w) => {
    try {
      const keys = await getEncryptionKeys(w.signer);
      setList(await loadCredentials(await listForIssuer(w.address), keys.secretKey));
    } catch (e) {
      setError(prettyError(e));
    }
  }, []);

  async function checkKey(w) {
    const keys = await getEncryptionKeys(w.signer);
    const onChain = await readCredentialRegistry().encryptionKeys(w.address);
    setKeyState({ registered: onChain === keys.publicKeyHex, busy: false });
  }

  async function registerKey() {
    setError(""); setKeyState((k) => ({ ...k, busy: true }));
    try {
      const keys = await getEncryptionKeys(wallet.signer);
      await (await writeCredentialRegistry(wallet.signer).registerEncryptionKey(keys.publicKeyHex)).wait();
      await checkKey(wallet);
    } catch (e) {
      setError(prettyError(e)); setKeyState((k) => ({ ...k, busy: false }));
    }
  }

  async function connect() {
    setError("");
    try {
      const w = await connectWallet();
      setWallet(w);
      const i = await getIssuerInfo(w.address);
      setInfo(i);
      if (i?.active) {
        setForm((f) => ({ ...f, institution: f.institution || i.name }));
        await checkKey(w);
        refresh(w);
      }
    } catch (e) {
      setError(prettyError(e));
    }
  }

  // When a student address is entered, look up the encryption key they published on-chain.
  async function lookupStudentKey(address) {
    setStudentKeyFound(null);
    if (!ethers.isAddress(address)) return;
    try {
      const k = await readCredentialRegistry().encryptionKeys(address);
      if (isKey(k)) { setForm((f) => ({ ...f, studentKey: k })); setStudentKeyFound(true); } else setStudentKeyFound(false);
    } catch {}
  }

  async function issue(e) {
    e.preventDefault();
    setError(""); setResult(null);
    const started = performance.now();
    try {
      if (!isKey(form.studentKey)) throw new Error("The student's encryption key is missing. Ask the student to open their passport and publish or copy their key.");
      setStep(1);
      const auth = await getAuthHeader(wallet.signer);
      setStep(2);
      const res = await fetch("/api/sign", { method: "POST", headers: { "content-type": "application/json", "x-wallet-auth": auth }, body: JSON.stringify(form) });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error);
      setStep(3);
      const myKeys = await getEncryptionKeys(wallet.signer);
      const encrypted = encryptRecord({ v: 1, jwt: data.jwt, masterSalt: data.masterSalt }, [form.studentKey, myKeys.publicKeyHex]);
      setStep(4);
      const tx = await writeCredentialRegistry(wallet.signer).issue(data.credentialHash, data.subjectHash, data.fieldsRoot, encrypted);
      setStep(5);
      const t0 = performance.now();
      const rc = await tx.wait();
      const confirmMs = Math.round(performance.now() - t0);
      let replaced = null;
      if (correcting) {
        setStep(6);
        try {
          const rtx = await (await writeCredentialRegistry(wallet.signer).revoke(correcting.credentialHash)).wait();
          replaced = { credentialHash: correcting.credentialHash, txHash: rtx.hash, changes: changedFields(correcting.fields, data) };
          setCorrecting(null);
        } catch (re) {
          // The new credential is already on-chain; keep "correcting" so the clerk can revoke the old one from the list.
          replaced = { credentialHash: correcting.credentialHash, failed: prettyError(re) };
        }
      }
      setResult({ ...data, replaced, recordBytes: ethers.dataLength(encrypted), txHash: rc.hash, block: rc.blockNumber, gasUsed: rc.gasUsed.toString(), fee: ethers.formatEther(rc.gasUsed * rc.gasPrice), confirmMs, totalMs: Math.round(performance.now() - started) });
      setStep(0);
      refresh(wallet);
    } catch (err) {
      setError(prettyError(err));
      setStep(0);
    }
  }

  // Data on the blockchain cannot be edited. A correction = issue a new credential with the fixed data,
  // then revoke the old one, so only the corrected version verifies as VALID.
  function startCorrection(c) {
    setError(""); setResult(null);
    let address = "";
    try { address = addressFromDid(c.subjectDid); } catch {}
    setForm({
      ...emptyForm,
      studentAddress: address,
      studentName: c.fields.name || "",
      rollNo: c.fields.rollNo || "",
      degree: c.fields.degree || "",
      program: c.fields.program || "",
      institution: c.fields.institution || "",
      cgpa: c.fields.cgpa ?? "",
      graduationYear: String(c.fields.graduationYear ?? ""),
    });
    setCorrecting({ credentialHash: c.credentialHash, fields: c.fields });
    lookupStudentKey(address);
    setTimeout(() => document.getElementById("issue-form")?.scrollIntoView({ behavior: "smooth" }), 0);
  }

  function cancelCorrection() {
    setCorrecting(null);
    setForm((f) => ({ ...emptyForm, institution: info?.name || f.institution }));
    setStudentKeyFound(null);
  }

  async function revoke(hash) {
    setError(""); setBusyHash(hash);
    try {
      const tx = await writeCredentialRegistry(wallet.signer).revoke(hash);
      await tx.wait();
      await refresh(wallet);
    } catch (err) {
      setError(prettyError(err));
    }
    setBusyHash("");
  }

  const approved = info?.active;
  const steps = correcting ? [...STEPS, FIX_STEP] : STEPS;

  // Which fields differ between the old record and the newly signed one (for the result card).
  function changedFields(oldFields, data) {
    const now = { name: form.studentName, rollNo: form.rollNo, degree: form.degree, program: form.program, institution: form.institution, cgpa: form.cgpa, graduationYear: form.graduationYear };
    return Object.keys(now).filter((k) => String(oldFields[k] ?? "").trim() !== String(now[k] ?? "").trim()).map((k) => ({ field: k, from: oldFields[k] ?? "-", to: now[k] || "-" }));
  }

  return (
    <>
      <h1>University portal</h1>
      <p className="muted">Issue a signed credential and store the full record on the blockchain, encrypted so only the student and the university can read it. Only wallets approved in the IssuerRegistry can do this.</p>

      <div className="card">
        {!wallet ? (
          <div className="row spread">
            <div><h3>1. Connect the university wallet</h3><p className="muted small" style={{ margin: 0 }}>MetaMask on the {config.networkName} network.</p></div>
            <button className="btn" onClick={connect}>Connect MetaMask</button>
          </div>
        ) : (
          <div className="wallet">
            <span className="dot" /> <b>Connected</b> <span className="mono">{wallet.address}</span>
            {approved
              ? <><StatusBadge status="VALID" /> <span>Approved issuer: <b>{info.name}</b></span></>
              : <><StatusBadge status="UNKNOWN_ISSUER" /> <span className="muted small">This wallet is not approved yet. The admin must run <code>add-issuer</code>.</span></>}
          </div>
        )}
        {wallet && approved && keyState.registered === false && (
          <div className="note">
            The university has not published its encryption key on-chain yet. It is needed so the university can always open the records it stores.
            <div style={{ marginTop: 8 }}><button className="btn btn-sm" onClick={registerKey} disabled={keyState.busy}>{keyState.busy ? "Publishing…" : "Publish encryption key (one transaction)"}</button></div>
          </div>
        )}
        {error && <p className="error">{error}</p>}
      </div>

      {wallet && approved && (
        <form className="card" id="issue-form" onSubmit={issue}>
          <h3>{correcting ? "2. Correct a credential" : "2. Create a credential"}</h3>
          {correcting && (
            <div className="note">
              Correcting <span className="mono">{correcting.credentialHash.slice(0, 14)}…</span>. Records on the blockchain can never be edited, so this
              <b> issues a new credential</b> with the fixed details and then <b>revokes the old one</b>. MetaMask will ask you to confirm two transactions.
              The old QR will then show <b>Revoked</b>; the student gets a new QR.
              <div style={{ marginTop: 8 }}><button type="button" className="btn btn-ghost btn-sm" onClick={cancelCorrection}>Cancel correction</button></div>
            </div>
          )}
          <div className="form-grid">
            <label className="field"><span>Student name</span><input type="text" required value={form.studentName} onChange={set("studentName")} placeholder="Full name" /></label>
            <label className="field"><span>Roll number</span><input type="text" value={form.rollNo} onChange={set("rollNo")} placeholder="BL.EN.U4CSE23…" /></label>
            <label className="field"><span>Degree</span><input type="text" value={form.degree} onChange={set("degree")} /></label>
            <label className="field"><span>Program</span><input type="text" value={form.program} onChange={set("program")} /></label>
            <label className="field"><span>Institution</span><input type="text" value={form.institution} onChange={set("institution")} /></label>
            <label className="field"><span>CGPA</span><input type="text" value={form.cgpa} onChange={set("cgpa")} placeholder="8.11" /></label>
            <label className="field"><span>Graduation year</span><input type="number" value={form.graduationYear} onChange={set("graduationYear")} /></label>
            <label className="field"><span>Student wallet address (becomes their DID)</span>
              <input type="text" required value={form.studentAddress} onChange={(e) => { set("studentAddress")(e); lookupStudentKey(e.target.value.trim()); }} placeholder="0x…" />
            </label>
            <label className="field"><span>Student encryption key {studentKeyFound === true ? "(found on-chain ✓)" : studentKeyFound === false ? "(not on-chain: paste it from the student's passport)" : ""}</span>
              <input type="text" required value={form.studentKey} onChange={set("studentKey")} placeholder="0x… (64 hex characters)" />
            </label>
          </div>
          <div className="row" style={{ marginBottom: 14 }}>
            <button type="button" className="btn btn-ghost btn-sm" onClick={() => { setForm((f) => ({ ...f, studentAddress: wallet.address })); lookupStudentKey(wallet.address); }}>Use my connected address</button>
          </div>
          <button className="btn" disabled={step > 0}>{step > 0 ? "Working…" : correcting ? "Issue corrected credential & revoke the old one" : "Sign, encrypt & store on blockchain"}</button>
          {step > 0 && (
            <ol className="progress">
              {steps.map((s, i) => <li key={s} className={i + 1 < step ? "done" : i + 1 === step ? "now" : ""}>{i + 1 < step ? "✓ " : i + 1 === step ? "→ " : "· "}{s}</li>)}
            </ol>
          )}
        </form>
      )}

      {result && (
        <div className="card">
          <div className="row spread"><h3>{result.replaced ? "Corrected credential issued" : "Credential issued"}</h3><StatusBadge status="VALID" /></div>
          {result.replaced && (result.replaced.failed ? (
            <p className="error">The new credential is on-chain, but revoking the old one failed ({result.replaced.failed}). Revoke <span className="mono">{result.replaced.credentialHash.slice(0, 14)}…</span> from the list below.</p>
          ) : (
            <div className="note">
              Old credential <span className="mono">{result.replaced.credentialHash.slice(0, 14)}…</span> revoked
              {txUrl(result.replaced.txHash) && <> (<a href={txUrl(result.replaced.txHash)} target="_blank" rel="noreferrer">transaction</a>)</>}. Its QR now verifies as <b>Revoked</b>.
              {result.replaced.changes.length > 0 && <div style={{ marginTop: 6 }}>Changed: {result.replaced.changes.map((c) => <span key={c.field} className="mono"> {c.field}: {String(c.from)} → {String(c.to)};</span>)}</div>}
              <div className="small muted" style={{ marginTop: 6 }}>Give the student the new QR below.</div>
            </div>
          ))}
          <div className="cred">
            <table className="kv"><tbody>
              <tr><th>Transaction</th><td className="mono">{txUrl(result.txHash) ? <a href={txUrl(result.txHash)} target="_blank" rel="noreferrer">{result.txHash}</a> : result.txHash}</td></tr>
              <tr><th>Block</th><td>{result.block}</td></tr>
              <tr><th>Gas used</th><td>{Number(result.gasUsed).toLocaleString()}</td></tr>
              <tr><th>Fee</th><td>{result.fee} ETH</td></tr>
              <tr><th>Confirmation time</th><td>{result.confirmMs} ms</td></tr>
              <tr><th>Credential hash (on-chain)</th><td className="mono">{result.credentialHash}</td></tr>
              <tr><th>Encrypted record (on-chain)</th><td>{result.recordBytes.toLocaleString()} bytes, readable only by the student and the university</td></tr>
              <tr><th>Fields Merkle root (on-chain)</th><td className="mono">{result.fieldsRoot}</td></tr>
              <tr><th>Student DID</th><td className="mono">{result.studentDid}</td></tr>
              <tr><th>Verify link</th><td><Link className="link" href={`/verify#${result.jwt}`}>Open in verifier</Link></td></tr>
            </tbody></table>
            <QrCard value={verifyLink(result.jwt)} size={280} filename="credential-qr.png" />
          </div>
        </div>
      )}

      {wallet && approved && (
        <div className="card">
          <div className="row spread"><h3>Issued credentials (read from the blockchain)</h3><button className="btn btn-ghost btn-sm" onClick={() => refresh(wallet)}>Refresh</button></div>
          {list.length === 0 ? <p className="muted">Nothing issued yet.</p> : (
            <div className="table-wrap"><table className="list">
              <thead><tr><th>Student</th><th>Degree</th><th>Issued</th><th>Status</th><th></th></tr></thead>
              <tbody>{list.map((c) => (
                <tr key={c.credentialHash}>
                  <td><b>{c.locked ? "🔒 Encrypted" : c.fields.name}</b><br /><span className="mono muted">{c.credentialHash.slice(0, 14)}…</span></td>
                  <td>{c.locked ? "-" : c.fields.degree}<br /><span className="muted small">{c.locked ? `${c.recordBytes} bytes` : `CGPA ${c.fields.cgpa ?? "-"}`}</span></td>
                  <td className="small">{new Date(c.issuedAt * 1000).toLocaleString()}</td>
                  <td><StatusBadge status={c.status} /></td>
                  <td><div className="row">
                    {!c.locked && <Link className="btn btn-ghost btn-sm" href={`/verify#${c.jwt}`}>Verify</Link>}
                    {c.status === STATUS.VALID && !c.locked && <button className="btn btn-ghost btn-sm" disabled={step > 0} onClick={() => startCorrection(c)}>Correct</button>}
                    {c.status === STATUS.VALID && <button className="btn btn-danger btn-sm" disabled={busyHash === c.credentialHash} onClick={() => revoke(c.credentialHash)}>{busyHash === c.credentialHash ? "Revoking…" : "Revoke"}</button>}
                  </div></td>
                </tr>
              ))}</tbody>
            </table></div>
          )}
        </div>
      )}
    </>
  );
}
