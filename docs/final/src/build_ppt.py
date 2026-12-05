import sys, copy, re
sys.path.insert(0, "../report")
import content as C
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.oxml.ns import qn
from lxml import etree
from PIL import Image

FIG = "/home/user/blockchain-digital-credential-passport/docs/final/figures/"
SERIF = "Times New Roman"; SANS = "Arial"
HEAD = RGBColor(0x4B, 0xAC, 0xC6); ROW1 = RGBColor(0xD2, 0xEA, 0xF1); ROW2 = RGBColor(0xB9, 0xDD, 0xE8)
BLACK = RGBColor(0, 0, 0); GREY = RGBColor(0x40, 0x40, 0x40)
RED = RGBColor(0xC0, 0x1F, 0x1F); GREEN = RGBColor(0x1E, 0x7B, 0x34)

prs = Presentation("../final/review2.pptx")
LAYOUT = prs.slides[1].slide_layout
# drop the old Review-2 slides
sldIdLst = prs.slides._sldIdLst
for sid in list(sldIdLst):
    prs.part.drop_rel(sid.get(qn("r:id"))); sldIdLst.remove(sid)

# box interior
BX, BY, BW, BH = 0.62, 1.42, 8.85, 5.35

def new_slide(title, size=28):
    s = prs.slides.add_slide(LAYOUT)
    for ph in list(s.placeholders):
        t = ph.placeholder_format.type
        if ph.placeholder_format.idx not in (0,) and "SLIDE_NUMBER" not in str(t):
            ph._element.getparent().remove(ph._element)
    tp = s.shapes.title
    tp.left, tp.top, tp.width, tp.height = Inches(1.25), Inches(0.4), Inches(7.5), Inches(0.85)
    tf = tp.text_frame; tf.clear(); tf.word_wrap = True
    p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
    r = p.add_run(); r.text = title; r.font.size = Pt(size); r.font.bold = True; r.font.name = SANS; r.font.color.rgb = BLACK
    # slide number field top-right, as in the template
    num = s.shapes.add_textbox(Inches(8.95), Inches(0.42), Inches(0.5), Inches(0.32))
    np_ = num.text_frame.paragraphs[0]; np_.alignment = PP_ALIGN.RIGHT
    fld = etree.SubElement(np_._p, qn("a:fld")); fld.set("id", "{4D4BEF01-CE66-4AAC-ADA1-8D39088A293C}"); fld.set("type", "slidenum")
    rpr = etree.SubElement(fld, qn("a:rPr")); rpr.set("lang", "en-US"); rpr.set("sz", "1400")
    lat = etree.SubElement(rpr, qn("a:latin")); lat.set("typeface", SANS)
    t = etree.SubElement(fld, qn("a:t")); t.text = str(len(prs.slides._sldIdLst))
    return s

def _bullet(p, char="•", level=0):
    pPr = p._p.get_or_add_pPr()
    marL = 285750 + level * 285750
    pPr.set("marL", str(marL)); pPr.set("indent", "-285750")
    for tag in ("a:buNone", "a:buChar", "a:buAutoNum"):
        for e in pPr.findall(qn(tag)): pPr.remove(e)
    bf = etree.SubElement(pPr, qn("a:buFont")); bf.set("typeface", SANS)
    bc = etree.SubElement(pPr, qn("a:buChar")); bc.set("char", char)

def _nobullet(p):
    pPr = p._p.get_or_add_pPr(); etree.SubElement(pPr, qn("a:buNone"))

def add_runs(p, text, size, color=BLACK, font=SERIF, bold=False, italic=False):
    # **bold** and `code` inline markup
    for part in re.split(r"(\*\*[^*]+\*\*|`[^`]+`)", text):
        if not part: continue
        r = p.add_run()
        if part.startswith("**"): r.text = part[2:-2]; r.font.bold = True
        elif part.startswith("`"): r.text = part[1:-1]; r.font.name = "Courier New"; r.font.size = Pt(size - 1); r.font.color.rgb = color; continue
        else: r.text = part; r.font.bold = bold
        r.font.size = Pt(size); r.font.name = font; r.font.italic = italic; r.font.color.rgb = color

