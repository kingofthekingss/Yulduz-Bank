"""Build the Yulduz Bank course report for team review."""

from __future__ import annotations

from pathlib import Path
from textwrap import dedent
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Cm, Inches, Pt, RGBColor

ROOT = Path(__file__).resolve().parent.parent
REPORT_PATH = ROOT / "report" / "Final_Report_Online_Banking.docx"
CLASS_DIAGRAM_PATH = ROOT / "diagrams" / "class_diagram.png"
SEQUENCE_DIAGRAM_PATH = ROOT / "diagrams" / "sequence_diagram.png"


def set_cell_shading(cell, fill_hex: str) -> None:
    shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    cell._tc.get_or_add_tcPr().append(shading)


def set_table_borders(table) -> None:
    tbl_pr = table._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        '<w:top w:val="single" w:sz="6" w:space="0" w:color="334155"/>'
        '<w:bottom w:val="single" w:sz="6" w:space="0" w:color="334155"/>'
        '<w:left w:val="single" w:sz="4" w:space="0" w:color="94A3B8"/>'
        '<w:right w:val="single" w:sz="4" w:space="0" w:color="94A3B8"/>'
        '<w:insideH w:val="single" w:sz="4" w:space="0" w:color="CBD5E1"/>'
        '<w:insideV w:val="single" w:sz="4" w:space="0" w:color="CBD5E1"/>'
        "</w:tblBorders>"
    )
    tbl_pr.append(borders)


def add_page_number_footer(section) -> None:
    """Add centered page numbering field to the footer (hidden on page 1)."""
    section.different_first_page_header_footer = True
    footer = section.footer
    p = footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)

    run = p.add_run()
    run.font.name = "Times New Roman"
    run.font.size = Pt(12)

    fld_char_begin = OxmlElement("w:fldChar")
    fld_char_begin.set(qn("w:fldCharType"), "begin")
    instr_text = OxmlElement("w:instrText")
    instr_text.set(qn("xml:space"), "preserve")
    instr_text.text = "PAGE"
    fld_char_separate = OxmlElement("w:fldChar")
    fld_char_separate.set(qn("w:fldCharType"), "separate")
    fld_char_end = OxmlElement("w:fldChar")
    fld_char_end.set(qn("w:fldCharType"), "end")

    run._r.append(fld_char_begin)
    run._r.append(instr_text)
    run._r.append(fld_char_separate)
    run._r.append(fld_char_end)


def configure_document() -> Document:
    doc = Document()

    section = doc.sections[0]
    section.page_width = Cm(21.0)
    section.page_height = Cm(29.7)
    section.top_margin = Cm(2.5)
    section.bottom_margin = Cm(2.5)
    section.left_margin = Cm(2.5)
    section.right_margin = Cm(2.5)
    add_page_number_footer(section)

    normal_style = doc.styles["Normal"]
    normal_style.font.name = "Times New Roman"
    normal_style.font.size = Pt(14)
    normal_style.font.color.rgb = RGBColor(0x00, 0x00, 0x00)
    normal_style.paragraph_format.line_spacing = 1.0
    normal_style.paragraph_format.space_before = Pt(0)
    normal_style.paragraph_format.space_after = Pt(6)
    normal_style.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

    return doc


def add_section_heading(doc: Document, text: str, page_break_before: bool = False) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.page_break_before = page_break_before
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.line_spacing = 1.0
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    r.font.name = "Times New Roman"
    r.font.size = Pt(15)
    r.bold = True


def add_subsection_heading(doc: Document, text: str) -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.line_spacing = 1.0
    p.paragraph_format.space_before = Pt(8)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    r.font.name = "Times New Roman"
    r.font.size = Pt(14)
    r.bold = True


def add_body_paragraph(doc: Document, text: str, bold_prefix: str | None = None) -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.line_spacing = 1.0
    p.paragraph_format.first_line_indent = Cm(1.0)
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(6)
    if bold_prefix:
        rb = p.add_run(bold_prefix)
        rb.font.name = "Times New Roman"
        rb.font.size = Pt(14)
        rb.bold = True
    r = p.add_run(text)
    r.font.name = "Times New Roman"
    r.font.size = Pt(14)


def add_bullet(doc: Document, bold_prefix: str, text: str) -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.line_spacing = 1.0
    p.paragraph_format.left_indent = Cm(1.0)
    p.paragraph_format.first_line_indent = Cm(-0.4)
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(4)

    r_bullet = p.add_run("• ")
    r_bullet.font.name = "Times New Roman"
    r_bullet.font.size = Pt(14)

    if bold_prefix:
        rb = p.add_run(bold_prefix)
        rb.font.name = "Times New Roman"
        rb.font.size = Pt(14)
        rb.bold = True

    r = p.add_run(text)
    r.font.name = "Times New Roman"
    r.font.size = Pt(14)


def source_excerpt(path: str, start: str, stop: str) -> str:
    source = (ROOT / path).read_text(encoding="utf-8")
    first = source.index(start)
    return dedent(source[first:source.index(stop, first + len(start))]).rstrip()


def add_code_block(doc: Document, title: str, code: str) -> None:
    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p_title.paragraph_format.line_spacing = 1.0
    p_title.paragraph_format.space_before = Pt(6)
    p_title.paragraph_format.space_after = Pt(2)
    p_title.paragraph_format.keep_with_next = True
    rt = p_title.add_run(title)
    rt.font.name = "Times New Roman"
    rt.font.size = Pt(13)
    rt.italic = True
    rt.bold = True

    table = doc.add_table(rows=1, cols=1)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.rows[0]._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
    cell = table.cell(0, 0)
    set_cell_shading(cell, "F1F5F9")
    set_table_borders(table)

    p = cell.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.line_spacing = 1.0
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(4)
    r = p.add_run(code.strip())
    r.font.name = "Courier New"
    r.font.size = Pt(10)

    spacer = doc.add_paragraph()
    spacer.paragraph_format.space_before = Pt(0)
    spacer.paragraph_format.space_after = Pt(4)


def add_figure(doc: Document, image_path: Path, caption: str, width_inches: float = 6.2) -> None:
    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.space_before = Pt(6)
    p_img.paragraph_format.space_after = Pt(4)
    p_img.paragraph_format.keep_with_next = True
    p_img.paragraph_format.line_spacing = 1.0
    run = p_img.add_run()
    run.add_picture(str(image_path), width=Inches(width_inches))

    p_cap = doc.add_paragraph()
    p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cap.paragraph_format.line_spacing = 1.0
    p_cap.paragraph_format.space_before = Pt(0)
    p_cap.paragraph_format.space_after = Pt(8)
    rc = p_cap.add_run(caption)
    rc.font.name = "Times New Roman"
    rc.font.size = Pt(13)
    rc.italic = True


