from docx.shared import Twips
from docx.enum.text import WD_TAB_ALIGNMENT
import copy, json, re, sys
from docx import Document
from docx.shared import Pt, Inches, RGBColor, Emu
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement, parse_xml
sys.path.insert(0, "/tmp/claude-0/s/120795345353/scratchpad/report")
from content import *

TPL = "/tmp/claude-0/s/120795345353/scratchpad/final/inner.docx"
FIG = "/home/user/blockchain-digital-credential-passport/docs/final/figures/"
OUT = sys.argv[1]
PAGES = json.load(open(sys.argv[2])) if len(sys.argv) > 2 else {}
FONT = "Times New Roman"

doc = Document(TPL)
body = doc.element.body
tpl_paras = list(doc.paragraphs)
cover_src = [copy.deepcopy(tpl_paras[i]._p) for i in range(0, 17)]
ack_src = [copy.deepcopy(tpl_paras[i]._p) for i in range(17, 23)]
final_sect = copy.deepcopy(body.sectPr)
for el in list(body):
    body.remove(el)

# ---------- numbering: fresh numbered lists ----------
numbering = doc.part.numbering_part.element
def new_num(abstract_id):
    ids = [int(n.get(qn("w:numId"))) for n in numbering.findall(qn("w:num"))]
    nid = max(ids) + 1
    num = parse_xml(f'<w:num xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" w:numId="{nid}"><w:abstractNumId w:val="{abstract_id}"/>'
                    f'<w:lvlOverride w:ilvl="0"><w:startOverride w:val="1"/></w:lvlOverride></w:num>')
    numbering.append(num)
    return nid

# ---------- low-level helpers ----------
def add_p():
    p = OxmlElement("w:p"); body.append(p)
    from docx.text.paragraph import Paragraph
    return Paragraph(p, doc._body)

def runs(p, text, size=12, bold=False, italic=False, color=None, font=FONT):
    for part in re.split(r"(\*\*[^*]+\*\*|\*[^*]+\*|`[^`]+`)", text):
        if not part: continue
        b, i, f = bold, italic, font
        if part.startswith("**"): part, b = part[2:-2], True
        elif part.startswith("*"): part, i = part[1:-1], True
        elif part.startswith("`"): part, f = part[1:-1], "Courier New"
        r = p.add_run(part); r.bold = b; r.italic = i
        r.font.size = Pt(size if f == FONT else size - 1); r.font.name = f
        r._r.get_or_add_rPr().get_or_add_rFonts().set(qn("w:eastAsia"), f)
        if color: r.font.color.rgb = RGBColor.from_string(color)
    return p

def fmt(p, align="both", before=0, after=6, line=1.5, keep=False, indent=None, first=None):
    pf = p.paragraph_format
    pf.alignment = {"both": WD_ALIGN_PARAGRAPH.JUSTIFY, "center": WD_ALIGN_PARAGRAPH.CENTER, "left": WD_ALIGN_PARAGRAPH.LEFT, "right": WD_ALIGN_PARAGRAPH.RIGHT}[align]
    pf.space_before = Pt(before); pf.space_after = Pt(after); pf.line_spacing = line
    if keep: pf.keep_with_next = True
    if indent is not None: pf.left_indent = Inches(indent)
    if first is not None: pf.first_line_indent = Inches(first)
    return p

def para(text, **kw):
    size = kw.pop("size", 12); bold = kw.pop("bold", False); italic = kw.pop("italic", False)
    return fmt(runs(add_p(), text, size, bold, italic), **kw)

def h2(text): return para(text, size=14, bold=True, align="left", before=10, after=4, keep=True, line=1.15)
def h3(text): return para(text, size=12, bold=True, align="left", before=6, after=2, keep=True, line=1.15)

def bullets(items, num=1, size=12):
    for it in items:
        p = add_p(); runs(p, it, size)
        fmt(p, after=2, line=1.4)
        pPr = p._p.get_or_add_pPr()
        numPr = parse_xml(f'<w:numPr xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:ilvl w:val="0"/><w:numId w:val="{num}"/></w:numPr>')
        pPr.insert(0, numPr)