def text(s, items, x=BX, y=BY, w=BW, h=BH, size=16, after=6, anchor=MSO_ANCHOR.TOP):
    """items: str (bullet), ('h', str) heading, ('p', str) plain, ('n', str) numbered-ish plain, ('s', str) sub-bullet"""
    tb = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame; tf.word_wrap = True; tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = Inches(0.08)
    first = True
    for it in items:
        p = tf.paragraphs[0] if first else tf.add_paragraph(); first = False
        kind, txt = (it if isinstance(it, tuple) else ("b", it))
        p.space_after = Pt(after)
        if kind == "h": add_runs(p, txt, size + 1, bold=True); _nobullet(p); p.space_before = Pt(4)
        elif kind == "p": add_runs(p, txt, size); _nobullet(p)
        elif kind == "s": add_runs(p, txt, size - 2); _bullet(p, "–", 1); p.space_after = Pt(2)
        else: add_runs(p, txt, size); _bullet(p)
    return tb

def image(s, path, x=BX, y=BY, w=BW, h=BH, caption=None):
    im = Image.open(FIG + path); ar = im.width / im.height
    ch = 0.32 if caption else 0
    hh = h - ch
    if w / hh > ar: iw, ih = hh * ar, hh
    else: iw, ih = w, w / ar
    ix = x + (w - iw) / 2
    s.shapes.add_picture(FIG + path, Inches(ix), Inches(y), Inches(iw), Inches(ih))
    if caption:
        tb = s.shapes.add_textbox(Inches(x), Inches(y + ih + 0.02), Inches(w), Inches(0.3))
        p = tb.text_frame.paragraphs[0]; p.alignment = PP_ALIGN.CENTER; tb.text_frame.word_wrap = True
        add_runs(p, caption, 12, color=GREY, italic=True)
    return y + ih + ch

def table(s, headers, rows, widths, x=None, y=BY + 0.05, size=12, head_size=None, row_h=0.3, first_bold=False):
    W = sum(widths); x = x if x is not None else BX + (BW - W) / 2
    shp = s.shapes.add_table(len(rows) + 1, len(headers), Inches(x), Inches(y), Inches(W), Inches(row_h * (len(rows) + 1)))
    t = shp.table
    tblPr = t._tbl.tblPr
    for k in ("firstRow", "bandRow"): tblPr.set(k, "0")
    sid = tblPr.find(qn("a:tableStyleId"))
    if sid is not None: tblPr.remove(sid)
    for i, wd in enumerate(widths): t.columns[i].width = Inches(wd)
    for r in range(len(rows) + 1):
        t.rows[r].height = Inches(row_h)
        for c in range(len(headers)):
            cell = t.cell(r, c)
            val = headers[c] if r == 0 else rows[r - 1][c]
            cell.fill.solid(); cell.fill.fore_color.rgb = HEAD if r == 0 else (ROW1 if r % 2 else ROW2)
            cell.margin_left = cell.margin_right = Inches(0.06); cell.margin_top = cell.margin_bottom = Inches(0.03)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE if r == 0 else MSO_ANCHOR.TOP
            tf = cell.text_frame; tf.word_wrap = True
            lines = val if isinstance(val, list) else [val]
            for li, ln in enumerate(lines):
                p = tf.paragraphs[0] if li == 0 else tf.add_paragraph()
                if r == 0:
                    p.alignment = PP_ALIGN.CENTER
                    add_runs(p, ln, head_size or size, color=RGBColor(255, 255, 255), font=SANS, bold=True)
                else:
                    it = isinstance(ln, tuple)
                    add_runs(p, ln[1] if it else ln, size, italic=it, bold=(first_bold and c == 0))
            # white cell borders like the edge deck
            tcPr = cell._tc.get_or_add_tcPr()
            for side in ("a:lnL", "a:lnR", "a:lnT", "a:lnB"):
                ln = etree.SubElement(tcPr, qn(side)); ln.set("w", "12700")
                sf = etree.SubElement(ln, qn("a:solidFill")); c_ = etree.SubElement(sf, qn("a:srgbClr")); c_.set("val", "FFFFFF")
            # schema order: borders must precede fill
            fill = tcPr.find(qn("a:solidFill"))
            if fill is not None: tcPr.remove(fill); tcPr.append(fill)
    return shp