def add_styled_table(
    doc: Document,
    caption: str,
    headers: list[str],
    rows: list[list[str]],
) -> None:
    p_cap = doc.add_paragraph()
    p_cap.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p_cap.paragraph_format.line_spacing = 1.0
    p_cap.paragraph_format.space_before = Pt(6)
    p_cap.paragraph_format.space_after = Pt(3)
    p_cap.paragraph_format.keep_with_next = True
    rc = p_cap.add_run(caption)
    rc.font.name = "Times New Roman"
    rc.font.size = Pt(13)
    rc.bold = True

    table = doc.add_table(rows=1 + len(rows), cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(table)

    table.rows[0]._tr.get_or_add_trPr().append(OxmlElement("w:tblHeader"))
    for row in table.rows:
        row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
    hdr_cells = table.rows[0].cells
    for idx, text in enumerate(headers):
        set_cell_shading(hdr_cells[idx], "1E293B")
        p = hdr_cells[idx].paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.line_spacing = 1.0
        p.paragraph_format.space_before = Pt(3)
        p.paragraph_format.space_after = Pt(3)
        r = p.add_run(text)
        r.font.name = "Times New Roman"
        r.font.size = Pt(12)
        r.bold = True
        r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)

    for r_idx, row_data in enumerate(rows):
        row_cells = table.rows[r_idx + 1].cells
        bg = "F8FAFC" if r_idx % 2 == 1 else "FFFFFF"
        for c_idx, val in enumerate(row_data):
            set_cell_shading(row_cells[c_idx], bg)
            p = row_cells[c_idx].paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.line_spacing = 1.0
            p.paragraph_format.space_before = Pt(3)
            p.paragraph_format.space_after = Pt(3)
            r = p.add_run(val)
            r.font.name = "Times New Roman"
            r.font.size = Pt(12)

    spacer = doc.add_paragraph()
    spacer.paragraph_format.space_before = Pt(0)
    spacer.paragraph_format.space_after = Pt(6)


def build_title_page(doc: Document) -> None:
    def centered(text: str, size: int = 14, bold: bool = False, space_after: int = 6) -> None:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.line_spacing = 1.0
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(space_after)
        r = p.add_run(text)
        r.font.name = "Times New Roman"
        r.font.size = Pt(size)
        r.bold = bold

    centered("MINISTRY OF SCIENCE AND HIGHER EDUCATION OF THE REPUBLIC OF KAZAKHSTAN", 12, False, 4)
    centered("International Information Technology University (IITU)", 15, True, 6)
    centered("Department of Cybersecurity", 14, False, 36)

    centered("FINAL COURSE PROJECT REPORT — REVIEW DRAFT", 16, True, 10)
    centered("Course: SFT6212 Software Design Patterns", 14, True, 18)
    centered("Project Title:", 14, False, 6)
    centered("Online Banking and Fraud Detection System", 18, True, 6)
    centered("(Topic #23 — Creational, Structural, and Behavioral GoF Patterns)", 13, False, 48)

    meta_lines = [
        ("Group: ", "SIS-2414"),
        ("Students:", ""),
        ("   1. ", "Samir Oshametov"),
        ("   2. ", "Tarlan Yerbulat"),
        ("   3. ", "Anuar Omraliyev"),
        ("Instructor: ", "Olimzhan Baimuratov"),
        ("Practical instructor: ", "Shyryn Akimbai"),
    ]
    for label, value in meta_lines:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.left_indent = Cm(3)
        p.paragraph_format.line_spacing = 1.0
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(6)
        rl = p.add_run(label)
        rl.font.name = "Times New Roman"
        rl.font.size = Pt(14)
        rl.bold = True
        if value:
            rv = p.add_run(value)
            rv.font.name = "Times New Roman"
            rv.font.size = Pt(14)

    for _ in range(2):
        doc.add_paragraph()

    centered("Almaty, 2026", 14, True, 0)