def numbered(items):
    bullets(items, num=new_num(0))

def page_break():
    p = add_p(); p.add_run().add_break(WD_BREAK.PAGE)

FIGS, TABS = [], []
def figure(path, caption, width=5.7, height=None):
    p = add_p(); fmt(p, align="center", before=6, after=2, line=1.0, keep=True)
    r = p.add_run()
    if height: r.add_picture(FIG + path, height=Inches(height))
    else: r.add_picture(FIG + path, width=Inches(width))
    n = f"{CH}.{sum(1 for f in FIGS if f[0].startswith(f'{CH}.')) + 1}"
    FIGS.append((n, caption))
    para(f"**Fig. {n}** {caption}", size=11, align="center", after=8, line=1.0)

def table(headers, rows, widths, caption, size=10, header_fill="DCE6F2"):
    n = f"{CH}.{sum(1 for t in TABS if t[0].startswith(f'{CH}.')) + 1}"
    TABS.append((n, caption))
    para(f"**Table {n}** {caption}", size=11, align="center", before=4, after=3, line=1.0, keep=True)
    t = doc.add_table(rows=1 + len(rows), cols=len(headers))
    body.append(t._tbl)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    tblPr = t._tbl.tblPr
    borders = parse_xml('<w:tblBorders xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">' +
        "".join(f'<w:{e} w:val="single" w:sz="4" w:space="0" w:color="808080"/>' for e in ("top", "left", "bottom", "right", "insideH", "insideV")) + "</w:tblBorders>")
    tblPr.append(borders)
    lay = OxmlElement("w:tblLayout"); lay.set(qn("w:type"), "fixed"); tblPr.append(lay)
    for ci, w in enumerate(widths):
        for row in t.rows: row.cells[ci].width = Inches(w)
    grid = t._tbl.tblGrid
    for ci, gc in enumerate(grid.findall(qn("w:gridCol"))): gc.set(qn("w:w"), str(int(widths[ci] * 1440)))
    old = tblPr.find(qn("w:tblW"))
    if old is not None: tblPr.remove(old)
    tw = OxmlElement("w:tblW"); tw.set(qn("w:w"), str(int(sum(widths) * 1440))); tw.set(qn("w:type"), "dxa")
    tblPr.insert(1, tw)
    for ci, h in enumerate(headers):
        c = t.rows[0].cells[ci]; c.paragraphs[0].text = ""
        fmt(runs(c.paragraphs[0], h, size, bold=True), align="left", after=0, line=1.0)
        c._tc.get_or_add_tcPr().append(parse_xml(f'<w:shd xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" w:val="clear" w:color="auto" w:fill="{header_fill}"/>'))
    trPr = t.rows[0]._tr.get_or_add_trPr(); trPr.append(OxmlElement("w:tblHeader"))
    for ri, row in enumerate(rows):
        for ci, val in enumerate(row):
            c = t.rows[ri + 1].cells[ci]
            parts = val if isinstance(val, list) else [val]
            c.paragraphs[0].text = ""
            for k, part in enumerate(parts):
                pp = c.paragraphs[0] if k == 0 else c.add_paragraph()
                fmt(runs(pp, part, size), align="left", after=0, line=1.0)
    gap = add_p(); fmt(gap, after=4, line=1.0)
    return t

def code(lines):
    for i, ln in enumerate(lines):
        p = add_p(); r = p.add_run(ln if ln else " ")
        r.font.name = "Courier New"; r.font.size = Pt(9)
        r._r.get_or_add_rPr().get_or_add_rFonts().set(qn("w:eastAsia"), "Courier New")
        fmt(p, align="left", after=0, line=1.0, indent=0.2)
        p._p.get_or_add_pPr().append(parse_xml('<w:shd xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" w:val="clear" w:color="auto" w:fill="F2F2F2"/>'))
    fmt(add_p(), after=2, line=1.0)