def notes(s, txt): s.notes_slide.notes_text_frame.text = txt

# ================= 1. Title
s = new_slide("", 20)
s.shapes.title.text_frame.paragraphs[0].runs[0].text = ""
tb = s.shapes.add_textbox(Inches(0.8), Inches(1.65), Inches(8.4), Inches(1.3)); tb.text_frame.word_wrap = True
p = tb.text_frame.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
add_runs(p, "Blockchain-Based Digital Credential Passport Using DID, Encrypted On-Chain Records and QR Verification", 22, font=SERIF, bold=True)
tb = s.shapes.add_textbox(Inches(0.8), Inches(2.95), Inches(8.4), Inches(0.4))
p = tb.text_frame.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
add_runs(p, "Blockchain and its Applications (23CSE335) – End-Semester Review", 15, color=GREY, italic=True)
table(s, ["S.No", "Reg.No", "Name of the Student", "Branch"],
      [("1", "BL.EN.U4CSE23211", "BANDARU RAM JAYADEEP", "CSE"), ("2", "BL.EN.U4CSE23214", "BULLE MANOGNA", "CSE"), ("3", "BL.EN.U4CSE23223", "JAIDEV SHARMA", "CSE")],
      [0.7, 2.2, 3.4, 0.9], y=3.55, size=13, row_h=0.36)
tb = s.shapes.add_textbox(Inches(0.9), Inches(5.35), Inches(8.2), Inches(1.0)); tb.text_frame.word_wrap = True
p = tb.text_frame.paragraphs[0]; add_runs(p, "**Guided by:** Ms. Shalini Tiwari, Department of Computer Science and Engineering", 15)
p = tb.text_frame.add_paragraph(); add_runs(p, "Amrita School of Computing, Bengaluru", 15)
notes(s, "Introduce the team and the project title.")

# ================= 2. Abstract
s = new_slide("Abstract")
text(s, [
    "Academic certificates are still verified by e-mail, phone calls or agencies; PDF and paper copies are easy to forge.",
    "We built a **Digital Credential Passport** on the **Ethereum Sepolia** blockchain: approved universities issue a W3C Verifiable Credential bound to the student’s decentralized identifier (did:ethr).",
    "The **whole student record is stored on-chain, encrypted** (no database): only the student and the university can decrypt it; a Merkle root of salted field hashes allows sharing one field, e.g. CGPA.",
    "An employer scans a **QR code** and gets Valid, Tampered, Unknown issuer or Revoked in **under half a second, free**.",
    "Measured on Sepolia: issue = 5.25 M gas, 18 s; verify = 424 ms. All test credentials classified correctly. An **injected access-control attack** was analysed and fixed.",
], size=16, after=8)

# ================= 3. Problem statement
s = new_slide("Problem Statement")
text(s, [
    ("p", "Verifying a student’s academic credentials today is slow, manual and easy to defeat:"),
    "Paper and PDF certificates can be forged or edited.",
    "Employers e-mail universities or pay background-check agencies; it takes days.",
    "Students depend on the issuing institution for every check and hold no portable record.",
    "A central database is a single point of failure, and revoked certificates are hard to detect.",
    "Putting student data on a public blockchain in plain text would expose it forever (conflicts with India’s DPDP Act, 2023).",
    ("h", "Goal: let anyone confirm a credential’s authenticity, issuer and revocation status in seconds by scanning a QR code, while keeping the record private and with no database."),
], size=16, after=7)

# ================= 4-7. Literature survey (2 papers per slide)
def split_title(t):
    m = re.match(r"(.*?),?\s*“(.*?)”?,?\s*$", t)
    return (m.group(1), m.group(2).rstrip("”,")) if m else ("", t)