def build_report() -> None:
    doc = configure_document()

    # =========================================================================
    # 1. TITLE PAGE
    # =========================================================================
    build_title_page(doc)

    # =========================================================================
    # 2. INTRODUCTION
    # =========================================================================
    add_section_heading(doc, "1. Introduction", page_break_before=True)

    add_subsection_heading(doc, "1.1 Relevance of the Topic")
    add_body_paragraph(
        doc,
        'A transfer can fail for several reasons. The sender may lack funds, a card may be frozen, or a risk rule may flag the device. In a training system each outcome needs an explanation that a student can trace from the interface to the code.',
    )
    add_body_paragraph(
        doc,
        'Account types and risk policies evolve independently. A credit account may allow an overdraft while a debit account requires an available balance. A change in the amount limit should leave both account implementations intact. The project uses the GoF vocabulary (Gamma et al., 1994) to describe these boundaries.',
    )
    add_body_paragraph(
        doc,
        'The application uses fictional balances and simulated notification channels. The learning objective is to explain which component made a decision and how to verify it with a repeatable test.',
    )

    add_subsection_heading(doc, "1.2 Threat Landscape and Functional Scope")
    add_body_paragraph(
        doc,
        "To ensure our software architecture addresses realistic cybersecurity challenges rather than contrived toy scenarios, we modeled four primary threat and operational failure vectors commonly observed in retail online banking:",
    )
    add_bullet(
        doc,
        "Unauthorized Account Access & Frozen Account Exploitation: ",
        "Compromised internal credentials, read-only auditor roles attempting unauthorized withdrawals, or attackers attempting to drain an account that compliance officers have already frozen must be intercepted before any fraud logic or balance mutation executes, with every attempt recorded in an audit log.",
    )
    add_bullet(
        doc,
        "Insufficient Funds & Overdraft Boundary Abuse: ",
        "Attackers or faulty clients attempting to transfer amounts exceeding available balances—or exceeding credit overdraft ceilings once overdraft and foreign-exchange fees are included—must be halted deterministically at the earliest validation stage.",
    )
    add_bullet(
        doc,
        "Regulatory AML Ceiling Violations & High-Risk Geo-IP Anomalies: ",
        "Single transfers surpassing the $10,000 regulatory reporting threshold or originating from anonymized infrastructure (such as Tor exit nodes, offshore proxies, or sanctioned regions) must be automatically blocked and escalated to the Security Operations Center (SOC).",
    )
    add_bullet(
        doc,
        "Behavioral Account Takeover (Night-Time Unrecognized Device): ",
        "A classic indicator of credential compromise is a high-value transfer initiated during off-peak night hours (e.g., 02:00 AM) from a previously unseen device fingerprint. The detection pipeline must correlate amount, time-of-day, and device recognition signals to block the transfer and alert both the customer and the SOC team in real time.",
    )

    add_subsection_heading(doc, "1.3 Project Goal and Objectives")
    add_body_paragraph(
        doc,
        'Yulduz Bank is a training application for studying how account creation, transfer authorization and fraud review interact. The project demonstrates ten GoF patterns across two creational, three structural and five behavioral examples.',
    )
    add_body_paragraph(
        doc,
        'The project has six engineering objectives.',
    )
    add_bullet(
        doc,
        "Objective 1 — Creational Module: ",
        "Build a polymorphic account hierarchy (DebitAccount, CreditAccount, MultiCurrencyAccount) instantiated through the Factory Method pattern (AccountFactory), and assemble complex, risk-annotated Transaction objects via a fluent Builder pattern (TransactionBuilder).",
    )
    add_bullet(
        doc,
        "Objective 2 — Structural Module: ",
        "Interpose a Protection Proxy (AccountAccessProxy) enforcing freeze checks, role-based access control (RBAC), and comprehensive audit logging in front of real Account objects, and expose a clean BankingFacade that shields the FastAPI REST layer from subsystem orchestration.",
    )
    add_bullet(
        doc,
        "Objective 3 — Behavioral Module: ",
        "Construct a four-stage Chain of Responsibility fraud detection pipeline (BalanceCheckHandler, AmountLimitHandler, GeoLocationHandler, DeviceAndTimeHandler) returning rich execution traces, paired with an Observer notification manager dispatching real-time SMS, Email, and SOC security tickets.",
    )
    add_bullet(
        doc,
        "Objective 4 — Mandatory Refactoring Showcase: ",
        'Compare the procedural example in legacy/bad_transfer.py with the transfer facade and identify which responsibilities moved to collaborators.',
    )
    add_bullet(
        doc,
        "Objective 5 — Interactive Live Demo UI & Automated Verification: ",
        'Demonstrate the client and staff interfaces in static/ui and verify their underlying business rules with pytest.',
    )
    add_bullet(
        doc,
        "Objective 6 — Architectural Trade-Off & Production Roadmap Analysis: ",
        "Critically compare every selected design pattern against viable architectural alternatives, documenting pros, limitations, and concrete recommendations for evolving the system toward production financial workloads.",
    )

    # =========================================================================
    # 3. THEORETICAL BASIS
    # =========================================================================
    add_section_heading(doc, "2. Theoretical Basis", page_break_before=False)

    add_subsection_heading(doc, "2.1 Four Pillars of Object-Oriented Programming in Banking Systems")
    add_body_paragraph(
        doc,
        "Reliable financial software depends on disciplined object-oriented design. Rather than serving as abstract textbook terminology, the four pillars of Object-Oriented Programming act as concrete engineering safeguards that protect monetary invariants and isolate domain complexity.",
    )
    add_body_paragraph(
        doc,
        "Encapsulation restricts direct external access to sensitive internal state and bundles data with the domain rules that validate state transitions. In our banking domain, critical attributes such as _balance, _is_frozen, _overdraft_limit, and _supported_currencies are encapsulated behind read-only properties and validated mutator methods (deposit(), withdraw(), set_frozen()). Attempting to construct an account with a negative initial balance, deposit a non-positive sum, or withdraw beyond available funds immediately raises a domain ValueError. Consequently, neither the HTTP layer nor any fraud handler can corrupt account balances by bypassing fee or eligibility rules.",
        bold_prefix="Encapsulation. ",
    )
    add_body_paragraph(
        doc,
        "Abstraction defines clean behavioral contracts while hiding internal storage and algorithmic detail. Using Python's abc.ABC and @abstractmethod decorators, the system establishes five explicit architectural boundaries: AccountInterface, Account, AccountFactory, FraudHandler, and NotificationObserver. High-level orchestration code interacts exclusively with these minimal abstractions, ensuring that internal implementation changes—such as altering how multi-currency FX fees are computed or how audit entries are stored—never ripple across unrelated modules.",
        bold_prefix="Abstraction. ",
    )
    add_body_paragraph(
        doc,
        "Inheritance factors shared structural state and lifecycle mechanics into reusable base classes while allowing specialized subclasses to refine specific behaviors. DebitAccount, CreditAccount, and MultiCurrencyAccount inherit common identifier management, currency normalization, freeze state handling, deposit logic, and dictionary serialization from the abstract Account base class, overriding only calculate_fee(), can_withdraw(), and account_type. Likewise, BalanceCheckHandler, AmountLimitHandler, GeoLocationHandler, and DeviceAndTimeHandler inherit chain linking (set_next), cumulative risk aggregation, and short-circuit traversal from FraudHandler, implementing only their isolated _evaluate() method.",
        bold_prefix="Inheritance. ",
    )
    add_body_paragraph(
        doc,
        "Polymorphism enables uniform client code to invoke distinct runtime behaviors through a single shared interface without conditional type inspection. When BalanceCheckHandler evaluates sender.can_withdraw(tx.amount, tx.currency), Python dynamically dispatches to the exact rule of the underlying product—zero-overdraft balance comparison for DebitAccount, overdraft-inclusive credit calculation for CreditAccount, or FX-fee-adjusted verification for MultiCurrencyAccount. Crucially, because AccountAccessProxy also implements AccountInterface, polymorphism holds transparently even when the account is wrapped inside a security proxy.",
        bold_prefix="Polymorphism. ",
    )

    add_subsection_heading(doc, "2.2 Enforcement of the Five SOLID Principles")
    add_body_paragraph(
        doc,
        "The SOLID principles—Single Responsibility (SRP), Open/Closed (OCP), Liskov Substitution (LSP), Interface Segregation (ISP), and Dependency Inversion (DIP)—form the analytical foundation of Clean Architecture (Martin, 2017). In cybersecurity-sensitive financial applications, violating SOLID principles directly increases defect density and audit failure risk. For instance, violating SRP by mixing RBAC checks with balance arithmetic makes it impossible to verify security policy enforcement independently of accounting math. Violating OCP by hardcoding fraud rules in an if/elif block forces developers to modify battle-tested payment code every time a new attack vector emerges.",
    )
    add_body_paragraph(
        doc,
        "Table 1 maps each of the five SOLID principles to its architectural intent and its concrete enforcement across our three project modules.",
    )

    add_styled_table(
        doc,
        "Table 1 — Enforcement of SOLID Principles Across System Modules",
        ["Principle", "Core Architectural Rule", "Concrete Implementation in This System"],
        [
            [
                "SRP (Single Responsibility)",
                "Every class or module must have one cohesive reason to change.",
                "Account classes own balance/fee math; AccountAccessProxy owns RBAC/freeze/auditing; each FraudHandler checks one risk rule; each Observer formats one channel.",
            ],
            [
                "OCP (Open/Closed)",
                "Software entities must be open for extension but closed for modification.",
                "New accounts register via register_account_factory(); new fraud checks chain via set_next(); new alert channels attach via subscribe() without editing existing classes.",
            ],
            [
                "LSP (Liskov Substitution)",
                "Subtypes must be transparently substitutable for their base types.",
                "DebitAccount, CreditAccount, MultiCurrencyAccount, and AccountAccessProxy all honor AccountInterface contracts inside FraudContext and BankingFacade.",
            ],
            [
                "ISP (Interface Segregation)",
                "Clients must not be forced to depend on unused methods.",
                "AccountInterface exposes only account operations; FraudHandler exposes only set_next/handle; NotificationObserver exposes a single update(event) method.",
            ],
            [
                "DIP (Dependency Inversion)",
                "High-level policy modules must depend on abstractions, not concretions.",
                "BankingFacade accepts abstract FraudHandler, AccountRepository, AuditLogger, and TransactionEventManager via constructor dependency injection.",
            ],
        ],
    )

    add_subsection_heading(doc, "2.3 Gang of Four (GoF) Design Patterns Taxonomy")
    add_body_paragraph(
        doc,
        "In their landmark work, Gamma, Helm, Johnson, and Vlissides (1994) systematized 23 reusable object-oriented design patterns into three orthogonal categories—Creational, Structural, and Behavioral—providing a shared architectural vocabulary for solving recurring design problems. Enterprise platforms rarely rely on a single pattern in isolation; instead, patterns collaborate across architectural layers so that instantiation, composition, and runtime communication remain decoupled:",
    )
    add_bullet(
        doc,
        "Creational Patterns (Object Instantiation): ",
        "Decouple client code from concrete class constructors and complex initialization sequences. In this project, Factory Method (AccountFactory) abstracts the creation of polymorphic account products and standardized ID prefixes, while Builder (TransactionBuilder) orchestrates the multi-step assembly and cross-field validation of rich, fraud-context-annotated Transaction aggregates.",
    )
    add_bullet(
        doc,
        "Structural Patterns (Object Composition & Access Control): ",
        "Organize classes and objects into larger, resilient structures without introducing rigid coupling. In this project, Facade (BankingFacade) collapses multi-subsystem transfer orchestration into a single clean API entry point, while Protection Proxy (AccountAccessProxy) interposes mandatory RBAC verification, freeze-status blocking, and compliance audit logging in front of real Account objects.",
    )
    add_bullet(
        doc,
        "Behavioral Patterns (Runtime Collaboration & Control Flow): ",
        "Govern how objects distribute responsibilities, execute sequential workflows, and propagate state-change events. In this project, Chain of Responsibility (FraudHandler) executes sequential, short-circuiting fraud checks with detailed execution tracing, while Observer (TransactionEventManager) broadcasts transaction outcomes to independent SMS, Email, and Security Operations Center subscribers.",
    )
    add_body_paragraph(
        doc,
        'The account and transfer core demonstrates six patterns. Four additional patterns handle rewards, card states, staff actions and second-factor verification.',
    )

    # =========================================================================
    # 4. SYSTEM ARCHITECTURE & UML DESIGN
    # =========================================================================
    add_section_heading(doc, "3. System Architecture and UML Design", page_break_before=False)

    add_subsection_heading(doc, "3.1 Layered Architecture and Technology Stack")
    add_body_paragraph(
        doc,
        'Yulduz Bank uses Python, FastAPI and SQLite. The web interface uses HTML, CSS and JavaScript. The client dashboard and staff console share an API, with separate permissions for each role.',
    )
    add_body_paragraph(
        doc,
        'The HTTP layer in app/main.py delegates cross-profile operations to app/workflows.py. The adapter in app/bank.py reconstructs domain objects for a transfer. In-memory repositories support this calculation while SQLite stores the profile data and operation history between requests.',
    )

    add_subsection_heading(doc, '3.2 Pattern families and implementation modules')
    add_body_paragraph(
        doc,
        'Table 2 maps each pattern family to its implementation. A single workflow may use classes from multiple modules.',
    )

    add_styled_table(
        doc,
        'Table 2 — Pattern families and source locations',
        ["Module", "GoF Category", "Design Patterns", "Primary Source Files & Classes"],
        [
            [
                "Module 1",
                "Creational",
                "Factory Method, Builder",
                'app/module1_creational — AccountFactory and TransactionBuilder',
            ],
            [
                "Module 2",
                "Structural",
                'Facade, Proxy, Decorator',
                'app/module2_structural — BankingFacade and AccountAccessProxy. app/bank.py — Cashback.',
            ],
            [
                "Module 3",
                "Behavioral",
                'Chain of Responsibility, Observer, Strategy, State, Command',
                'app/module3_behavioral — checks and events. app/main.py — factors. app/bank.py — card states. app/operations.py — commands.',
            ],
        ],
    )

    add_subsection_heading(doc, "3.3 Static Architecture: UML Class Diagram")
    add_body_paragraph(
        doc,
        'Figure 1 summarizes the main classes. The corresponding Mermaid source in diagrams/class_diagram.mmd gives the relationships between concrete classes and their interfaces.',
    )

    if CLASS_DIAGRAM_PATH.exists():
        add_figure(
            doc,
            CLASS_DIAGRAM_PATH,
            'Figure 1 — Yulduz Bank classes and pattern roles',
            width_inches=5.8,
        )

    add_body_paragraph(
        doc,
        'The domain core can run without a browser. For example, a test can create an account using a concrete factory and pass it through the proxy. A separate workflow test checks whether the resulting state survives a database transaction.',
    )

    add_subsection_heading(doc, "3.4 Dynamic Runtime Flow: UML Sequence Diagram")
    add_body_paragraph(
        doc,
        'Figure 2 follows a USD transfer between two customer profiles. If the recipient routing number changes before confirmation, the API returns a conflict and rolls back. A valid recipient allows the transfer to reach the facade.',
    )

    if SEQUENCE_DIAGRAM_PATH.exists():
        add_figure(
            doc,
            SEQUENCE_DIAGRAM_PATH,
            'Figure 2 — Peer transfer, settlement and browser refresh',
            width_inches=5.8,
        )

    add_body_paragraph(
        doc,
        'Within the confirmed branch of Figure 2, the facade coordinates four phases.',
    )
    add_bullet(
        doc,
        "Phase 1 — Account Wrapping & Transaction Assembly: ",
        "BankingFacade retrieves the sender and receiver accounts from AccountRepository, wraps both in AccountAccessProxy instances tagged with the caller's actor_role, computes the polymorphic transfer fee, and uses TransactionBuilder to construct a validated PENDING Transaction containing IP, geolocation, device, and time-of-day signals.",
    )
    add_bullet(
        doc,
        "Phase 2 — Protection Proxy Pre-Flight Security Gate: ",
        "BankingFacade invokes validate_transfer_access() on both proxies. If either account is FROZEN or the actor_role lacks write privileges (e.g., AUDITOR), AccountAccessProxy logs a DENIED audit entry and raises AccountAccessDeniedError. The facade catches this exception, marks the transaction BLOCKED, records a Proxy step in the pipeline trace, and immediately triggers TransactionEventManager to notify SMS, Email, and the SOC Security Team.",
    )
    add_bullet(
        doc,
        "Phase 3 — Chain of Responsibility Fraud Pipeline: ",
        "When proxy checks pass, BankingFacade passes a FraudContext to the head of the four-stage FraudHandler chain (BalanceCheckHandler -> AmountLimitHandler -> GeoLocationHandler -> DeviceAndTimeHandler). If any handler blocks the transfer, the chain short-circuits immediately, returning the exact ordered trace of PASS and BLOCKED steps. No balances are modified, and observers emit fraud alerts plus a CRITICAL SOC ticket.",
    )
    add_bullet(
        doc,
        "Phase 4 — Audited Settlement & Customer Receipts: ",
        "Only when all four handlers return PASS does BankingFacade execute sender_proxy.withdraw() and receiver_proxy.deposit(), recording ALLOWED audit entries for both ledger mutations, marking the transaction APPROVED, and firing TRANSACTION_APPROVED to TransactionEventManager so SMS and Email observers deliver customer confirmations.",
    )

    # =========================================================================
    # 5. PRACTICAL IMPLEMENTATION
    # =========================================================================
    add_section_heading(doc, "4. Practical Implementation", page_break_before=False)

    add_subsection_heading(doc, "4.1 Module 1: Account and Transaction Creation (Creational Patterns)")
    add_body_paragraph(
        doc,
        "Module 1 (app/module1_creational/) encapsulates domain object creation and core account business rules. In accounts.py, we first define AccountInterface(ABC) as the minimal shared contract for both real accounts and protection proxies, followed by the abstract Account base class which centralizes identifier validation, currency normalization, balance rounding to two decimal places, freeze-state toggling, and safe deposit/withdrawal execution.",
    )
    add_body_paragraph(
        doc,
        "Three concrete account products extend Account, each encoding distinct financial semantics via polymorphic overrides of calculate_fee() and can_withdraw():",
    )
    add_bullet(
        doc,
        "DebitAccount: ",
        "Represents a standard checking account with zero transfer fee (0.0%) and strict non-negative balance enforcement. can_withdraw(amount) returns True if and only if balance >= amount.",
    )
    add_bullet(
        doc,
        "CreditAccount: ",
        "Extends Account with a configurable overdraft_limit (defaulting to $5,000.00) and an OVERDRAFT_FEE_RATE of 1.0%. Transfers funded from positive balance incur zero fee; when a withdrawal dips below zero, a 1.0% fee is calculated strictly on the overdrawn portion, and can_withdraw() verifies that (balance + overdraft_limit) >= (amount + fee).",
    )
    add_bullet(
        doc,
        "MultiCurrencyAccount: ",
        "Supports four major currencies (USD, EUR, KZT, GBP) with a CONVERSION_FEE_RATE of 1.5%. Same-currency transfers incur zero fee, whereas cross-currency transfers (e.g., transferring USD from a EUR primary account) automatically apply the 1.5% FX conversion fee before verifying balance sufficiency.",
    )
    add_body_paragraph(
        doc,
        "To eliminate hardcoded constructor branching in client code, account_factory.py implements the canonical GoF Factory Method pattern (Listing 1). The abstract AccountFactory defines the factory method create_account() and a template method open_account() that automatically generates product-specific account IDs (DEB-, CRD-, MCY-). Concrete creators—DebitAccountFactory, CreditAccountFactory, and MultiCurrencyAccountFactory—are stored in an extensible registry accessed via get_account_factory() and register_account_factory(), enabling new banking products (such as SavingsAccount or BusinessEscrowAccount) to be plugged in at runtime in full compliance with the Open/Closed Principle.",
    )

    add_code_block(doc, "Listing 1 — DebitAccountFactory.create_account (account_factory.py)",
                   source_excerpt('app/module1_creational/account_factory.py', '        return DebitAccount(', 'class CreditAccountFactory'))

    add_body_paragraph(
        doc,
        "For complex transfer payloads, transaction_builder.py implements the fluent Builder pattern (Listing 2). Because fraud-aware banking transactions combine financial fields (sender, receiver, amount, currency, fee) with cybersecurity telemetry (timestamp, IP address, geolocation, device fingerprint, unrecognized-device flag, night-time indicator), directly calling a 14-parameter constructor would be brittle and unreadable. TransactionBuilder separates construction into semantically grouped fluent methods—with_accounts(), with_amount(), with_fee(), with_network_context(), with_device_context(), and with_description()—and automatically derives a realistic device fingerprint (DEV-TRUSTED-001 vs. DEV-UNRECOGNIZED-XXXX). Inside build(), the builder enforces all cross-field invariants (distinct non-empty sender/receiver IDs, strictly positive amount, non-negative fee) and assigns a unique TXN-XXXXXXXX identifier before returning a validated Transaction dataclass.",
    )

    add_code_block(doc, "Listing 2 — TransactionBuilder in the facade (banking_facade.py)",
                   source_excerpt('app/module2_structural/banking_facade.py', '        transaction = (', '        # Step 1'))

    add_subsection_heading(doc, "4.2 Module 2: Core Banking and Access Control (Structural Patterns)")
    add_body_paragraph(
        doc,
        "Module 2 (app/module2_structural/) delivers structural security and workflow simplification through the Protection Proxy and Facade patterns. In account_proxy.py, AccountAccessProxy implements AccountInterface and wraps a concrete Account alongside an actor_role and an injected AuditLogger. Two security policies are enforced prior to every balance-mutating operation (withdraw, deposit, and validate_transfer_access):",
    )
    add_bullet(
        doc,
        "Role-Based Access Control (RBAC): ",
        "Write operations are permitted exclusively for roles in WRITE_ROLES = {'CUSTOMER', 'ADMIN', 'SYSTEM'}. An 'AUDITOR' role may inspect account balances via READ_ROLES but is immediately blocked with AccountAccessDeniedError if it attempts to initiate a withdrawal or deposit.",
    )
    add_bullet(
        doc,
        "Account Freeze Enforcement: ",
        "If _real_account.is_frozen is True, all write operations are rejected immediately before any balance arithmetic occurs. This allows compliance staff to freeze compromised accounts (such as demo account DEB-9999) in real time via the dashboard.",
    )
    add_body_paragraph(
        doc,
        "Every access attempt—whether allowed or denied—produces an immutable AuditLogEntry containing the UTC timestamp, account ID, actor role, operation name, boolean decision, monetary amount, and detailed reason. This cleanly satisfies PCI DSS Requirement 10 (logging and monitoring all access to financial resources) while keeping Account classes 100% free of logging boilerplate. Listing 3 highlights the Protection Proxy implementation.",
    )

    add_code_block(doc, "Listing 3 — AccountAccessProxy (account_proxy.py)",
                   source_excerpt('app/module2_structural/account_proxy.py', '    def validate_transfer_access', '    def can_withdraw'))

    add_body_paragraph(
        doc,
        'The facade exposes execute_transfer and coordinates the repositories, builder, access proxies, handlers and event manager. The workflow layer remains responsible for routing between profiles and persistence. This distinction matters when testing a rollback: a successful domain result alone does not show that both profiles were saved.',
    )

    add_subsection_heading(doc, "4.3 Module 3: Fraud Detection and Alerting (Behavioral Patterns)")
    add_body_paragraph(
        doc,
        "Module 3 (app/module3_behavioral/) implements real-time fraud screening and multi-channel alerting using Chain of Responsibility and Observer. In fraud_chain.py, the abstract FraudHandler base class implements the linked-list traversal and cumulative risk-scoring engine (Listing 4). Each concrete handler overrides only _evaluate(context: FraudContext) -> HandlerStepResult, returning a structured verdict containing handler_name, status ('PASS' or 'BLOCKED'), human-readable reason, and integer risk_score.",
    )
    add_body_paragraph(
        doc,
        "The standard pipeline assembled by build_default_fraud_pipeline() chains four independent, single-responsibility validators ordered from cheapest local invariants to deeper contextual heuristics:",
    )
    add_bullet(
        doc,
        "Stage 1 — BalanceCheckHandler: ",
        "Queries sender_account.can_withdraw(tx.amount, tx.currency) and calculate_fee(). If funds (plus credit overdraft if applicable) cannot cover amount + fee, it short-circuits immediately with status='BLOCKED' and risk_score=40.",
    )
    add_bullet(
        doc,
        "Stage 2 — AmountLimitHandler: ",
        "Enforces a configurable Anti-Money Laundering (AML) single-transfer threshold (default $10,000.00). Transfers exceeding the ceiling are blocked with risk_score=75; high-value transfers at or above 70% of the cap pass with an elevated monitoring risk_score=15.",
    )
    add_bullet(
        doc,
        "Stage 3 — GeoLocationHandler: ",
        "Screens geolocation labels and IP address prefixes against known high-risk indicators (Tor exit node prefixes such as 185.220., 45.155., offshore proxies, anonymous VPNs, and sanctioned regions). Matches trigger an immediate BLOCKED verdict with risk_score=85.",
    )
    add_bullet(
        doc,
        "Stage 4 — DeviceAndTimeHandler: ",
        "Correlates behavioral context signals: if a transfer of $500.00 or more is initiated at night (02:00 AM) from an unrecognized device fingerprint, the handler blocks the transfer with risk_score=90. Sub-threshold night/new-device transfers or single-signal anomalies (new device during daytime, or trusted device at night) pass with transparent risk increments (+10 to +35) visible in the execution trace.",
    )

    add_code_block(doc, "Listing 4 — FraudHandler delegation (fraud_chain.py)",
                   source_excerpt('app/module3_behavioral/fraud_chain.py', '        steps = trace', '\n        return FraudPipelineResult(\n            approved=True'))

    add_body_paragraph(
        doc,
        "Following fraud evaluation and settlement, notifications.py executes the Observer pattern. TransactionEventManager acts as the Subject, maintaining an ordered list of NotificationObserver subscribers and a reverse-chronological notification history. When BankingFacade calls event_manager.notify(TransactionEvent(...)), each subscribed observer reacts independently according to its own channel rules:",
    )
    add_bullet(
        doc,
        "SMSNotificationObserver: ",
        "Emits a concise INFO mobile confirmation on TRANSACTION_APPROVED or an urgent WARNING fraud alert on TRANSACTION_BLOCKED.",
    )
    add_bullet(
        doc,
        "EmailNotificationObserver: ",
        "Dispatches a full digital receipt (including amount, fee, counterparty, and geolocation) on approval, or a detailed security notice detailing the blocked IP address and reason on rejection.",
    )
    add_bullet(
        doc,
        "SecurityTeamObserver: ",
        "Ignores normal approved transfers (returning None to prevent alert fatigue) and responds exclusively to TRANSACTION_BLOCKED events by creating a CRITICAL priority SOC fraud ticket (SOC-XXXXXX) containing the transaction ID, account holder, risk score, IP address, and blocking handler.",
    )

    add_subsection_heading(doc, '4.4 Application patterns and workflow verification')
    add_body_paragraph(doc, 'Decorator. Cashback wraps Transfer.execute for eligible credit card payments to simulated contacts. It delegates first. On approval it credits one percent of the amount, capped at USD 20. A declined payment earns zero. The account access proxy has a separate purpose: it checks permissions before a protected operation.')
    add_body_paragraph(doc, 'Strategy. Authenticator and Backup implement alternative second-factor checks. The login flow selects the verifier for the submitted code. A backup code is consumed after successful use. Both verifiers serve the same login step.')
    add_body_paragraph(doc, 'State. Active, Frozen and Closed define which card actions are legal. A frozen card can return to active status. A closed card cannot be reopened through the same transition. The current state determines the result of an action.')
    add_body_paragraph(doc, 'Command. CardCommand and ReviewCommand package staff actions. Figure 3 contrasts a funding decision with an investigation. A pending request can be credited once. Repeating the decision produces a conflict. A review carries a version so an outdated form cannot overwrite a later decision.')
    add_figure(doc, ROOT / "diagrams" / "review.png", "Figure 3 — Funding decisions and investigation lifecycle", width_inches=5.4)
    add_body_paragraph(doc, 'The client starts with two cards. For a peer transfer the workflow creates a temporary destination alias. Approval records the recipient credit and a matching receipt in the same database transaction. The browser receives a change signal from WebSocketObserver and requests updated data for its role. This mechanism is separate from transaction notifications inside the facade.')
    add_body_paragraph(doc, 'The complete pytest suite contains 43 tests, including a check that the five quick scenarios leave stored profiles and case records unchanged. The demonstration selects 15 of them to illustrate the ten patterns. Running the subset helps explain individual decisions. The full suite also checks interactions between components. Neither run measures detection accuracy on real transactions.')

    # =========================================================================
    # 6. COMPARATIVE ANALYSIS & JUSTIFICATION
    # =========================================================================
    add_section_heading(doc, "5. Comparative Analysis and Architectural Justification", page_break_before=False)

    add_body_paragraph(
        doc,
        'Table 3 compares six core patterns with alternatives. The four application-level patterns add their own trade-offs, discussed below.',
    )

    add_styled_table(
        doc,
        "Table 3 — Comparative Analysis of Chosen Design Patterns vs. Architectural Alternatives",
        ["Pattern Chosen", "Primary Alternative(s)", "Advantages of Chosen Pattern", "Trade-offs / Limitations", "Domain Justification"],
        [
            [
                "Factory Method (AccountFactory)",
                "Simple Factory (if/elif) or Abstract Factory",
                "Strictly satisfies OCP; each account family owns its instantiation and ID prefix without central branching.",
                "Adds one creator subclass per account product.",
                "Banks add individual account products incrementally; Abstract Factory is unnecessary because accounts are not created in correlated multi-object UI families.",
            ],
            [
                "Builder (TransactionBuilder)",
                "Telescoping Constructor or Raw Dictionary",
                "Readable fluent API; centralizes cross-field validation (sender != receiver, amount > 0) before object creation.",
                "Requires maintaining a builder class alongside Transaction.",
                "Fraud-aware transactions carry 12+ attributes; raw dicts sacrifice type safety and multi-argument constructors are error-prone.",
            ],
            [
                "Facade (BankingFacade)",
                "Direct Controller Orchestration or Mediator",
                "Decouples FastAPI from 5 internal subsystems; defines a single cohesive, testable transaction boundary.",
                "Must be kept thin so domain logic does not leak into it.",
                "Transfer orchestration is strictly hierarchical (API -> subsystems), fitting Facade better than Mediator's many-to-many peer communication.",
            ],
            [
                "Protection Proxy (AccountAccessProxy)",
                "Decorator Pattern or Inline Security Checks",
                "Enforces mandatory RBAC, freeze checks, and compliance audit logging transparently behind AccountInterface.",
                "Adds an indirection wrapper per proxied account call.",
                "Unlike Decorator (which stacks optional features), Proxy specifically models non-bypassable access control and forensic auditing.",
            ],
            [
                "Chain of Responsibility (FraudHandler)",
                "Strategy Pattern or Hardcoded if/else",
                "Sequential short-circuit execution, dynamic reordering, and natural step-by-step trace generation.",
                "Handler ordering matters (inexpensive checks should precede heavy rules).",
                "Fraud detection is a conjunctive multi-stage filter pipeline; Strategy selects only a single interchangeable algorithm.",
            ],
            [
                "Observer (TransactionEventManager)",
                "Direct Synchronous Calls or External Broker (Kafka)",
                "Zero coupling between core ledger and alert channels; runtime subscribe/unsubscribe without code edits.",
                "In-process synchronous calls can add latency if an observer performs slow network I/O.",
                "Ideal for modular real-time alerting and deterministic testing; maps 1-to-1 to distributed pub/sub brokers in production.",
            ],
        ],
    )

    add_subsection_heading(doc, "5.1 Deep Dive into Critical Pattern Trade-Offs")
    add_body_paragraph(
        doc,
        "First, consider the choice of Chain of Responsibility over Strategy for the fraud detection engine. While Strategy excels when a system must select one algorithm from a family of interchangeable policies (for example, choosing between a 'Retail Fee Strategy' and a 'Corporate Fee Strategy'), real-time fraud screening is inherently conjunctive: a transaction must pass balance verification AND AML limit verification AND geolocation screening AND behavioral device/time analysis. Modeling this as a Chain of Responsibility yields three distinct advantages: (1) fail-fast short-circuiting avoids running expensive downstream checks once an upstream check fails; (2) each handler encapsulates a single compliance rule that can be unit-tested in isolation; and (3) collecting HandlerStepResult records during traversal produces an explainable audit trace required by both regulators and our live UI.",
    )
    add_body_paragraph(
        doc,
        "Second, consider Protection Proxy versus Decorator for account security. Although both patterns implement the same interface as their wrapped target (AccountInterface), their architectural intent and ownership differ fundamentally. Decorators are typically composed by client code to layer optional enhancements (such as compression or caching). A Protection Proxy, by contrast, is an architectural security boundary enforced centrally by the system (BankingFacade) to guarantee that RBAC authorization, freeze verification, and PCI-DSS audit logging execute unconditionally before any balance mutation. Keeping these cross-cutting security concerns inside AccountAccessProxy preserves the purity of DebitAccount, CreditAccount, and MultiCurrencyAccount.",
    )
    add_body_paragraph(
        doc,
        "Third, consider Factory Method versus Simple Factory and Abstract Factory. A Simple Factory uses a single function with an if/elif chain on account_type, violating the Open/Closed Principle whenever a new account product is introduced. Conversely, Abstract Factory is designed for creating families of related objects (such as an entire suite of UI widgets or coordinated region-specific banking documents) and would introduce needless complexity here. Factory Method paired with a lightweight registration map strikes the optimal balance: each concrete factory encapsulates its product's construction parameters and ID prefix while remaining trivially extensible.",
    )
    add_body_paragraph(
        doc,
        "Fourth, consider in-memory Observer dispatch versus a distributed message broker. Executing TransactionEventManager.notify() synchronously in memory provides deterministic execution order, zero external infrastructure overhead, and instant dashboard updates. Its primary trade-off is that slow external HTTP calls (e.g., an unresponsive SMS gateway) inside an observer would delay the API response. Because all observers depend strictly on the immutable TransactionEvent payload, transitioning to asynchronous event streaming (Kafka or RabbitMQ) in production requires replacing only the internal dispatch mechanism inside TransactionEventManager while keeping BankingFacade and every observer's domain logic completely unchanged.",
    )
    add_body_paragraph(doc, 'A decorator keeps optional rewards outside the settlement code but places importance on wrapper order. A strategy isolates each verifier but still needs a selection rule. A state object localizes legal transitions at the cost of more classes. A command makes an action explicit but does not by itself prevent duplicate execution. The workflow must still check the stored status or version.')
    # =========================================================================
    # 7. CODE REFACTORING CASE STUDY ("BEFORE" VS. "AFTER")
    # =========================================================================
    add_section_heading(doc, "6. Code Refactoring Case Study: Before vs. After", page_break_before=False)

    add_subsection_heading(doc, "6.1 Architectural Diagnosis of the Legacy Monolith ('Before')")
    add_body_paragraph(
        doc,
        'The procedural example in legacy/bad_transfer.py provides a baseline for comparison. Its process_transfer function handles account rules, fraud decisions and notifications together.',
    )
    add_body_paragraph(
        doc,
        "Static analysis of legacy/bad_transfer.py exposes five severe engineering smells and SOLID violations:",
    )
    add_bullet(
        doc,
        "1. God Function (Severe SRP Violation): ",
        "process_transfer() simultaneously owns account lookup, input validation, RBAC checks, freeze checks, debit/credit/multi-currency fee formulas, AML limit enforcement, geo-IP screening, night-time device heuristics, balance mutation, audit logging, and three-channel notification formatting—twelve distinct responsibilities fused into one function.",
    )
    add_bullet(
        doc,
        "2. Rigid Conditional Pyramids (Severe OCP Violation): ",
        "Account-type rules are hardcoded in an if/elif/else ladder, and fraud checks are nested up to five indentation levels deep. Introducing a new account type (e.g., SavingsAccount) or a new fraud detector (e.g., VelocityCheckHandler) forces developers to edit the core transfer routine directly.",
    )
    add_bullet(
        doc,
        "3. Primitive Obsession & Missing Encapsulation: ",
        "Accounts are represented as untyped raw Python dictionaries (accounts_db[sender_id]['balance'] -= ...). Any typo in a dictionary key or accidental negative write silently corrupts financial state.",
    )
    add_bullet(
        doc,
        "4. Pervasive Code Duplication: ",
        "Because there is no Observer event bus, every single failure branch repeats three separate notifications_log.append(...) calls for [SMS], [EMAIL], and [SOC], producing more than 15 duplicated alerting lines across the function.",
    )
    add_bullet(
        doc,
        "5. Poor Testability & High Coupling (DIP Violation): ",
        "It is impossible to unit-test the geolocation rule or credit overdraft math in isolation without constructing a complete accounts_db dictionary and exercising all upstream RBAC and balance checks.",
    )

    add_code_block(doc, "Listing 5 — Before refactoring (bad_transfer.py)",
                   source_excerpt('legacy/bad_transfer.py', '    acc_type = sender', '    elif acc_type'))

    add_subsection_heading(doc, "6.2 Step-by-Step Refactoring Transformation ('After')")
    add_body_paragraph(
        doc,
        'The following four changes illustrate the refactoring approach described by Fowler (2018). The comparison concerns responsibility boundaries. Full equivalence with the legacy function has not been established.',
    )
    add_bullet(
        doc,
        "Transformation 1 — Replace Type Code with Polymorphism & Factory Method: ",
        "The raw account dictionaries and the debit/credit/multicurrency if/elif block were extracted into DebitAccount, CreditAccount, and MultiCurrencyAccount instantiated via AccountFactory subclasses.",
    )
    add_bullet(
        doc,
        "Transformation 2 — Extract Parameter Object via Builder: ",
        "The 12 raw transfer parameters were encapsulated into the Transaction dataclass constructed and validated via TransactionBuilder.",
    )
    add_bullet(
        doc,
        "Transformation 3 — Extract Security & Orchestration via Proxy and Facade: ",
        "Inline RBAC checks, freeze checks, and audit_log.append() calls were moved into AccountAccessProxy, while high-level coordination moved into BankingFacade.execute_transfer().",
    )
    add_bullet(
        doc,
        "Transformation 4 — Decompose Fraud Pyramid & Alerts via Chain of Responsibility and Observer: ",
        'FraudHandler subclasses separate the checks. The event manager distributes the result to registered observers, so adding a delivery channel does not require edits to each failure branch.',
    )

    add_body_paragraph(doc, 'Listing 5 repeats delivery logic when the debit balance is insufficient. Listing 6 shows where the facade now delegates the decision and saves the reason for a refusal.')
    add_code_block(doc, "Listing 6 — After refactoring (banking_facade.py)",
                   source_excerpt('app/module2_structural/banking_facade.py', '        context = FraudContext(', '\n            notifications ='))
    add_subsection_heading(doc, '6.3 Comparing responsibilities')
    add_body_paragraph(doc, 'Table 4 compares the source structure. No complexity benchmark was performed.')
    add_styled_table(doc, "Table 4 — Transfer responsibilities before and after refactoring",
        ["Concern", "process_transfer", "Current implementation"], [
        ["Account rules", "Branches on type", "Concrete account methods"],
        ["Access", "Inline conditions", "AccountAccessProxy"],
        ["Risk", "Nested checks", "Ordered FraudHandler objects"],
        ["Delivery", "Repeated log entries", "Registered observers"]])
    # =========================================================================
    # 8. CONCLUSION & RECOMMENDATIONS
    # =========================================================================
    add_section_heading(doc, "7. Conclusion and Recommendations", page_break_before=False)

    add_subsection_heading(doc, "7.1 Summary of Engineering Results")
    add_body_paragraph(
        doc,
        'The ten patterns connect three tasks in the training bank. Factories and a builder create domain objects. Structural patterns control access and coordinate transfers. Behavioral patterns organize decisions, actions and notifications.',
    )
    add_body_paragraph(
        doc,
        'The tests exercise selected outcomes and state changes. A declined payment and a confirmed fraud finding are separate facts. The monitoring view reports both, and a staff review can change the classification without repeating the payment.',
    )

    add_subsection_heading(doc, "7.2 Recommendations for Production Scalability and Security")
    add_body_paragraph(
        doc,
        "While the current implementation cleanly fulfills all architectural and demonstration objectives using lightweight in-memory storage, transitioning the system into a high-availability production banking environment calls for five targeted enhancements—each enabled naturally by our existing pattern boundaries:",
    )
    add_bullet(
        doc,
        "1. ACID Relational Persistence with Optimistic Concurrency Control: ",
        'Evaluate a migration from SQLite to PostgreSQL under concurrent writes. Preserve the case version check and test that competing approvals cannot credit one request twice.',
    )
    add_bullet(
        doc,
        "2. Asynchronous Event Streaming for Observers: ",
        "Replace synchronous in-process dispatch inside TransactionEventManager with an Apache Kafka or RabbitMQ producer so SMS, Email, and SOC SIEM consumers scale independently with retry policies and dead-letter queues without impacting transfer latency.",
    )
    add_bullet(
        doc,
        "3. Velocity & Machine Learning Fraud Handlers: ",
        "Exploit the Open/Closed extensibility of the Chain of Responsibility pipeline by chaining a Redis-backed VelocityCheckHandler (detecting rapid-fire structuring bursts) and an MLAnomalyScoringHandler (evaluating real-time gradient-boosted fraud risk scores) after DeviceAndTimeHandler.",
    )
    add_bullet(
        doc,
        "4. Cryptographic Authentication & Tamper-Evident Audit Trails: ",
        "Integrate OAuth 2.0 / OIDC JWT authentication (per NIST SP 800-63B and OWASP ASVS) into AccountAccessProxy so actor_role is extracted from cryptographically verified tokens, and hash-chain AuditLogger records to guarantee forensic tamper evidence.",
    )
    add_bullet(
        doc,
        "5. Dynamic Risk Policy Configuration: ",
        'Extend the existing configurable rules with policy version history so that a reviewer can reconstruct which limits applied when an attempt was made.',
    )

    # =========================================================================
    # 9. REFERENCES (12 AUTHORITATIVE SOURCES)
    # =========================================================================
    add_section_heading(doc, "8. References", page_break_before=True)

    references = [
        "1. Gamma, E., Helm, R., Johnson, R., & Vlissides, J. (1994). Design Patterns: Elements of Reusable Object-Oriented Software. Addison-Wesley Professional.",
        '2. Freeman, E., & Robson, E. (2020). Head First Design Patterns (2nd ed.). O’Reilly Media.',
        "3. Martin, R. C. (2017). Clean Architecture: A Craftsman's Guide to Software Structure and Design. Prentice Hall.",
        "4. Martin, R. C. (2008). Clean Code: A Handbook of Agile Software Craftsmanship. Prentice Hall.",
        "5. Fowler, M. (2018). Refactoring: Improving the Design of Existing Code (2nd ed.). Addison-Wesley Professional.",
        '6. Object Management Group (2017). Unified Modeling Language, version 2.5.1. https://www.omg.org/spec/UML/2.5.1/',
        "7. OWASP Foundation. (2021). OWASP Application Security Verification Standard (ASVS) 4.0.3. Available at: https://owasp.org/www-project-application-security-verification-standard/",
        "8. PCI Security Standards Council. (2022). Payment Card Industry Data Security Standard (PCI DSS) Requirements and Testing Procedures, Version 4.0.",
        "9. National Institute of Standards and Technology (NIST). (2020). Digital Identity Guidelines (NIST Special Publication 800-63B). U.S. Department of Commerce.",
        "10. Financial Action Task Force (FATF). (2023). International Standards on Combating Money Laundering and the Financing of Terrorism & Proliferation: The FATF Recommendations. Paris: FATF/OECD.",
        "11. Abdallah, A., Maarof, M. A., & Zainal, A. (2016). Fraud detection system: A survey. Journal of Network and Computer Applications, 68, 90–113. https://doi.org/10.1016/j.jnca.2016.04.007",
        '12. FastAPI. Tutorial and user guide. https://fastapi.tiangolo.com/tutorial/',
    ]

    for ref in references:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.line_spacing = 1.0
        p.paragraph_format.left_indent = Cm(0.8)
        p.paragraph_format.first_line_indent = Cm(-0.8)
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(6)
        r = p.add_run(ref)
        r.font.name = "Times New Roman"
        r.font.size = Pt(14)

    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(REPORT_PATH))

    total_words = sum(len(p.text.split()) for p in doc.paragraphs)
    table_words = sum(
        len(cell.text.split())
        for t in doc.tables
        for row in t.rows
        for cell in row.cells
    )
    print(f"Report generated successfully: {REPORT_PATH}")
    print(f"Main body paragraph words: {total_words}")
    print(f"Table & code block words:  {table_words}")
    print(f"Total words:               {total_words + table_words}")
    print(f"Total tables/code blocks:  {len(doc.tables)}")


if __name__ == "__main__":
    build_report()