# ---------- sections ----------
SECTIONS = []  # (sectPr element, kind, label)
def end_section(kind, label=""):
    p = add_p()
    sp = copy.deepcopy(final_sect)
    for ref in sp.findall(qn("w:headerReference")) + sp.findall(qn("w:footerReference")):
        sp.remove(ref)
    for tag in ("w:titlePg", "w:pgNumType"):
        e = sp.find(qn(tag))
        if e is not None: sp.remove(e)
    p._p.get_or_add_pPr().append(sp)
    SECTIONS.append((sp, kind, label))

# ===== COVER =====
def set_text(p_el, text):
    rs = p_el.findall(qn("w:r"))
    ts = [t for r in rs for t in r.findall(qn("w:t"))]
    for r in rs:
        if r.find(qn("w:t")) is not None and r is not rs[0] and not r.findall(qn("w:drawing")):
            pass
    if ts:
        ts[0].text = text; ts[0].set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
        for t in ts[1:]: t.text = ""
for i, el in enumerate(cover_src):
    if i == 0: set_text(el, TITLE)
    elif i in (3, 4, 5):
        set_text(el, f"{TEAM[i-3][0]}  {TEAM[i-3][1]}")
        sp_ = el.find(qn("w:pPr")).find(qn("w:spacing")); sp_.set(qn("w:before"), "60"); sp_.set(qn("w:after"), "60")
        for sz in el.iter(qn("w:sz")): sz.set(qn("w:val"), "28")
    elif i == 7: set_text(el, "Blockchain and its Applications (23CSE335)")
    if i not in (3, 4, 5):
        sp_ = el.find(qn("w:pPr")).find(qn("w:spacing"))
        if sp_ is not None: sp_.set(qn("w:before"), "100"); sp_.set(qn("w:after"), "100")
    body.append(el)
end_section("cover")

# ===== FRONT MATTER =====
for i, el in enumerate(ack_src):
    if i == 4:  # guide paragraph: replace placeholder run
        for t in el.iter(qn("w:t")):
            if "GUIDE NAME" in (t.text or "") or "DESIGNATION" in (t.text or ""):
                t.text = t.text.replace("GUIDE NAME AND DESIGNATION", GUIDE).replace("GUIDE NAME", GUIDE).replace("AND DESIGNATION", "")
        for r in el.findall(qn("w:r")):
            rpr = r.find(qn("w:rPr"))
            if rpr is not None:
                c = rpr.find(qn("w:color"))
                if c is not None and c.get(qn("w:val")) in ("FF0000", "C00000"): c.set(qn("w:val"), "000000")
        txt = "".join(t.text or "" for t in el.iter(qn("w:t")))
        for t in el.iter(qn("w:t")):
            if t.text and ("<" in t.text or ">" in t.text): t.text = t.text.replace("<", "").replace(">", "")
    body.append(el)
page_break()
para("**ABSTRACT**", size=16, align="center", after=18, line=1.0)
para(ABSTRACT, first=0.5)
para("**Keywords:** blockchain, Ethereum, smart contracts, decentralized identifiers, verifiable credentials, encryption, selective disclosure, QR verification.", after=0)
page_break()

TOC_ENTRIES = []  # filled from chapter structure
def toc_line(text, key, level):
    p = add_p()
    fmt(p, align="left", after=0, line=1.0, indent=[0, 0.3, 0.6][level])
    pPr = p._p.get_or_add_pPr()
    pPr.append(parse_xml('<w:tabs xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:tab w:val="right" w:leader="dot" w:pos="8200"/></w:tabs>'))
    runs(p, text, 11 if level else 12, bold=(level == 0))
    r = p.add_run("\t" + str(PAGES.get(key, "…"))); r.font.size = Pt(11 if level else 12); r.font.name = FONT; r.bold = (level == 0)