lit = list(C.LIT)
for k in range(0, len(lit), 2):
    s = new_slide("Literature Survey")
    rows = []
    for j, (title, venue, meth, tools, lim) in enumerate(lit[k:k + 2]):
        a, t = split_title(title)
        rows.append((str(k + j + 1), [a, "“" + t + "”", ("i", venue)], meth, tools, lim))
    table(s, ["S.No", "Authors, title & (journal / conference, year)", "Methodology adopted", "Blockchain tools & techniques", "Limitations"],
          rows, [0.5, 2.75, 2.4, 1.6, 2.35], x=0.2, y=1.3, size=13, head_size=12, row_h=0.45)
    notes(s, "For each paper: venue and year under the title, then methodology, blockchain tools and limitations.")

# ================= 8. Research gap
s = new_slide("Research Gap")
table(s, ["Existing approach", "Strength", "Limitation"], [
    ("IPFS + Ethereum hash [1], [3], [4], [6]", "Tamper-evident files", "Data still under an administrator / database"),
    ("Permissioned Hyperledger [2]", "Private by design", "Ordinary verifiers shut out"),
    ("DID / VC (SSI) systems [5], [7]", "Student-owned identity", "No revocation, or record kept on a server"),
    ("Review 2 (our hash-only version)", "Cheap: 64 bytes on-chain", "Student data still in a database"),
    ("**Our system**", "**Full record on-chain, encrypted; DID + VC; revocation; QR**", "**Higher issue gas (measured)**"),
], [2.6, 3.0, 3.0], y=1.55, size=13, row_h=0.42)
text(s, [("p", "**Gap:** no surveyed system keeps the complete record on a public chain without a database while keeping it private, and none lets a student prove a single field (e.g. CGPA) on-chain.")],
     y=4.95, h=1.6, size=15)

# ================= 9. Objectives
s = new_slide("Objectives")
text(s, [
    "Deploy smart contracts on Ethereum Sepolia that approve issuers and issue, revoke and verify credentials.",
    "Issue W3C Verifiable Credentials signed with did:ethr identities.",
    "Store the complete student record on-chain, encrypted for the student and the university only, with no database.",
    "Let a student prove one field (for example the CGPA) without revealing the others, and verify by QR with no wallet or gas.",
    "Inject a security attack, analyse its effect and show the fix; measure gas, time and detection accuracy.",
], size=17, after=12)

# ================= 10. Architecture
s = new_slide("System Architecture")
image(s, "fig-architecture.png", x=0.55, y=1.35, w=9.0, h=5.5, caption="Fig. 1: Entities, web app, MetaMask and the three smart contracts (solid = transaction, dashed = free read)")
notes(s, "① admin approves university in IssuerRegistry. ② university fills form. ③ MetaMask sends issue() to CredentialRegistry, which checks isActiveIssuer. ④⑤ student publishes encryption key and reads/decrypts. ⑥⑦ QR to employer. ⑧ resolve issuer DID in ERC-1056 registry. ⑨ verify()/verifyField() free reads.")

# ================= 11. Communication flow
s = new_slide("Communication Flow Among Entities", 26)
image(s, "fig-communication-flow.png", x=0.55, y=1.35, w=9.0, h=5.5, caption="Fig. 2: Sequence of messages in four phases: issue, open passport, verify, revoke")

# ================= 12. Verification flowchart
s = new_slide("Verification Flowchart")
image(s, "fig-verification-flowchart.png", x=0.6, y=1.4, w=8.9, h=5.4, caption="Fig. 3: Verifier decisions → Valid / Tampered / Unknown issuer / Revoked")

# ================= 13. Smart contracts
s = new_slide("Smart Contracts (Solidity 0.8.24)", 26)
rows = [(a, f"`{b}`", c_) for a, b, c_, _ in C.CONTRACT_FUNCS]
table(s, ["Contract", "Function", "Who can call"], rows, [2.1, 4.6, 1.9], y=1.45, size=12, row_h=0.4)
text(s, [("p", "Custom errors (`NotActiveIssuer`, `NotOriginalIssuer`, `AlreadyIssued`) and events (`CredentialIssued`, `CredentialRevoked`) give an on-chain audit trail.")],
     y=5.75, h=0.9, size=14)