STRUCT = [
    ("CHAPTER 1 – INTRODUCTION", ["1.1 Introduction to Digital Credential Verification", "1.2 Motivation", "1.3 Objectives"]),
    ("CHAPTER 2 – LITERATURE REVIEW", ["2.1 Survey of Recent Work", "2.2 Research Gap"]),
    ("CHAPTER 3 – SYSTEM SPECIFICATIONS", ["3.1 Software Requirements", "3.2 Hardware Requirements"]),
    ("CHAPTER 4 – SYSTEM DESIGN", ["4.1 High-Level Design: System Architecture", "4.2 Communication Flow", "4.3 Where the Student Data Lives", "4.4 Low-Level Design: Storage and Selective Disclosure", "4.5 Verification Flowchart"]),
    ("CHAPTER 5 – SYSTEM IMPLEMENTATION", ["5.1 Modules Used with Description", "5.2 Deployment and User Interface"]),
    ("CHAPTER 6 – SYSTEM TESTING", ["6.1 Unit and End-to-End Tests", "6.2 Security Attack Injection and Analysis"]),
    ("CHAPTER 7 – RESULTS AND ANALYSIS", ["7.1 Performance on Ethereum Sepolia", "7.2 Detection Accuracy and Discussion"]),
    ("CHAPTER 8 – CONCLUSION AND FUTURE SCOPE", ["8.1 Conclusion", "8.2 Limitations", "8.3 Future Scope"]),
]
para("**TABLE OF CONTENTS**", size=16, align="center", after=6, line=1.0)
para("**Page No.**", size=12, align="right", after=4, line=1.0)
for name in ("ACKNOWLEDGEMENTS", "ABSTRACT", "LIST OF FIGURES", "LIST OF TABLES"):
    toc_line(name, name, 0)
for ch, subs in STRUCT:
    toc_line(ch, ch, 0)
    for s in subs: toc_line(s, s, 1)
toc_line("REFERENCES", "REFERENCES", 0)
page_break()
LOF_AT = len(body)  # placeholder index; lists are inserted after chapters are built
para("**LIST OF FIGURES**", size=16, align="center", after=10, line=1.0)
LOF_ANCHOR = body[-1]
page_break()
para("**LIST OF TABLES**", size=16, align="center", after=10, line=1.0)
LOT_ANCHOR = body[-1]
end_section("front")

# ===== CHAPTERS =====
CH = 0
def chapter(n, title):
    global CH
    CH = n
    para(f"**CHAPTER - {n}**", size=16, align="center", after=0, line=1.5)
    para(f"**{title}**", size=16, align="center", after=12, line=1.5)

def text_block(d):
    for head, items in d.items():
        h2(head)
        for it in items:
            if isinstance(it, tuple) and it[0] == "bullets": bullets(it[1])
            else: para(it)

# ---- Chapter 1
chapter(1, "INTRODUCTION")
text_block(CH1)
end_section("chapter", "CHAPTER 1 – INTRODUCTION")

# ---- Chapter 2
chapter(2, "LITERATURE REVIEW")
h2("2.1 Survey of Recent Work")
para("We reviewed implemented blockchain credential systems published in the last four years (2023–2026); a 2023 systematic review [8] "
     "confirms that the field is still young and that few complete implementations exist. Table 2.1 lists, for each paper, the journal or "
     "conference and year below the title, the methodology adopted, the blockchain tools and techniques used, and its limitations.")
rows = []
for i, (t, v, m, tl, lim) in enumerate(LIT, 1):
    rows.append([str(i), [t, f"*{v}*"], m, tl, lim])
table(["No.", "Paper (journal / conference, year)", "Methodology adopted", "Blockchain tools & techniques", "Limitations"],
      rows, [0.35, 1.75, 1.35, 1.05, 1.25], "Literature survey: methodology, tools and limitations", size=9)
h2("2.2 Research Gap")
para(GAP)
end_section("chapter", "CHAPTER 2 – LITERATURE REVIEW")

# ---- Chapter 3
chapter(3, "SYSTEM SPECIFICATIONS")
h2("3.1 Software Requirements")
para("The system is built entirely with open-source tools (Table 3.1).")
table(["Layer", "Software / version"], SW, [1.7, 4.05], "Software requirements", size=10)
h2("3.2 Hardware Requirements")
para("No special hardware is needed: a laptop with a 64-bit processor, 8 GB RAM, 5 GB free disk and an Internet connection for development, and any "
     "smartphone or laptop camera to scan QR codes. The blockchain is the public Sepolia network, so no server or mining hardware is required; test "
     "ETH for gas comes free from a faucet.")