# ================= 14. Code: issue() and revoke()
s = new_slide("Core Contract Code", 26)
code = """function issue(bytes32 credentialHash, bytes32 subjectHash,
               bytes32 fieldsRoot, bytes calldata encryptedRecord) external {
  if (!issuerRegistry.isActiveIssuer(msg.sender)) revert NotActiveIssuer();
  if (credentials[credentialHash].issuer != address(0)) revert AlreadyIssued();
  if (encryptedRecord.length > MAX_RECORD_BYTES) revert RecordTooLarge();
  credentials[credentialHash] = Credential(msg.sender, uint40(block.timestamp),
                                           0, subjectHash, fieldsRoot);
  encryptedRecords[credentialHash] = encryptedRecord;   // full record, encrypted
  subjectCredentials[subjectHash].push(credentialHash); // replaces the database
  emit CredentialIssued(credentialHash, msg.sender, subjectHash, encryptedRecord.length);
}

function revoke(bytes32 credentialHash) external {
  Credential storage c = credentials[credentialHash];
  if (c.issuer == address(0)) revert NotFound();
  if (c.issuer != msg.sender) revert NotOriginalIssuer();  // access control
  if (c.revokedAt != 0) revert AlreadyRevoked();
  c.revokedAt = uint40(block.timestamp);
  emit CredentialRevoked(credentialHash, msg.sender);
}"""
bg = s.shapes.add_shape(1, Inches(0.7), Inches(1.45), Inches(8.7), Inches(5.2))
bg.fill.solid(); bg.fill.fore_color.rgb = RGBColor(0xF3, 0xF6, 0xFA); bg.line.color.rgb = RGBColor(0xC8, 0xD3, 0xE0)
tb = s.shapes.add_textbox(Inches(0.78), Inches(1.5), Inches(8.55), Inches(5.1)); tf = tb.text_frame; tf.word_wrap = True
for i, ln in enumerate(code.split("\n")):
    p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
    cm = ln.find("//")
    segs = [(ln[:cm], None), (ln[cm:], GREEN)] if cm >= 0 else [(ln, None)]
    for seg, col in segs:
        r = p.add_run(); r.text = seg; r.font.name = "Courier New"; r.font.size = Pt(11.5)
        r.font.color.rgb = col or RGBColor(0x1F, 0x2A, 0x44)
notes(s, "Explain line by line: only an approved issuer can call issue; duplicates rejected; the encrypted record and indexes are stored; revoke checks the original issuer - the line removed in the attack demo.")

# ================= 15. Option A/B/C
s = new_slide("Where Does the Student Data Live?", 26)
table(s, ["Option", "On-chain content", "Readable by anyone?", "Privacy", "Decision"], C.OPTIONS, [1.9, 2.0, 1.45, 2.3, 1.05], y=1.5, size=12, row_h=0.5)
text(s, [("p", "We chose **Option C**: the whole signed credential is stored on-chain, encrypted with tweetnacl (X25519 + XSalsa20-Poly1305) for the student and the university. The on-chain indexes `credentialsOf` and `credentialsIssuedBy` replace the database.")],
     y=4.9, h=1.7, size=15)

# ================= 16. On-chain storage & encryption
s = new_slide("On-Chain Storage and Encryption", 26)
image(s, "fig-onchain-storage.png", x=0.6, y=1.4, w=8.9, h=3.75, caption="Fig. 4: What one credential occupies in contract storage")
text(s, [
    "Key = keccak256(MetaMask signature of a fixed message) → X25519 key pair; no new password.",
    "Random content key encrypts the JWT (secretbox); the key is wrapped for each recipient (box).",
    "Etherscan shows only ciphertext: ≈ 1.5 KB per credential.",
], y=5.3, h=1.45, size=14, after=3)

# ================= 17. Selective disclosure
s = new_slide("Selective Disclosure with a Merkle Tree", 26)
image(s, "fig-selective-disclosure.png", x=0.6, y=1.4, w=8.9, h=3.9, caption="Fig. 5: Salted field leaves and the fieldsRoot signed into the credential")
text(s, [
    "Leaf = `keccak256(abi.encode(field, value, salt))`; pairs hashed in sorted order → `fieldsRoot`.",
    "To share only the CGPA: send value + salt + 3 sibling hashes; `verifyField()` recomputes the root on-chain (free).",
], y=5.45, h=1.3, size=14, after=3)