end_section("chapter", "CHAPTER 3 – SYSTEM SPECIFICATIONS")

# ---- Chapter 4
chapter(4, "SYSTEM DESIGN")
h2("4.1 High-Level Design: System Architecture")
para("Fig. 4.1 shows the four entities, the web application, MetaMask and the three smart contracts. The **admin** approves a university in the "
     "**IssuerRegistry** (①). The **university** enters the student's details (②); the signing service signs the Verifiable Credential, the browser "
     "encrypts it, and MetaMask sends one `issue()` transaction to the **CredentialRegistry** (③), which first checks that the sender is approved. The "
     "**student** publishes an encryption key and reads and decrypts their records straight from the chain (④, ⑤), then shows a QR code to the "
     "**employer** (⑥, ⑦), whose browser resolves the issuer's DID in the ERC-1056 registry and calls the free `verify()` or `verifyField()` (⑧, ⑨). "
     "Solid arrows are signed transactions; dashed arrows are free reads.")
figure("fig-architecture.png", "System architecture: entities, web application, MetaMask and smart contracts", width=5.75)
h2("4.2 Communication Flow")
para("Fig. 4.2 orders the messages in four phases. Only `registerEncryptionKey`, `issue` and `revoke` cost gas; the verifier only reads.")
figure("fig-communication-flow.png", "Communication flow between entities and smart contracts (sequence diagram)", height=3.7)
h2("4.3 Where the Student Data Lives")
para("Table 4.1 compares three ways to keep the record on-chain. Plain text (A) is public forever [9]; a hash (B) still needs a database. We chose **C**: the full record on-chain, readable only by the student and the university.")
table(["Option", "On-chain content", "Readable by anyone?", "Privacy", "Decision"], OPTIONS, [1.3, 1.35, 1.0, 1.4, 0.7],
      "Design options for storing the student record", size=9)
h2("4.4 Low-Level Design: Storage and Selective Disclosure")
para("Fig. 4.3 shows one credential in contract storage. Each wallet's X25519 key comes from a MetaMask signature, so no new password is needed. Each field is a leaf `keccak256(field, value, salt)`; the Merkle root of the seven leaves (`fieldsRoot`) is signed and stored, so the student can prove only the CGPA with its salt and three sibling hashes.")
figure("fig-onchain-storage.png", "On-chain storage of one credential and the encrypted record layout", width=4.4)
h2("4.5 Verification Flowchart")
para("Fig. 4.4 shows the verifier's decisions: a broken signature or an issuer or holder mismatch gives **Tampered**, a credential not anchored by an "
     "approved issuer gives **Unknown issuer**, a revoked one **Revoked**, otherwise **Valid**. One-field proofs take the right-hand branch.")
figure("fig-verification-flowchart.png", "Verification flowchart for whole credentials and one-field proofs", height=2.7)
end_section("chapter", "CHAPTER 4 – SYSTEM DESIGN")

# ---- Chapter 5
chapter(5, "SYSTEM IMPLEMENTATION")
h2("5.1 Modules Used with Description")
mods = [
    ("Smart contracts.", "`IssuerRegistry.sol` and `CredentialRegistry.sol` (Solidity 0.8.24) with custom errors and access checks (Table 5.1); issuer, issue and revoke times are packed into one slot; events give an audit trail."),
    ("Identity and credentials.", "`/api/sign` builds a W3C VC with the student's did:ethr as subject, adds `fieldsRoot` and signs it as a JWT (ES256K). The credential hash is keccak256 of the JWT."),
    ("Encryption and Merkle proofs (record.js).", "Key derivation from a wallet signature; tweetnacl hybrid encryption (random content key in secretbox, wrapped with box for each recipient); salted leaves, Merkle tree and proofs."),
    ("Wallet connection (wallet.js).", "`eth_requestAccounts`, switching to Sepolia, a time-limited login signature for the signing service, the key-derivation signature, and transactions through ethers.js."),
    ("Web pages.", "`/issuer` issues, lists, corrects and revokes; `/passport` decrypts records and makes whole-credential or one-field QR codes; `/verify` scans or uploads a QR and runs Fig. 4.4."),
    ("Scripts.", "Deploy, add-issuer, a 10-step demo, a raw-storage dump, metrics and the attack demo of Section 6.2."),
]
for name, desc in mods:
    p = add_p(); runs(p, f"**{name}** {desc}"); fmt(p, after=3, line=1.4)
table(["Contract", "Function", "Who can call", "Purpose"], CONTRACT_FUNCS, [1.2, 1.95, 1.0, 1.6], "Smart contract functions and access control", size=9)
h2("5.2 Deployment and User Interface")
para("Both contracts were deployed to Sepolia and source-verified on Etherscan: IssuerRegistry `0x6113…a27b`, CredentialRegistry `0x0e0e…8Cbd`; the shared "
     "ERC-1056 registry `0x03d5…3818` is reused. Fig. 5.1 shows the student passport decrypting the record and proving only the CGPA; Fig. 5.2 shows the "
     "verifier accepting the genuine credential and flagging a copy with the CGPA changed to 9.99 as Tampered.")
figure("shot-pair-passport-proof.png", "Student passport sharing only the CGPA (left) and the verifier proving it on-chain (right)", width=5.75)
figure("shot-pair-valid-tampered.png", "Verifier: genuine credential Valid (left); edited credential Tampered (right)", width=5.75)
end_section("chapter", "CHAPTER 5 – SYSTEM IMPLEMENTATION")

# ---- Chapter 6
chapter(6, "SYSTEM TESTING")
h2("6.1 Unit and End-to-End Tests")
para("**27 Hardhat unit tests pass** with 100% line coverage of both production contracts (Table 6.1). A Playwright browser test drives the real application "
     "with a test wallet through issue, decrypt, CGPA proof, tampering, revocation and phone layout (12/12 checks); the **Correct** flow passes 4/4 checks, and "
     "50 of 50 dense QR images were decoded on upload.")
table(["Group", "Tests", "What is checked"], [
    ("IssuerRegistry, admin hand-over", "7", "add/remove issuers, non-admins blocked, duplicates rejected, transferAdmin"),
    ("Issue, revoke, verify", "8", "unapproved issuer and duplicates rejected, only the original issuer revokes, removed issuer flagged"),
    ("Full record, disclosure, storage", "8", "record and indexes stored, size limits, encryption round-trip, every field proven, wrong value or salt rejected"),
    ("Security attack", "4", "vulnerable copy attackable; real contract blocks a stranger and another university"),
], [1.75, 0.5, 3.5], "Unit tests (27 passing)", size=9)
h2("6.2 Security Attack Injection and Analysis")
para("**Injected attack: unauthorized revocation (broken access control, OWASP SC01 [13]).** `VulnerableCredentialRegistry` is a copy of our contract with "
     "the original-issuer check removed from `revoke()` (Fig. 6.1). The university issued five genuine credentials into both contracts; a wallet that is not "
     "a university then revoked them.")
figure("fig-attack.png", "Injected access-control vulnerability and its effect, compared with the real contract", width=5.75)
para("**Effect and resolution.** The vulnerable contract let the attacker revoke 5/5 credentials in 94 ms, so every employer would see genuine graduates "
     "as Revoked. Our contract rejected all five with `NotOriginalIssuer()`, even from another approved university (Table 6.2). The plan: keep the "
     "per-record owner check with regression tests, alert when a revoker differs from the issuer (5/5 flagged), move the admin to a multi-signature "
     "wallet via `transferAdmin`, and audit before mainnet. A second, privacy attack guessed a hidden CGPA from an unsalted field hash in 812 tries; "
     "our salted leaves defeated the same search.")
table(["Attack", "Vulnerable version", "Our contract / scheme"], ATTACK_TABLE, [1.8, 2.0, 1.95], "Attack results (local chain)", size=9)
end_section("chapter", "CHAPTER 6 – SYSTEM TESTING")