# ================= 18. Wallet connection
s = new_slide("Wallet Connection (MetaMask + ethers.js)", 24)
text(s, [
    ("h", "Steps in web/lib/wallet.js"),
    "`eth_requestAccounts` – user approves the site and shares the address.",
    "`wallet_switchEthereumChain` → Sepolia (chain ID 11155111).",
    "Time-limited **login signature** proves to the signing service that the caller is an approved issuer.",
    "**Key-derivation signature** of a fixed message → the wallet’s X25519 encryption key (same every time).",
    "Transactions (`issue`, `revoke`, `registerEncryptionKey`) are signed in MetaMask and sent via ethers.js v6; reads use a public RPC, so a verifier needs **no wallet and no gas**.",
    ("h", "Identity: did:ethr:sepolia:0x… resolved through the ERC-1056 registry 0x03d5…3818"),
], size=15, after=6)

# ================= 19. Tools
s = new_slide("Blockchain Tools and Technologies", 26)
table(s, ["Layer", "Software / version"], C.SW, [2.4, 6.2], y=1.5, size=13, row_h=0.46, first_bold=True)

# ================= 20. Deployment
s = new_slide("Deployment on Ethereum Sepolia", 26)
table(s, ["Item", "Value"], [
    ("Network", "Ethereum Sepolia testnet, chain ID 11155111"),
    ("IssuerRegistry", "0x611339d833Ce8A8BCC6282A3F2fa74823CA5a27b"),
    ("CredentialRegistry", "0x0e0e1DB769c88A3c518b49bdF4422350b2068Cbd"),
    ("DID registry (ERC-1056)", "0x03d5003bf0e79C5F5223588F347ebA39AfbC3818"),
    ("Deploy gas", "IssuerRegistry 4,090,917; CredentialRegistry 5,970,247"),
    ("Source code", "Verified on Etherscan"),
], [2.5, 6.1], y=1.6, size=13, row_h=0.5, first_bold=True)
text(s, [("p", "Pages: `/issuer` (issue, correct, revoke), `/passport` (student decrypts, makes QR), `/verify` (scan or upload a QR).")], y=5.4, h=1.2, size=15)

# ================= 21-22. Screenshots
s = new_slide("Output: Student Passport and One-Field Proof", 22)
image(s, "shot-pair-passport-proof.png", x=0.6, y=1.45, w=8.9, h=5.3, caption="Student shares only the CGPA (left); verifier proves it on-chain (right)")
s = new_slide("Output: Valid vs Tampered Credential", 24)
image(s, "shot-pair-valid-tampered.png", x=0.6, y=1.45, w=8.9, h=5.3, caption="Genuine credential → Valid (left); CGPA edited to 9.99 → Tampered (right)")

# ================= 23. Attack injection
s = new_slide("Security Attack Injection: Unauthorized Revocation", 20)
image(s, "fig-attack.png", x=0.6, y=1.4, w=8.9, h=4.25)
text(s, [
    "**Injected:** `VulnerableCredentialRegistry` = our contract with the original-issuer check removed from `revoke()` (broken access control, OWASP SC01).",
    "**Effect:** a wallet that is not a university revoked **5/5** genuine credentials in 94 ms; every employer would see real graduates as Revoked.",
], y=5.7, h=1.1, size=13, after=3)

# ================= 24. Attack analysis & resolution
s = new_slide("Attack Analysis and Resolution Plan", 24)
table(s, ["Attack", "Vulnerable version", "Our contract / scheme"], C.ATTACK_TABLE, [2.5, 3.1, 3.0], y=1.45, size=12, row_h=0.45)
text(s, [
    ("h", "Resolution plan"),
    "Keep the per-record owner check `c.issuer == msg.sender` + regression tests (4 attack tests).",
    "Monitor `CredentialRevoked` events: alert when revoker ≠ issuer (5/5 flagged).",
    "Move the admin to a multi-signature wallet via `transferAdmin`; audit before mainnet.",
    "Privacy attack: salted leaves stop dictionary guessing of hidden fields.",
], y=4.35, h=2.4, size=14, after=3)