# ---- Chapter 7
chapter(7, "RESULTS AND ANALYSIS")
h2("7.1 Performance on Ethereum Sepolia")
para("Credentials were issued, verified and revoked five times on Sepolia, comparing the hash-only design (v1) with the full encrypted record (v2) "
     "(Table 7.1, Figs. 7.1 and 7.2).")
table(["Metric (Sepolia, 5 runs)", "v1: hash only", "v2: full encrypted record"], SEPOLIA, [2.75, 1.3, 1.7], "Measured performance: v1 vs v2", size=10)
figure("chart-gas.png", "issue() gas: hash-only design vs full encrypted record", width=5.3)
figure("chart-time.png", "Median time per operation on Sepolia (log scale)", width=5.3)
h2("7.2 Detection Accuracy and Discussion")
para("Every genuine (3/3), tampered (20/20), forged-issuer (5/5) and revoked (2/2) test credential was classified correctly. Storing the whole record "
     "costs about 20 times the gas of a hash because about 1.5 KB is written to storage; that is the price of removing the database. Issuing happens once "
     "per credential, while verification, the frequent operation, stays free at 424 ms. Writes are bounded by Sepolia's 12-second blocks. The record is "
     "unreadable on Etherscan, yet the student decrypts it in 283 ms and proves one field in 138 ms. Among the surveyed systems, ours is the only one that "
     "keeps the complete record on a public chain without a database and still private, and the only one with on-chain selective disclosure.")
end_section("chapter", "CHAPTER 7 – RESULTS AND ANALYSIS")

# ---- Chapter 8
chapter(8, "CONCLUSION AND FUTURE SCOPE")
h2("8.1 Conclusion")
para("We built and deployed a Digital Credential Passport on Ethereum Sepolia. Approved universities issue DID-signed Verifiable Credentials; the complete "
     "record is stored on the blockchain in encrypted form, so no database is needed and no personal data is public. Students open their records with their "
     "wallet and share a QR or a single field; employers verify in under half a second for free. Unit tests, browser tests and two injected attacks showed "
     "that the access checks and salting protect the system, and every test credential was classified correctly.")
h2("8.2 Limitations")
bullets(["Writing the full record costs about 20× the gas of a hash, which would be expensive on Ethereum mainnet.",
         "A student who loses their wallet cannot open their copy (the university's copy remains); the admin is a single key."])
h2("8.3 Future Scope")
bullets(["Deploy on an Ethereum layer-2 network to cut fees; batch issuing for a whole class.",
         "Multi-signature admin, key rotation and social recovery; zero-knowledge proofs such as “CGPA ≥ 8.0”."])
end_section("chapter", "CHAPTER 8 – CONCLUSION AND FUTURE SCOPE")

# ---- References
para("**REFERENCES**", size=16, align="center", after=12, line=1.0)
CH = "R"
refnum = 20
for r in REFS:
    p = add_p(); runs(p, r, 10); fmt(p, after=2, line=1.1)
    p._p.get_or_add_pPr().insert(0, parse_xml(f'<w:numPr xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:ilvl w:val="0"/><w:numId w:val="{refnum}"/></w:numPr>'))
body.append(final_sect)
SECTIONS.append((final_sect, "refs", "REFERENCES"))
for tag in ("w:titlePg", "w:pgNumType"):
    e = final_sect.find(qn(tag))
    if e is not None: final_sect.remove(e)
for ref in final_sect.findall(qn("w:headerReference")) + final_sect.findall(qn("w:footerReference")):
    final_sect.remove(ref)

# ---- lists of figures / tables (inserted after their titles)
def list_line(anchor, label, caption, key):
    p = OxmlElement("w:p"); anchor.addnext(p)
    from docx.text.paragraph import Paragraph
    P = Paragraph(p, doc._body); fmt(P, align="left", after=2, line=1.15, indent=0, first=0)
    P._p.get_or_add_pPr().append(parse_xml('<w:tabs xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:tab w:val="left" w:pos="1000"/><w:tab w:val="right" w:leader="dot" w:pos="8200"/></w:tabs>'))
    runs(P, f"{label}\t{caption}", 11)
    r = P.add_run("\t" + str(PAGES.get(key, "…"))); r.font.size = Pt(11); r.font.name = FONT
    return p
a = LOF_ANCHOR
for n, c in FIGS: a = list_line(a, f"Fig. {n}", c, f"Fig. {n}")
a = LOT_ANCHOR
for n, c in TABS: a = list_line(a, f"Table {n}", c, f"Table {n}")

# ---- headers / footers per section
from docx.text.paragraph import Paragraph
def field(par, instr, size=10, font="Calibri"):
    for kind, txt in (("begin", None), ("instr", instr), ("separate", None), ("text", "1"), ("end", None)):
        r = par.add_run(); r.font.size = Pt(size); r.font.name = font
        if kind in ("begin", "separate", "end"):
            fc = OxmlElement("w:fldChar"); fc.set(qn("w:fldCharType"), kind); r._r.append(fc)
        elif kind == "instr":
            it = OxmlElement("w:instrText"); it.set(qn("xml:space"), "preserve"); it.text = f" {instr} "; r._r.append(it)
        else: r.text = txt

secs = doc.sections
assert len(secs) == len(SECTIONS), (len(secs), len(SECTIONS))
first_chapter = True
for sec, (sp, kind, label) in zip(secs, SECTIONS):
    sec.different_first_page_header_footer = False
    hdr, ftr = sec.header, sec.footer
    hdr.is_linked_to_previous = False; ftr.is_linked_to_previous = False
    for p in hdr.paragraphs: p.text = ""
    for p in ftr.paragraphs: p.text = ""
    if kind == "front":
        pg = OxmlElement("w:pgNumType"); pg.set(qn("w:fmt"), "lowerRoman"); pg.set(qn("w:start"), "1")
        sp.insert(list(sp).index(sp.find(qn("w:cols"))), pg)
        fp = ftr.paragraphs[0]; fp.alignment = WD_ALIGN_PARAGRAPH.CENTER; field(fp, "PAGE", 11, FONT)
    elif kind in ("chapter", "refs"):
        if first_chapter:
            pg = OxmlElement("w:pgNumType"); pg.set(qn("w:fmt"), "decimal"); pg.set(qn("w:start"), "1")
            sp.insert(list(sp).index(sp.find(qn("w:cols"))), pg); first_chapter = False
        hp = hdr.paragraphs[0]
        hp.paragraph_format.tab_stops.add_tab_stop(Twips(4680), alignment=WD_TAB_ALIGNMENT.CLEAR)
        hp.paragraph_format.tab_stops.add_tab_stop(Twips(9360), alignment=WD_TAB_ALIGNMENT.CLEAR)
        hp.paragraph_format.tab_stops.add_tab_stop(Inches(5.74), alignment=2)
        hp._p.get_or_add_pPr().append(parse_xml('<w:pBdr xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:bottom w:val="single" w:sz="4" w:space="1" w:color="808080"/></w:pBdr>'))
        r = hp.add_run(f"{label}\tDecember 2026"); r.font.size = Pt(10); r.font.name = FONT
        fp = ftr.paragraphs[0]
        fp.paragraph_format.tab_stops.add_tab_stop(Twips(4680), alignment=WD_TAB_ALIGNMENT.CLEAR)
        fp.paragraph_format.tab_stops.add_tab_stop(Twips(9360), alignment=WD_TAB_ALIGNMENT.CLEAR)
        fp.paragraph_format.tab_stops.add_tab_stop(Inches(5.74), alignment=2)
        fp._p.get_or_add_pPr().append(parse_xml('<w:pBdr xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:top w:val="single" w:sz="4" w:space="1" w:color="808080"/></w:pBdr>'))
        r = fp.add_run("Dept. of CSE, ASC, Bengaluru\tPage | "); r.font.size = Pt(10); r.font.name = "Calibri"
        field(fp, "PAGE", 10, "Calibri")

doc.core_properties.title = TITLE
doc.core_properties.author = ", ".join(n for _, n in TEAM)
doc.save(OUT)
json.dump({"figs": FIGS, "tabs": TABS, "struct": STRUCT}, open(OUT + ".meta.json", "w"))
print("saved", OUT, len(FIGS), "figures", len(TABS), "tables")