# ================= 25. Attack terminal
s = new_slide("Attack Demo Output (Hardhat)", 26)
image(s, "fig-attack-terminal.png", x=0.6, y=1.4, w=8.9, h=5.35, caption="scripts/attack-demo.js: vulnerable vs real contract")

# ================= 26. Metrics table
s = new_slide("Results: Performance on Sepolia", 26)
table(s, ["Metric (Sepolia, 5 runs)", "v1: hash only", "v2: full encrypted record"], C.SEPOLIA, [4.0, 1.9, 2.7], y=1.45, size=13, row_h=0.45)
text(s, [("p", "Accuracy: genuine 3/3, tampered 20/20, forged issuer 5/5, revoked 2/2 classified correctly.")], y=6.0, h=0.7, size=15)

# ================= 27. Charts
s = new_slide("Results: Gas and Time", 26)
image(s, "chart-gas.png", x=0.6, y=1.5, w=4.35, h=4.6)
image(s, "chart-time.png", x=5.1, y=1.5, w=4.35, h=4.6)
text(s, [("p", "Storing the full record costs ≈ 20× the gas of a hash (one-time, at issue); verification – the frequent operation – stays free at 424 ms.")], y=5.8, h=0.95, size=14)

# ================= 28. Testing
s = new_slide("System Testing", 28)
table(s, ["Group", "Tests", "What is checked"], [
    ("IssuerRegistry, admin hand-over", "7", "add/remove issuers, non-admins blocked, duplicates rejected"),
    ("Issue, revoke, verify", "8", "unapproved issuer rejected, only original issuer revokes"),
    ("Full record, disclosure, storage", "8", "record + indexes stored, size limits, encryption round-trip, proofs"),
    ("Security attack", "4", "vulnerable copy attackable; real contract blocks it"),
], [2.8, 0.8, 5.0], y=1.5, size=13, row_h=0.5)
text(s, [
    "**27/27 Hardhat unit tests pass**, 100% line coverage of the production contracts.",
    "Playwright end-to-end test with a test wallet: issue → decrypt → CGPA proof → tamper → revoke → phone layout (12/12).",
    "Correct flow 4/4; 50/50 dense QR images decoded on upload.",
], y=4.35, h=2.4, size=15, after=6)

# ================= 29. Conclusion
s = new_slide("Conclusion")
text(s, [
    "Built and deployed a Digital Credential Passport on Ethereum Sepolia with DID-signed W3C Verifiable Credentials.",
    "The complete record lives on-chain in encrypted form: no database, no public personal data.",
    "Students open records with their wallet and share a QR or a single field; employers verify in < 0.5 s for free.",
    "Injected attacks showed that the access-control check and salting protect the system.",
    "Every test credential was classified correctly.",
], size=17, after=10)

# ================= 30. Limitations & Future scope
s = new_slide("Limitations and Future Scope", 26)
text(s, [
    ("h", "Limitations"),
    "Writing the full record costs ≈ 20× the gas of a hash – expensive on Ethereum mainnet.",
    "A student who loses their wallet cannot open their copy; the admin is a single key.",
    "Screens and attack demo were run on a local chain; metrics on Sepolia.",
    ("h", "Future Scope"),
    "Deploy on an Ethereum layer-2 to cut fees; batch issuing for a whole class.",
    "Multi-signature admin, key rotation and social recovery.",
    "Zero-knowledge proofs such as “CGPA ≥ 8.0” without revealing the value.",
], size=16, after=6)

# ================= 31-32. References
refs = [f"[{i+1}] {r}" for i, r in enumerate(C.REFS)]
for chunk in (refs[:8], refs[8:]):
    s = new_slide("References")
    text(s, [("p", r) for r in chunk], size=12, after=6)

# ================= 33. Thank you
s = new_slide("")
tb = s.shapes.add_textbox(Inches(0.8), Inches(3.4), Inches(8.4), Inches(1.0))
p = tb.text_frame.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
add_runs(p, "THANK YOU", 40)

prs.save(sys.argv[1])
print("slides", len(prs.slides))
