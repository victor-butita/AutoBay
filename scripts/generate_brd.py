#!/usr/bin/env python3
"""Generate AutoBay Business Requirements and System Design Word document."""

from datetime import date
from pathlib import Path

from docx import Document
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from docx.shared import Inches, Pt, RGBColor, Cm, Twips


OUTPUT = Path(__file__).resolve().parents[1] / "docs" / "AutoBay_Business_Requirements_and_System_Design.docx"

NAVY = RGBColor(0x0B, 0x1F, 0x3A)
ACCENT = RGBColor(0x1F, 0x6F, 0xEB)
GRAY = RGBColor(0x4A, 0x55, 0x68)


def set_run_font(run, size=11, bold=False, color=None, name="Calibri"):
    run.font.name = name
    run._element.rPr.rFonts.set(qn("w:eastAsia"), name)
    run.font.size = Pt(size)
    run.bold = bold
    if color:
        run.font.color.rgb = color


def add_page_number(paragraph):
    run = paragraph.add_run()
    fld_char_begin = OxmlElement("w:fldChar")
    fld_char_begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = " PAGE "
    fld_char_end = OxmlElement("w:fldChar")
    fld_char_end.set(qn("w:fldCharType"), "end")
    run._r.append(fld_char_begin)
    run._r.append(instr)
    run._r.append(fld_char_end)


def shade_header_row(row, hex_color="0B1F3A"):
    for cell in row.cells:
        tc = cell._tePr if hasattr(cell, "_tePr") else cell._tc
        tcPr = tc.get_or_add_tcPr()
        shd = OxmlElement("w:shd")
        shd.set(qn("w:fill"), hex_color)
        shd.set(qn("w:val"), "clear")
        tcPr.append(shd)
        for p in cell.paragraphs:
            for r in p.runs:
                r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
                r.bold = True


def set_cell_text(cell, text, bold=False, size=9, color=None):
    cell.text = ""
    p = cell.paragraphs[0]
    run = p.add_run(text)
    set_run_font(run, size=size, bold=bold, color=color)


def add_table(doc, headers, rows, col_widths=None):
    table = doc.add_table(rows=1 + len(rows), cols=len(headers))
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    hdr = table.rows[0]
    for i, h in enumerate(headers):
        set_cell_text(hdr.cells[i], h, bold=True, size=9)
    shade_header_row(hdr)
    for r_idx, row in enumerate(rows):
        for c_idx, val in enumerate(row):
            set_cell_text(table.rows[r_idx + 1].cells[c_idx], str(val), size=9)
    if col_widths:
        for row in table.rows:
            for i, w in enumerate(col_widths):
                row.cells[i].width = Inches(w)
    doc.add_paragraph()
    return table


def heading(doc, text, level=1):
    h = doc.add_heading(text, level=level)
    for run in h.runs:
        run.font.color.rgb = NAVY
    return h


def para(doc, text, bold=False, italic=False, space_after=8):
    p = doc.add_paragraph()
    run = p.add_run(text)
    set_run_font(run, size=11, bold=bold)
    run.italic = italic
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE
    return p


def bullet(doc, text, level=0):
    p = doc.add_paragraph(text, style="List Bullet")
    if level:
        p.paragraph_format.left_indent = Inches(0.25 * (level + 1))
    for run in p.runs:
        set_run_font(run, size=11)
    return p


def numbered(doc, text):
    p = doc.add_paragraph(text, style="List Number")
    for run in p.runs:
        set_run_font(run, size=11)
    return p


def workflow_block(doc, title, fields):
    heading(doc, title, 3)
    add_table(
        doc,
        ["Element", "Detail"],
        [[k, v] for k, v in fields.items()],
        col_widths=[1.8, 5.0],
    )


def configure_styles(doc):
    styles = doc.styles
    normal = styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(11)
    normal._element.rPr.rFonts.set(qn("w:eastAsia"), "Calibri")
    for i in range(1, 4):
        style = styles[f"Heading {i}"]
        style.font.color.rgb = NAVY
        style.font.name = "Calibri"
        style.font.bold = True


def add_cover(doc):
    for _ in range(2):
        doc.add_paragraph()
    title = doc.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = title.add_run("AUTOBAY")
    set_run_font(r, size=36, bold=True, color=NAVY, name="Calibri")

    subtitle = doc.add_paragraph()
    subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = subtitle.add_run("Business Requirements & System Design Document")
    set_run_font(r, size=18, bold=True, color=ACCENT)

    tag = doc.add_paragraph()
    tag.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = tag.add_run("Smart Garage & Automotive Service Management Platform")
    set_run_font(r, size=12, color=GRAY)

    doc.add_paragraph()
    meta_rows = [
        ("Document Type", "Business Requirements, Functional Specification & Technical Blueprint"),
        ("Product", "AutoBay"),
        ("Version", "1.0"),
        ("Status", "Draft for Review and Approval"),
        ("Date", date.today().strftime("%d %B %Y")),
        ("Repository", "https://github.com/victor-butita/AutoBay"),
        ("Prepared for", "Garage owners, technical leads, investors and implementation team"),
        ("Classification", "Confidential — Internal / Partner Review"),
    ]
    add_table(doc, ["Field", "Value"], meta_rows, col_widths=[2.2, 4.6])

    note = doc.add_paragraph()
    note.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = note.add_run(
        "This document is the mandatory Phase 0 deliverable. Application implementation "
        "must not commence until this blueprint has been reviewed and approved."
    )
    set_run_font(r, size=10, color=GRAY)
    r.italic = True
    doc.add_page_break()


def add_toc(doc):
    heading(doc, "Table of Contents", 1)
    sections = [
        "1. Executive Summary",
        "2. Business Objectives and Problem Statement",
        "3. Industry and Market Research",
        "4. Target Users and Role Definitions",
        "5. Functional Requirements by Module",
        "6. Non-Functional Requirements",
        "7. End-to-End Business Workflows",
        "8. Role and Permission Matrix",
        "9. Additional Features Roadmap",
        "10. UI/UX Design Direction",
        "11. System Architecture",
        "12. Database Conceptual Design",
        "13. API Design Overview",
        "14. Third-Party Integration Assessment",
        "15. Security, Privacy and Compliance",
        "16. Hosting and Deployment Assessment (Host Africa)",
        "17. Implementation Roadmap",
        "18. Risks, Assumptions and Dependencies",
        "19. Recommendations and Future Enhancements",
        "20. Research References",
        "Appendix A — Glossary",
        "Appendix B — Job Status State Machine",
        "Appendix C — Screen Inventory",
    ]
    for s in sections:
        para(doc, s, space_after=4)
    doc.add_page_break()


def section_executive(doc):
    heading(doc, "1. Executive Summary", 1)

    heading(doc, "1.1 What AutoBay Is", 2)
    para(
        doc,
        "AutoBay is a modern, end-to-end garage management and customer engagement platform "
        "designed to digitise the full lifecycle of automotive servicing. It connects garage "
        "owners, service advisors, workshop managers, technicians, inventory and procurement "
        "staff, cashiers and vehicle owners through one centralised system.",
    )
    para(
        doc,
        "Unlike a simple appointment-booking website, AutoBay is a commercial SaaS-ready "
        "business management system. It covers customer onboarding, vehicle reception, "
        "diagnostics, quotations, repairs, parts procurement, invoicing, payments "
        "(including M-Pesa) and vehicle collection — with transparency for the customer "
        "and operational control for the garage.",
    )

    heading(doc, "1.2 Business Problem", 2)
    para(doc, "Many Kenyan and regional garages still rely on paper job cards, WhatsApp threads, spreadsheets and informal verbal approvals. This creates:")
    for item in [
        "Lost or incomplete job history and weak accountability between advisors and technicians.",
        "Customer distrust caused by opaque estimates, surprise extra charges and poor progress visibility.",
        "Revenue leakage from untracked parts, incomplete invoices and unreconciled M-Pesa payments.",
        "Slow turnaround from double-booked bays, missing parts and unclear job priorities.",
        "Difficulty scaling from one workshop to multi-branch operations with consistent processes.",
        "Tax and compliance exposure as KRA eTIMS electronic invoicing becomes mandatory for most businesses.",
    ]:
        bullet(doc, item)

    heading(doc, "1.3 Proposed Solution", 2)
    para(
        doc,
        "AutoBay provides two primary experiences on a shared backend: a customer portal for "
        "booking, tracking, approvals and payments; and a staff/admin portal for reception, "
        "workshop operations, inventory, procurement, POS and analytics. The architecture is "
        "a modular monolith (FastAPI + Vue 3 + SQLAlchemy) that can start with a single garage "
        "on SQLite/PostgreSQL and later expand to multi-branch and multi-tenant SaaS.",
    )

    heading(doc, "1.4 Target Users", 2)
    add_table(
        doc,
        ["Segment", "Primary Needs"],
        [
            ["Garage owners / managers", "Visibility, profitability, staff accountability, multi-branch control"],
            ["Service advisors", "Fast intake, accurate job cards, customer communication, approvals"],
            ["Workshop managers / technicians", "Clear assignments, checklists, parts requests, time tracking"],
            ["Inventory / procurement", "Stock accuracy, supplier comparison, purchase control"],
            ["Cashiers", "Correct invoicing, partial payments, M-Pesa reconciliation"],
            ["Vehicle owners (B2C)", "Transparency, digital approvals, progress updates, easy payment"],
            ["Fleet / corporate customers (B2B)", "Centralised history, approvals, consolidated billing (Phase 2+)"],
        ],
        col_widths=[2.4, 4.4],
    )

    heading(doc, "1.5 Business Value", 2)
    for item in [
        "Shorter vehicle turnaround through structured work-order lifecycle and bay scheduling.",
        "Higher average repair order value via digital inspections with photo evidence and approved upsells.",
        "Reduced disputes through estimate vs invoice separation and customer approval trails.",
        "Improved cash collection via verified M-Pesa STK Push, partial payments and debt tracking.",
        "Operational discipline with RBAC, audit logs and inventory reservations against jobs.",
        "Foundation for SaaS monetisation (per garage / per branch subscriptions) after single-garage proof.",
    ]:
        bullet(doc, item)

    heading(doc, "1.6 Competitive Differentiation", 2)
    para(
        doc,
        "Kenya already has capable garage products (e.g. Avena Garage, JMSURF Garage, MotiAutoCare, "
        "iTach AutoGarage Pro). AutoBay should not compete by cloning feature lists. Differentiation "
        "should come from:",
    )
    for item in [
        "Customer transparency as a first-class product: live job tracking, inspection photos, line-item approvals and payment history in one portal.",
        "Strict financial integrity: estimates never become charges without approval; payments succeed only after backend provider verification.",
        "Procurement intelligence for Kenya: supplier directory, RFQ comparison and reliability scoring where live supplier APIs are unavailable.",
        "Clean modular architecture ready for multi-tenant SaaS, mobile apps and integrations (Daraja, eTIMS, SMS/WhatsApp).",
        "Premium automotive UX — modern SaaS aesthetics rather than legacy admin software.",
        "Open API-first design enabling future insurance, fleet and parts marketplace partners.",
    ]:
        bullet(doc, item)


def section_objectives(doc):
    heading(doc, "2. Business Objectives and Problem Statement", 1)

    heading(doc, "2.1 Strategic Objectives", 2)
    numbered(doc, "Digitise the full gate-to-gate workshop workflow for at least one production garage.")
    numbered(doc, "Give customers real-time visibility and digital control over approvals and payments.")
    numbered(doc, "Establish a secure, auditable operational system of record for jobs, parts and money.")
    numbered(doc, "Design for Host Africa deployment with practical cost and operational realism.")
    numbered(doc, "Preserve a path to multi-branch and multi-garage SaaS without rewriting the core.")

    heading(doc, "2.2 Problem Statement", 2)
    para(
        doc,
        "Automotive service businesses lose efficiency, trust and revenue when reception, diagnosis, "
        "approvals, parts, labour and payments live in disconnected channels. Customers cannot see "
        "what is happening to their vehicle; staff cannot prove what was agreed; owners cannot "
        "reconcile work done with money collected. AutoBay addresses this by becoming the single "
        "system of engagement for customers and the system of record for the garage.",
    )

    heading(doc, "2.3 Success Metrics (MVP)", 2)
    add_table(
        doc,
        ["Metric", "Target (first production garage, 90 days)"],
        [
            ["% jobs created digitally (vs paper)", "≥ 95%"],
            ["Average quotation approval turnaround", "< 2 hours during business hours"],
            ["M-Pesa payments auto-reconciled", "≥ 90% of STK Push successes"],
            ["Customer portal adoption (unique logins / active jobs)", "≥ 40%"],
            ["Jobs with inspection photos attached", "≥ 80%"],
            ["Outstanding invoice ageing > 30 days", "Measurable baseline + monthly reduction"],
        ],
        col_widths=[3.2, 3.6],
    )


def section_research(doc):
    heading(doc, "3. Industry and Market Research", 1)

    heading(doc, "3.1 Global Garage Management Trends", 2)
    para(
        doc,
        "Leading international products such as Tekmetric, Shopmonkey and Mitchell 1 illustrate "
        "where modern workshops are heading: cloud access, digital vehicle inspections (DVI) with "
        "photos/video, real-time workflow boards, integrated estimates and payments, technician "
        "mobile workflows and profitability analytics. Shop owners value cloud systems because "
        "advisors and technicians can collaborate without paper hand-offs, and owners can monitor "
        "operations remotely.",
    )
    para(doc, "Recurring capability themes relevant to AutoBay:")
    for item in [
        "Digital inspections that convert findings into approved work (higher close rates).",
        "Kanban / bay boards for workshop visibility and bottleneck detection.",
        "Customer messaging (SMS/email) for approvals, reminders and ready-for-collection notices.",
        "Parts and labour catalogues with vehicle-aware pricing.",
        "Reporting on average repair order (ARO), close ratio, technician productivity and car count.",
    ]:
        bullet(doc, item)

    heading(doc, "3.2 Kenyan and Regional Market Reality", 2)
    para(
        doc,
        "Kenyan garage operations are shaped by walk-in traffic, advisor-led diagnosis, informal "
        "parts sourcing from Industrial Area and roadside suppliers, heavy reliance on M-Pesa, "
        "and growing regulatory pressure around electronic tax invoices (eTIMS). Customers "
        "commonly communicate over WhatsApp and expect phone-based approvals.",
    )
    para(doc, "Local/regional products already targeting this market include:")
    add_table(
        doc,
        ["Product", "Observed strengths (public materials)", "Implication for AutoBay"],
        [
            [
                "Avena Garage",
                "Full gate-to-gate flow, M-Pesa STK/C2B, eTIMS, offline tech app, accounting",
                "High bar on payments, QC and accounting; AutoBay must match integrity and UX polish",
            ],
            [
                "JMSURF Garage",
                "Phone-first, M-Pesa, eTIMS, SMS estimates, low entry pricing",
                "Compete on deeper transparency portal and procurement intelligence, not price alone",
            ],
            [
                "MotiAutoCare",
                "Modular core + optional stock/CRM/intelligence",
                "Validate modular packaging; keep MVP focused",
            ],
            [
                "iTach AutoGarage Pro",
                "Job cards, mechanic app, M-Pesa SMS capture alternative to API",
                "Offer both Daraja STK Push (preferred) and later SMS/statement reconciliation fallbacks",
            ],
            [
                "Mech Connect",
                "Guided stages, DVI, workshop board",
                "Workshop UX and inspection quality are table stakes",
            ],
        ],
        col_widths=[1.5, 2.7, 2.6],
    )

    heading(doc, "3.3 Customer Expectations", 2)
    for item in [
        "Clear estimates before work proceeds; no silent extras.",
        "Photo evidence of faults and completed work.",
        "Progress updates without calling the garage repeatedly.",
        "Ability to approve quotations and pay from a phone.",
        "Accessible service history when selling or claiming warranty/insurance.",
        "M-Pesa as the default payment rail; cash and bank transfer still required.",
    ]:
        bullet(doc, item)

    heading(doc, "3.4 Garage Operational Challenges", 2)
    for item in [
        "Reception bottlenecks and incomplete condition capture leading to disputes at collection.",
        "Technicians waiting on parts that were never reserved or ordered.",
        "Price variation across Nairobi suppliers with no structured comparison trail.",
        "Comebacks/rework poorly tracked, hurting reputation and profitability.",
        "Owner inability to see real-time WIP (work in progress) value and technician utilisation.",
        "Manual M-Pesa matching from SMS or statements causing delayed receipts and errors.",
    ]:
        bullet(doc, item)

    heading(doc, "3.5 Payments, Currency and Tax Context", 2)
    para(
        doc,
        "AutoBay must operate in Kenyan Shillings (KES) as the primary currency, with amounts "
        "stored in minor units (cents) to avoid floating-point errors. M-Pesa integration should "
        "use Safaricom Daraja APIs — primarily Lipa Na M-Pesa Online (STK Push / M-Pesa Express) "
        "with server-side callbacks and STK Query verification. Frontend-reported success must "
        "never finalise a payment.",
    )
    para(
        doc,
        "For tax compliance, KRA eTIMS (Electronic Tax Invoice Management System) requires "
        "electronic invoices for most businesses. Integration options include OSCU (always-online) "
        "and VSCU (local control unit for bulk/offline-capable scenarios). eTIMS is recommended "
        "as a Phase 5 deliverable after core POS is stable, because certification and sandbox "
        "testing are non-trivial.",
    )

    heading(doc, "3.6 Spare Parts Sourcing Research (Kenya)", 2)
    para(
        doc,
        "Research did not identify a widely available, documented public API from major Kenyan "
        "spare-parts wholesalers that AutoBay can legally and reliably call for live multi-supplier "
        "price comparison in MVP. Examples of market behaviour:",
    )
    for item in [
        "Parts Kenya / Onestop Garage & Autospares offer a B2B portal with live stock and trade pricing for account holders, but no public developer API is advertised.",
        "Local WhatsApp/phone quotation remains the dominant garage procurement pattern.",
        "Distributor ERP tools (e.g. SokoForce for auto spares) serve suppliers, not garage comparison APIs.",
        "International catalogue/price APIs (e.g. ECOM AE Catalog & Price PRO) exist for vehicle/part lookup and supplier offers, but feeds, currency and Kenyan landed-cost realism must be validated commercially; they are not a substitute for local Industrial Area suppliers.",
        "Some import-oriented portals integrate eBay/Autodoc-style sources with KES conversion and M-Pesa — useful reference patterns, not copyable proprietary systems.",
    ]:
        bullet(doc, item)
    para(
        doc,
        "Recommendation: Do not fabricate live scraping integrations. For MVP/Phase 4, implement a "
        "Supplier Directory + Manual Price Lists + Purchase Requisition / RFQ workflow with "
        "side-by-side comparison (price, availability, lead time, warranty, reliability score). "
        "Optionally evaluate licensed catalogue APIs later for fitment lookup, not as the sole "
        "procurement source of truth.",
    )

    heading(doc, "3.7 Research Conclusions", 2)
    para(
        doc,
        "The market validates demand for gate-to-gate digital garage systems in Kenya. AutoBay’s "
        "opportunity is to deliver a technically clean, customer-transparent, payment-integrity-first "
        "platform with honest Kenyan integration choices (Daraja, email-first notifications, "
        "practical supplier RFQs, planned eTIMS) and a path to SaaS scale.",
    )


def section_users(doc):
    heading(doc, "4. Target Users and Role Definitions", 1)
    para(
        doc,
        "Industry terminology below is recommended for product copy and training materials. "
        "Roles map to RBAC permissions enforced on the API.",
    )
    add_table(
        doc,
        ["Role", "Industry term / focus", "Primary system use"],
        [
            ["Super Administrator", "Platform operator", "Tenants, global config, break-glass support (SaaS stage)"],
            ["Garage Owner", "Proprietor / Managing Director", "Dashboards, financials, staff oversight, configuration"],
            ["Branch Manager", "Branch / Site Manager", "Day-to-day branch KPIs, escalations, local staff"],
            ["Garage Administrator", "Office Admin", "Master data, users, catalogue maintenance"],
            ["Service Advisor", "Service Consultant / SA", "Reception, job cards, customer communication, quotations"],
            ["Workshop Manager", "Shop Foreman / Controller", "Bay board, assignments, priorities, QA release"],
            ["Mechanic / Technician", "Technician", "Tasks, findings, time, parts requests, photos"],
            ["Inventory Manager", "Stores Controller", "Stock, issues/returns, adjustments, reorder"],
            ["Procurement Officer", "Buyer", "POs, supplier RFQs, GRNs, supplier invoices"],
            ["Cashier", "Accounts / Cashier", "Invoices, receipts, payments, refunds (authorised)"],
            ["Customer", "Vehicle Owner / Fleet Contact", "Portal: book, track, approve, pay, history"],
        ],
        col_widths=[1.8, 2.2, 2.8],
    )

    heading(doc, "4.1 Role Narratives", 2)
    narratives = {
        "Garage Owner": "Needs a single pane of glass for revenue, WIP, debtors, stock risk and staff productivity without living inside every job card.",
        "Service Advisor": "Owns the customer relationship at the counter and on the phone; creates intake records, manages expectations and drives quotation approvals.",
        "Workshop Manager": "Orchestrates capacity across bays and technicians; unblocks parts and QA gates before collection.",
        "Technician": "Executes assigned work, records reality (findings, time, parts used) and should not alter prices or final invoices.",
        "Inventory / Procurement": "Protects stock integrity and cost of goods; compares suppliers and prevents jobs from stalling on missing parts.",
        "Cashier": "Converts approved work into invoices and verified payments; handles deposits, balances and controlled refunds.",
        "Customer": "Wants certainty: what is wrong, what it costs, when it will be ready, and a clean payment path.",
    }
    for k, v in narratives.items():
        para(doc, f"{k}: {v}", bold=False)


def section_modules(doc):
    heading(doc, "5. Functional Requirements by Module", 1)
    para(
        doc,
        "Each module lists purpose, key features, primary users, permissions notes, inputs/outputs "
        "and dependencies. Backend permission checks are mandatory for all mutating operations.",
    )

    modules = [
        (
            "A. Authentication and User Management",
            "Secure identity, sessions and RBAC for staff and customers.",
            [
                "Email/phone registration and login; staff accounts provisioned by admins",
                "JWT access tokens + rotating refresh tokens (httpOnly secure cookies or secure storage strategy documented at implementation)",
                "Password reset via time-limited tokens; account activate/deactivate",
                "Role and permission assignment; optional branch scoping",
                "Audit log of auth events (login failures, resets, role changes)",
                "Session revocation on password change and admin lock",
            ],
            "All users",
            "Credentials, roles",
            "Tokens, user profiles",
            "Notifications (email)",
        ),
        (
            "B. Customer Relationship Management (CRM)",
            "Maintain customer master data and relationship history.",
            [
                "Profiles with contacts, preferred communication channel, segmentation tags",
                "Vehicle portfolio link; service and communication history",
                "Outstanding balances and notes (internal)",
                "Corporate/fleet customer flag (Phase 2 expansion)",
            ],
            "Advisor, Admin, Owner, Customer (self)",
            "Customer details",
            "Customer record, history views",
            "Vehicles, Work Orders, Invoices",
        ),
        (
            "C. Vehicle Management",
            "Register and track vehicles across ownership and service life.",
            [
                "Registration number (number plate), make, model, year, colour",
                "VIN/chassis, engine number (optional), fuel type",
                "Odometer history; ownership association (one customer primary; transfer support later)",
                "Documents/images; full service history across job cards",
                "Customer may manage multiple vehicles",
            ],
            "Advisor, Customer, Admin",
            "Vehicle attributes, media",
            "Vehicle profile",
            "CRM, Attachments",
        ),
        (
            "D. Vehicle Reception and Job Card Management",
            "Core intake: convert physical arrival (or appointment) into a controlled Work Order / Job Card.",
            [
                "Search/create customer; select/register vehicle",
                "Capture reported problem, customer description, mileage, fuel level, visible condition",
                "Damage map / scratch-dent notes; inspection photos; accessories & belongings checklist",
                "Service category, customer instructions, assigned service advisor",
                "Generate unique Job Card / Work Order number",
                "Printable branded intake document with T&Cs and acknowledgement/signature section",
                "Email confirmation to customer; portal visibility",
                "Distinguish preliminary estimate from approved charges",
            ],
            "Service Advisor (primary), Workshop Manager",
            "Customer, vehicle, condition, media",
            "Job Card WC-YYYY-##### , PDF, notifications",
            "CRM, Vehicles, Appointments, Notifications, Attachments",
        ),
        (
            "E. Service Inspection and Diagnostics",
            "Structured findings that feed quotations and customer trust.",
            [
                "Configurable inspection checklists by vehicle category",
                "Findings severity, recommendations, labour/parts hints",
                "Technician observations; additional faults; photos",
                "Diagnostic report visible to customer after advisor release",
            ],
            "Technician, Advisor, Workshop Manager",
            "Checklist responses, media",
            "Inspection report",
            "Work Orders, Quotations",
        ),
        (
            "F. Quotation and Estimate Management",
            "Price proposed work and obtain explicit customer approval.",
            [
                "Lines for labour, parts, packages; discounts; tax lines",
                "Versioned quotations; revise without destroying history",
                "Customer approve/reject (portal or advisor-assisted)",
                "Additional work mid-job requires new approval cycle",
                "Estimates are not invoices and must not auto-post revenue",
            ],
            "Advisor, Customer, Owner (override policies)",
            "Catalogue prices, findings",
            "Quotation document + status",
            "Service Catalogue, Inventory, Work Orders",
        ),
        (
            "G. Workshop and Job Management",
            "Execute approved work with visibility and QA.",
            [
                "Lifecycle statuses (see Appendix B)",
                "Technician allocation, priorities, task checklists",
                "Progress updates, notes, time tracking, parts consumption",
                "QA checklist and release; handover to cashier/collection",
                "On-hold, cancelled, rejected states with reasons",
            ],
            "Workshop Manager, Technician, Advisor",
            "Assignments, task updates",
            "Status transitions, labour time",
            "Quotations, Inventory, QA",
        ),
        (
            "H. Customer Appointment Booking",
            "Remote booking distinct from physical intake.",
            [
                "Select vehicle, service category, problem description",
                "Slot availability by branch/bay capacity rules; prevent double booking",
                "Confirm, reschedule, cancel; reminders",
                "Convert confirmed appointment → reception / job card on arrival",
            ],
            "Customer, Advisor, Admin",
            "Slot selection",
            "Appointment record",
            "Vehicles, Notifications, Reception",
        ),
        (
            "I. Service Catalogue and Pricing",
            "Governed price book for labour and packages.",
            [
                "Categories, packages, labour rates, fixed/variable pricing",
                "Optional vehicle-class specific prices; discount rules; tax configuration",
                "Pricing history; only authorised admins change prices",
            ],
            "Admin, Owner",
            "Price definitions",
            "Catalogue versions",
            "Quotations, Invoices",
        ),
        (
            "J. Inventory and Spare Parts Management",
            "Stocked parts plus support for outsourced parts.",
            [
                "Parts catalogue: SKU, OEM/aftermarket, suppliers, buy/sell prices",
                "Quantities, min levels, movements, reservations against jobs",
                "Adjustments, reorder alerts, usage against work orders",
                "External comparison via supplier RFQs (not fake live APIs)",
            ],
            "Inventory Manager, Procurement, Technician (request)",
            "Stock events",
            "Stock ledger",
            "Procurement, Work Orders",
        ),
        (
            "K. Procurement and Supplier Management",
            "Buy parts with approval and receiving controls.",
            [
                "Supplier registry and performance notes",
                "Purchase requisitions → POs → GRN → supplier invoice tracking",
                "Quotation comparison records; payment status to suppliers",
            ],
            "Procurement, Inventory, Owner (approvals)",
            "Requisition lines",
            "PO/GRN documents",
            "Inventory, Finance",
        ),
        (
            "L. Point of Sale (POS) and Billing",
            "Monetise approved work inside the job lifecycle.",
            [
                "Retrieve job card; invoice approved services/parts only",
                "Discounts with authorisation; deposits; partial payments; balances",
                "Receipts; refunds/reversals with dual control",
                "Payment methods: M-Pesa, cash, bank transfer, card (when provider available)",
                "Customer visibility of estimates, invoices, receipts",
            ],
            "Cashier, Owner, Customer (pay/view)",
            "Approved lines, tender",
            "Invoice, payment, receipt",
            "Quotations, Daraja, Notifications",
        ),
        (
            "M. Customer Portal",
            "Transparent self-service experience.",
            [
                "Register/login, profile, multi-vehicle management",
                "Bookings, job tracking, inspections, quotation approvals",
                "Invoices, M-Pesa pay, receipts, history, feedback",
            ],
            "Customer",
            "Self-service actions",
            "Portal views + transactions",
            "All customer-facing modules",
        ),
        (
            "N. Notifications and Communication",
            "Event-driven messaging with provider abstraction.",
            [
                "Email in Phase 1 for confirmations, reminders, approvals, ready notices",
                "Provider interface enabling SMS/WhatsApp later",
                "Preferencing and opt-out where legally required",
            ],
            "System + all actors as recipients",
            "Domain events",
            "Message delivery logs",
            "All modules emitting events",
        ),
        (
            "O. Garage Administration Dashboard",
            "Owner/manager operational and financial visibility.",
            [
                "KPIs: customers, vehicles, appointments, active/overdue jobs",
                "Revenue, outstanding invoices, payments, expenses",
                "Inventory alerts, supplier performance, technician workload, CSAT",
            ],
            "Owner, Branch Manager",
            "Aggregated queries",
            "Dashboard widgets/reports",
            "Reporting module",
        ),
        (
            "P. Staff Management and Accountability",
            "People, skills and workload.",
            [
                "Staff profiles, roles, departments, skills, schedules",
                "Workload and activity history; performance metrics (Phase 6 depth)",
            ],
            "Owner, Admin, Workshop Manager",
            "Staff master data",
            "Assignments & reports",
            "Auth, Workshop",
        ),
        (
            "Q. Reports and Analytics",
            "Decision support beyond operational dashboards.",
            [
                "Revenue, profitability, category mix, parts vs labour",
                "Inventory valuation, debtors, supplier spend",
                "Technician productivity, appointment conversion, retention",
            ],
            "Owner, Branch Manager",
            "Date/branch filters",
            "Exportable reports",
            "Financial & ops data",
        ),
        (
            "R. Audit Trail and System Security",
            "Accountability and data protection controls.",
            [
                "Immutable-ish audit entries for create/update/approve/status/payment events",
                "Actor, timestamp, before/after summary, IP/user-agent where available",
                "Hardening: validation, secure uploads, retention policies",
            ],
            "Owner, Super Admin",
            "Security events",
            "Audit query UI",
            "All modules",
        ),
    ]

    for title, purpose, features, users, inputs, outputs, deps in modules:
        heading(doc, title, 2)
        para(doc, f"Purpose: {purpose}")
        para(doc, "Key features:", bold=True)
        for f in features:
            bullet(doc, f)
        add_table(
            doc,
            ["Attribute", "Detail"],
            [
                ["Primary users", users],
                ["Inputs", inputs],
                ["Outputs", outputs],
                ["Dependencies", deps],
            ],
            col_widths=[1.6, 5.2],
        )


def section_nfr(doc):
    heading(doc, "6. Non-Functional Requirements", 1)
    add_table(
        doc,
        ["Category", "Requirement"],
        [
            ["Performance", "API p95 < 500ms for standard reads on VPS/HCode sizing; workshop board refresh usable on 4G"],
            ["Availability", "Target 99.5% MVP; maintenance windows communicated"],
            ["Scalability", "Single garage → multi-branch → multi-tenant without domain rewrite"],
            ["Security", "TLS everywhere; password hashing (Argon2/bcrypt); RBAC on API; secrets in env"],
            ["Reliability", "DB transactions for stock and payments; idempotent payment callbacks"],
            ["Usability", "Mobile-responsive staff and customer UIs; critical flows ≤ 3 primary screens"],
            ["Maintainability", "Modular monolith, typed contracts, OpenAPI, automated tests"],
            ["Observability", "Structured logs, error tracking, uptime checks"],
            ["Localisation", "KES currency formatting; en-KE copy; timezone Africa/Nairobi"],
            ["Accessibility", "WCAG 2.1 AA contrast targets for core flows"],
        ],
        col_widths=[1.8, 5.0],
    )


def section_workflows(doc):
    heading(doc, "7. End-to-End Business Workflows", 1)

    workflow_block(
        doc,
        "7.1 Walk-in Customer Reception",
        {
            "Initiating user": "Service Advisor",
            "Preconditions": "Staff authenticated; branch open; reception queue available",
            "Steps": "Greet → search/create customer → select/create vehicle → capture complaint & condition → photos → belongings → create Job Card → print/sign → email customer",
            "System actions": "Allocate JC number; status=RECEIVED; store attachments; write audit; enqueue email",
            "Notifications": "Email job card summary to customer",
            "Status transitions": "→ RECEIVED → INSPECTION_PENDING",
            "Approvals": "Customer acknowledgement of intake terms",
            "Expected outcome": "Active job card visible to workshop and customer portal",
            "Exceptions": "Unknown plate; customer refuses photos; system offline → documented paper fallback then later capture",
        },
    )
    workflow_block(
        doc,
        "7.2 New Customer and Vehicle Registration",
        {
            "Initiating user": "Advisor or Customer (portal)",
            "Preconditions": "Unique phone/email rules configured",
            "Steps": "Capture identity & contacts → consent/privacy notice → add vehicle details → verify plate uniqueness per garage",
            "System actions": "Create customer + vehicle; optional activation email",
            "Notifications": "Welcome/activation email",
            "Status transitions": "N/A (master data)",
            "Approvals": "Privacy consent recorded",
            "Expected outcome": "Customer can own multiple vehicles",
            "Exceptions": "Duplicate phone; incomplete VIN tolerated with warning",
        },
    )
    workflow_block(
        doc,
        "7.3 Existing Customer Vehicle Reception",
        {
            "Initiating user": "Service Advisor",
            "Preconditions": "Customer and vehicle exist",
            "Steps": "Search by phone/plate → confirm identity → update odometer → intake as 7.1",
            "System actions": "Link history; show open balances warning",
            "Notifications": "Job card email",
            "Status transitions": "→ RECEIVED",
            "Approvals": "Intake acknowledgement",
            "Expected outcome": "Faster intake using prior data",
            "Exceptions": "Ownership dispute; outstanding debt policy hold",
        },
    )
    workflow_block(
        doc,
        "7.4 Appointment Booking",
        {
            "Initiating user": "Customer (portal) or Advisor",
            "Preconditions": "Vehicle registered; slot rules configured",
            "Steps": "Select vehicle/service → pick slot → describe issue → confirm",
            "System actions": "Reserve slot; prevent double booking; create appointment ≠ job card",
            "Notifications": "Confirmation + reminder emails",
            "Status transitions": "BOOKED → REMINDED → ARRIVED/CANCELLED/NO_SHOW",
            "Approvals": "None beyond customer confirmation",
            "Expected outcome": "Capacity-safe booking",
            "Exceptions": "Slot race condition → retry; late arrival grace policy",
        },
    )
    workflow_block(
        doc,
        "7.5 Vehicle Inspection",
        {
            "Initiating user": "Technician / Advisor",
            "Preconditions": "Job in INSPECTION_PENDING",
            "Steps": "Complete checklist → photos → preliminary findings → submit",
            "System actions": "Store report; status → DIAGNOSIS_IN_PROGRESS or AWAITING_CUSTOMER_APPROVAL if quote ready",
            "Notifications": "Optional inspection-complete email",
            "Status transitions": "INSPECTION_PENDING → DIAGNOSIS_IN_PROGRESS",
            "Approvals": "Advisor may release report to customer",
            "Expected outcome": "Evidence-backed findings",
            "Exceptions": "Unsafe vehicle → ON_HOLD",
        },
    )
    workflow_block(
        doc,
        "7.6 Diagnosis and Quotation Generation",
        {
            "Initiating user": "Advisor (with technician input)",
            "Preconditions": "Findings available; catalogue prices current",
            "Steps": "Build labour/parts lines → tax/discount → send quotation",
            "System actions": "Create quotation version; status AWAITING_CUSTOMER_APPROVAL",
            "Notifications": "Approval request email with portal link",
            "Status transitions": "→ AWAITING_CUSTOMER_APPROVAL",
            "Approvals": "Pending customer",
            "Expected outcome": "Clear estimate distinct from invoice",
            "Exceptions": "Missing part price → provisional line flagged",
        },
    )
    workflow_block(
        doc,
        "7.7 Customer Approval",
        {
            "Initiating user": "Customer",
            "Preconditions": "Quotation issued",
            "Steps": "Review lines/photos → approve/reject/partial approve (Phase 2 partial lines)",
            "System actions": "Record decision + timestamp + actor; lock approved lines",
            "Notifications": "Notify advisor/workshop",
            "Status transitions": "APPROVED or REJECTED / ON_HOLD",
            "Approvals": "Customer decision required before chargeable work",
            "Expected outcome": "Authorised scope of work",
            "Exceptions": "Timeout → reminder; verbal approval must be advisor-captured with note (discouraged)",
        },
    )
    workflow_block(
        doc,
        "7.8 Parts Procurement",
        {
            "Initiating user": "Procurement / Inventory",
            "Preconditions": "Approved parts requirement; insufficient reserved stock",
            "Steps": "Create requisition → request supplier quotes → compare → PO → GRN → stock in → reserve to job",
            "System actions": "Status AWAITING_PARTS while blocking; release when reserved",
            "Notifications": "Delay notice to customer if SLA breached",
            "Status transitions": "APPROVED → AWAITING_PARTS → IN_PROGRESS",
            "Approvals": "PO approval by threshold (Owner/Manager)",
            "Expected outcome": "Parts available with cost trail",
            "Exceptions": "Supplier failure → alternate supplier comparison",
        },
    )
    workflow_block(
        doc,
        "7.9 Workshop Task Assignment",
        {
            "Initiating user": "Workshop Manager",
            "Preconditions": "Approved scope; parts available or not required",
            "Steps": "Assign technician/bay/priority → create tasks",
            "System actions": "Workload checks; status IN_PROGRESS",
            "Notifications": "Technician assignment notice (in-app)",
            "Status transitions": "→ IN_PROGRESS",
            "Approvals": "None",
            "Expected outcome": "Clear ownership of work",
            "Exceptions": "Skill mismatch → reassign",
        },
    )
    workflow_block(
        doc,
        "7.10 Repair Execution",
        {
            "Initiating user": "Technician",
            "Preconditions": "Assigned tasks",
            "Steps": "Start/stop time → consume parts → notes/photos → mark tasks done; raise extra work if found",
            "System actions": "Ledger stock issues; extra work spawns quotation revision",
            "Notifications": "Extra-work approval request to customer",
            "Status transitions": "May return to AWAITING_CUSTOMER_APPROVAL",
            "Approvals": "Extra work requires approval",
            "Expected outcome": "Completed repair evidence",
            "Exceptions": "Part failure on fitment → procurement loop",
        },
    )
    workflow_block(
        doc,
        "7.11 Quality Inspection",
        {
            "Initiating user": "Workshop Manager / QA",
            "Preconditions": "Technician marks work complete",
            "Steps": "QA checklist → pass/fail → fail returns to IN_PROGRESS",
            "System actions": "Status QUALITY_CHECK → COMPLETED / IN_PROGRESS",
            "Notifications": "Internal",
            "Status transitions": "QUALITY_CHECK → COMPLETED → READY_FOR_COLLECTION",
            "Approvals": "QA sign-off mandatory before ready",
            "Expected outcome": "Fit-for-purpose release",
            "Exceptions": "Comeback flag if post-collection rework",
        },
    )
    workflow_block(
        doc,
        "7.12 Invoice Generation",
        {
            "Initiating user": "Cashier / Advisor",
            "Preconditions": "Approved completed (or deposit) scope policy",
            "Steps": "Load approved lines → apply authorised discount → generate invoice",
            "System actions": "Invoice number; financial posting; eTIMS hook (Phase 5)",
            "Notifications": "Invoice email",
            "Status transitions": "Billing state OPEN/PARTIAL/PAID",
            "Approvals": "Discount thresholds",
            "Expected outcome": "Invoice ≠ estimate; immutable after issue (credit notes for corrections)",
            "Exceptions": "Scope drift detected → block until re-approval",
        },
    )
    workflow_block(
        doc,
        "7.13 POS Payment (Cash / Bank / Card)",
        {
            "Initiating user": "Cashier",
            "Preconditions": "Invoice open",
            "Steps": "Select method → capture reference → allocate to invoice → receipt",
            "System actions": "Payment record; balance update; audit",
            "Notifications": "Receipt email",
            "Status transitions": "Invoice PAID/PARTIAL",
            "Approvals": "Refunds require elevated role",
            "Expected outcome": "Reconciled tender",
            "Exceptions": "Overpayment → credit balance policy",
        },
    )
    workflow_block(
        doc,
        "7.14 M-Pesa Payment (Daraja STK Push)",
        {
            "Initiating user": "Customer (portal) or Cashier (assisted)",
            "Preconditions": "Invoice open; Daraja credentials configured; HTTPS callback URL",
            "Steps": "Initiate STK Push → customer enters PIN → Daraja callback → backend verifies (callback + optional STK Query) → mark payment success → receipt",
            "System actions": "Create PaymentAttempt PENDING; idempotent callback handling; store MpesaReceiptNumber; never trust UI alone",
            "Notifications": "Payment confirmation email",
            "Status transitions": "PENDING → SUCCESS/FAILED/CANCELLED",
            "Approvals": "Customer PIN on handset",
            "Expected outcome": "Verified payment linked to invoice",
            "Exceptions": "Callback loss → poll STK Query; user cancel ResultCode 1032; timeout retry policy",
        },
    )
    workflow_block(
        doc,
        "7.15 Vehicle Collection",
        {
            "Initiating user": "Advisor / Cashier",
            "Preconditions": "READY_FOR_COLLECTION; payment policy satisfied (paid or authorised credit)",
            "Steps": "Verify identity → review belongings → collection signature → release gate pass",
            "System actions": "Status COLLECTED; close job",
            "Notifications": "Thank-you + feedback request",
            "Status transitions": "→ COLLECTED",
            "Approvals": "Payment clearance",
            "Expected outcome": "Vehicle released with audit trail",
            "Exceptions": "Third-party collector requires authorisation note",
        },
    )
    workflow_block(
        doc,
        "7.16 Post-Service Feedback",
        {
            "Initiating user": "Customer",
            "Preconditions": "Job collected",
            "Steps": "Rate service; optional comments",
            "System actions": "Store CSAT; flag low scores for owner",
            "Notifications": "Reminder once",
            "Status transitions": "N/A",
            "Approvals": "N/A",
            "Expected outcome": "Quality signal for management",
            "Exceptions": "Spam/abuse moderation",
        },
    )
    workflow_block(
        doc,
        "7.17 Future Service Reminders",
        {
            "Initiating user": "System scheduler",
            "Preconditions": "Service interval rules by category/mileage/date",
            "Steps": "Evaluate due vehicles → send reminder → optional booking CTA",
            "System actions": "Create reminder records; avoid duplicate spam",
            "Notifications": "Email (SMS later)",
            "Status transitions": "N/A",
            "Approvals": "Marketing consent where required",
            "Expected outcome": "Retention and bay utilisation",
            "Exceptions": "Unsubscribed customers skipped",
        },
    )


def section_permissions(doc):
    heading(doc, "8. Role and Permission Matrix", 1)
    para(
        doc,
        "Legend: C=Create, R=Read, U=Update, D=Deactivate/Delete, A=Approve, X=Execute/Special. "
        "Empty = no access. Enforcement is server-side.",
    )
    # Compact matrix for key capabilities
    headers = ["Capability", "Owner", "Branch Mgr", "Admin", "Advisor", "WS Mgr", "Tech", "Inventory", "Procure", "Cashier", "Customer"]
    rows = [
        ["Manage staff & roles", "C/U/D", "U*", "C/U", "", "", "", "", "", "", ""],
        ["Change price catalogue", "A/U", "", "U", "", "", "", "", "", "", ""],
        ["Create job card / reception", "R", "R", "R", "C/U", "R", "R", "", "", "R", "R*"],
        ["Update job status (ops)", "R", "U", "", "U*", "U", "U*", "", "", "", "R"],
        ["Assign technicians", "", "A", "", "", "A", "", "", "", "", ""],
        ["Create/send quotation", "R", "R", "", "C/U", "R", "R", "", "", "", "R"],
        ["Approve quotation", "A*", "A*", "", "", "", "", "", "", "", "A"],
        ["Manage inventory", "R", "R", "", "", "", "Xreq", "C/U", "R", "", ""],
        ["Approve purchases", "A", "A*", "", "", "", "", "", "C/U", "", ""],
        ["Generate invoice", "R", "R", "", "C*", "", "", "", "", "C", "R"],
        ["Receive payments", "R", "R", "", "", "", "", "", "", "X", "X*"],
        ["Issue refunds", "A", "A*", "", "", "", "", "", "", "X*", ""],
        ["View financial reports", "R", "R", "R*", "", "", "", "", "", "R*", ""],
        ["Access audit logs", "R", "R*", "R*", "", "", "", "", "", "", ""],
        ["System configuration", "U", "", "U", "", "", "", "", "", "", ""],
    ]
    add_table(doc, headers, rows)
    para(
        doc,
        "* Restricted by policy (own branch, own jobs, assisted customer pay, or dual-control). "
        "Super Administrator (SaaS) has break-glass access with mandatory audit.",
    )


def section_additional(doc):
    heading(doc, "9. Additional Features Roadmap", 1)
    heading(doc, "9.1 MVP Essentials", 2)
    for i in [
        "Digital vehicle inspection with before photos",
        "Customer digital approval of quotations",
        "Email notifications for key lifecycle events",
        "QR code on job card linking to portal status",
        "Quality check gate before collection",
        "M-Pesa STK Push with verified callbacks",
        "Basic service reminders by date",
    ]:
        bullet(doc, i)
    heading(doc, "9.2 Phase 2 Enhancements", 2)
    for i in [
        "After photos and customer feedback ratings",
        "SMS/WhatsApp provider connectors",
        "Mileage-based preventive maintenance schedules",
        "Comeback/rework management",
        "Fleet/corporate accounts with approval hierarchies",
        "Loyalty points (simple)",
        "Expense management for workshop overheads",
        "Per-line quotation approve/decline",
    ]:
        bullet(doc, i)
    heading(doc, "9.3 Future Enterprise Features", 2)
    for i in [
        "Multi-garage SaaS tenancy and billing",
        "Insurance repair workflows and assessor portals",
        "Warranty tracking across parts/labour",
        "Advanced profitability and forecasting analytics",
        "AI-assisted diagnostic summary drafts (human-reviewed only)",
        "Offline-capable technician mobile apps",
        "KRA eTIMS certified invoicing",
        "Open partner API marketplace",
    ]:
        bullet(doc, i)


def section_uiux(doc):
    heading(doc, "10. UI/UX Design Direction", 1)
    heading(doc, "10.1 Research-led Visual Identity", 2)
    para(
        doc,
        "Premium automotive SaaS products favour dark precision accents against clean light "
        "workspaces rather than generic purple gradients or dense ‘admin grey’. AutoBay should "
        "feel like a modern mobility operations product: confident, calm and fast.",
    )
    para(doc, "Recommended identity:")
    for i in [
        "Foundation: deep navy (#0B1F3A) and charcoal (#111827) for brand chrome and primary actions in marketing surfaces.",
        "Surfaces: white / soft slate neutrals (#F8FAFC, #EEF2F7) for dense operational screens (reduces eye strain).",
        "Accent: restrained electric blue (#1F6FEB) for links/focus; amber (#F59E0B) reserved for warnings; emerald for success; red for destructive/critical only.",
        "Typography: distinctive but readable pairing — e.g. ‘DM Sans’ or ‘Plus Jakarta Sans’ for UI; avoid Inter-as-default sameness while staying highly legible on data tables.",
        "Status chips with consistent colour semantics across portals.",
        "Cards used only for interactive groupings; workshop board may use columns, not decorative card grids.",
        "Motion: subtle status transitions, skeleton loaders, and intake progress — not ornamental animation.",
    ]:
        bullet(doc, i)

    heading(doc, "10.2 Portal Distinction", 2)
    para(
        doc,
        "Customer portal: marketing-grade landing, simplified dashboard, large status timeline, "
        "photo-first inspection views, obvious Approve/Pay CTAs. Admin portal: high-density "
        "operations UI with persistent left navigation, table-heavy modules, keyboard-friendly "
        "reception flow and a live workshop board.",
    )

    heading(doc, "10.3 Navigation — Customer Portal", 2)
    for i in [
        "Landing → Register/Login → Dashboard",
        "My Vehicles → Appointments → Service Tracking → Job Details",
        "Inspections → Quotations → Invoices & Payments → History → Profile/Notifications",
    ]:
        bullet(doc, i)

    heading(doc, "10.4 Navigation — Admin Portal", 2)
    for i in [
        "Operations Dashboard",
        "Reception → Job Cards → Inspections → Quotations → Workshop Board → Appointments",
        "Customers → Vehicles → Technicians",
        "Inventory → Suppliers → Procurement",
        "POS & Billing → Payment Reconciliation → Reports",
        "Users & Roles → Settings → Audit Logs",
    ]:
        bullet(doc, i)

    heading(doc, "10.5 Key Interaction Notes", 2)
    for i in [
        "Reception is a guided stepper (customer → vehicle → condition → confirm) optimised for counter speed.",
        "Workshop board supports filter by bay/technician/status; drag-and-drop optional in Phase 2.",
        "Quotation approval on mobile uses sticky Approve/Reject with line summary above the fold.",
        "POS retrieves by job card number or plate; payment methods clearly separated; M-Pesa shows pending until verified.",
    ]:
        bullet(doc, i)


def section_architecture(doc):
    heading(doc, "11. System Architecture", 1)
    heading(doc, "11.1 Style: Modular Monolith", 2)
    para(
        doc,
        "AutoBay will start as a modular monolith: one deployable FastAPI backend with clear "
        "domain modules and one Vue 3 frontend (customer and admin apps can be route-separated "
        "or dual apps sharing a design system). Microservices are deferred until scale or team "
        "boundaries justify them.",
    )

    heading(doc, "11.2 Backend Modules", 2)
    for i in [
        "identity (auth, users, roles, permissions)",
        "crm (customers)",
        "fleet_vehicles (vehicles, odometer)",
        "appointments",
        "workshop (reception, work orders, inspections, tasks, QA)",
        "commercial (catalogue, quotations, invoices, payments)",
        "inventory (parts, stock ledger, reservations)",
        "procurement (suppliers, RFQs, POs, GRNs)",
        "notifications",
        "reports",
        "audit",
        "integrations (daraja, email, future etims/sms)",
    ]:
        bullet(doc, i)

    heading(doc, "11.3 Frontend Architecture", 2)
    for i in [
        "Vue 3 + TypeScript + Vite + Composition API",
        "Pinia stores per domain; Vue Router with auth guards",
        "Axios client with interceptors for JWT refresh and error normalisation",
        "Tailwind CSS + shared component library (AppTable, StatusBadge, PageHeader, etc.)",
        "Feature folders mirroring backend domains",
    ]:
        bullet(doc, i)

    heading(doc, "11.4 Cross-Cutting Concerns", 2)
    add_table(
        doc,
        ["Concern", "Approach"],
        [
            ["API conventions", "REST, /api/v1/..., JSON, problem+json style errors"],
            ["AuthN/Z", "JWT access + refresh; RBAC permissions checked in dependencies/services"],
            ["Notifications", "Domain events → NotificationService → EmailProvider interface"],
            ["Payments", "PaymentService orchestrates attempts; DarajaAdapter verifies; ledger updates transactional"],
            ["Files", "Local disk MVP; abstract ObjectStorage for S3-compatible later; virus/type checks"],
            ["Jobs", "Background worker (ARQ/RQ/Celery) for email and reminder scans"],
            ["Logging", "Structured JSON logs; correlation IDs"],
            ["DB", "SQLAlchemy 2.x + Alembic; SQLite dev; PostgreSQL recommended in production"],
        ],
        col_widths=[1.8, 5.0],
    )

    heading(doc, "11.5 High-Level Deployment View", 2)
    para(
        doc,
        "Browser → HTTPS → Nginx/Host reverse proxy → Vue static assets + FastAPI (Uvicorn) → "
        "SQLite/PostgreSQL; outbound HTTPS to Daraja and SMTP; callbacks inbound to /api/v1/payments/mpesa/callback.",
    )


def section_database(doc):
    heading(doc, "12. Database Conceptual Design", 1)
    para(
        doc,
        "The conceptual model emphasises relational integrity, financial auditability and "
        "historical preservation (soft deletes / immutable financial documents).",
    )
    heading(doc, "12.1 Core Entities", 2)
    entities = [
        "users, roles, permissions, role_permissions, user_roles",
        "branches, staff_profiles",
        "customers, customer_notes, communication_logs",
        "vehicles, vehicle_ownerships, odometer_readings, attachments",
        "appointments, appointment_slots_rules",
        "service_categories, service_packages, labour_rates, price_history",
        "work_orders (job cards), work_order_status_history",
        "inspections, inspection_items, inspection_findings",
        "quotations, quotation_items, quotation_approvals",
        "workshop_tasks, technician_time_entries",
        "parts, part_suppliers, stock_levels, stock_transactions, stock_reservations",
        "suppliers, purchase_requisitions, supplier_quotations, purchase_orders, po_items, goods_receipts",
        "invoices, invoice_items, payments, payment_attempts, payment_allocations, refunds",
        "notifications, notification_templates",
        "audit_logs",
    ]
    for e in entities:
        bullet(doc, e)

    heading(doc, "12.2 Important Relationships & Constraints", 2)
    for i in [
        "Customer 1—N Vehicles; Work Order belongs to one Customer + one Vehicle + one Branch.",
        "Quotation N versions per Work Order; only one ‘sent’ active version at a time.",
        "Invoice lines must reference approved quotation items or explicit authorised adjustments.",
        "Stock_transactions are append-only ledger entries; quantity on hand is derived or maintained via transactional updates.",
        "Payment_attempts are immutable state machines; success requires provider reference uniqueness.",
        "Unique job_card_number per garage/tenant; unique plate per garage with normalised formatting.",
        "All money fields stored as integer minor units (KES cents) + currency code.",
    ]:
        bullet(doc, i)


def section_api(doc):
    heading(doc, "13. API Design Overview", 1)
    heading(doc, "13.1 Conventions", 2)
    for i in [
        "Base path: /api/v1",
        "Auth: Authorization: Bearer <access_token>",
        "Naming: plural nouns; nested resources where ownership is strong (e.g. /customers/{id}/vehicles)",
        "Validation: Pydantic models; 422 on validation errors",
        "Errors: { code, message, details, correlation_id }",
        "Pagination: ?page=&page_size= with total counts",
        "Idempotency-Key header for payment initiation and PO submission",
        "OpenAPI generated by FastAPI; versioned when breaking changes occur",
    ]:
        bullet(doc, i)

    heading(doc, "13.2 Representative Endpoint Catalogue", 2)
    add_table(
        doc,
        ["Domain", "Examples"],
        [
            ["Auth", "POST /auth/register, /auth/login, /auth/refresh, /auth/forgot-password, /auth/reset-password"],
            ["Customers", "GET/POST /customers, GET/PATCH /customers/{id}"],
            ["Vehicles", "GET/POST /vehicles, GET/PATCH /vehicles/{id}, POST /vehicles/{id}/odometer"],
            ["Appointments", "GET /appointments/slots, POST /appointments, POST /appointments/{id}/cancel"],
            ["Reception / WO", "POST /work-orders/reception, GET /work-orders, GET /work-orders/{id}, POST /work-orders/{id}/status"],
            ["Inspections", "POST /work-orders/{id}/inspections, GET /inspections/{id}"],
            ["Quotations", "POST /work-orders/{id}/quotations, POST /quotations/{id}/send, POST /quotations/{id}/approve"],
            ["Workshop", "GET /workshop/board, POST /tasks, PATCH /tasks/{id}, POST /tasks/{id}/time"],
            ["Inventory", "GET/POST /parts, POST /stock/adjustments, POST /stock/reservations"],
            ["Suppliers/Proc", "CRUD /suppliers, POST /purchase-orders, POST /goods-receipts"],
            ["Invoices", "POST /invoices, GET /invoices/{id}, POST /invoices/{id}/credit-notes"],
            ["Payments", "POST /payments/cash, POST /payments/mpesa/stk-push, POST /payments/mpesa/callback, GET /payments/{id}"],
            ["Notifications", "GET /notifications, PATCH /notifications/{id}/read"],
            ["Reports", "GET /reports/revenue, /reports/wip, /reports/inventory-valuation"],
            ["Admin", "CRUD /users, /roles, GET /audit-logs, PATCH /settings"],
        ],
        col_widths=[1.6, 5.2],
    )


def section_integrations(doc):
    heading(doc, "14. Third-Party Integration Assessment", 1)

    heading(doc, "14.1 Safaricom Daraja (M-Pesa)", 2)
    para(
        doc,
        "Recommended primary rail: Lipa Na M-Pesa Online (STK Push / M-Pesa Express) against "
        "Paybill or Till. Use Daraja OAuth client credentials, initiate STK Push from backend, "
        "receive asynchronous callback, and confirm with STK Push Query when callback is delayed "
        "or ambiguous. Production requires go-live appraisal with Safaricom and a passkey.",
    )
    para(doc, "Security & integrity controls:")
    for i in [
        "Store Consumer Key/Secret and Passkey only in server environment variables.",
        "Treat callbacks as untrusted: match CheckoutRequestID, verify amount/phone, enforce idempotency on MpesaReceiptNumber.",
        "Do not mark invoices paid on HTTP 200 from stkpush acceptance — that only means prompt sent.",
        "Log raw callback payloads securely for reconciliation; support statement import as Phase 2 fallback.",
        "Support C2B Paybill validation/confirmation later for customers who pay without STK.",
    ]:
        bullet(doc, i)

    heading(doc, "14.2 Email", 2)
    para(
        doc,
        "Phase 1 via SMTP or transactional provider (e.g. Amazon SES, Mailgun, or Host Africa mail) "
        "behind EmailProvider interface. Templates versioned in code or DB.",
    )

    heading(doc, "14.3 SMS / WhatsApp (Future)", 2)
    para(
        doc,
        "Abstract Notifier interface with channel routing. Evaluate Africa’s Talking, Twilio, or "
        "Meta WhatsApp Business for Phase 2 — commercial accounts required; do not claim live "
        "integration until tested.",
    )

    heading(doc, "14.4 Spare Parts Data", 2)
    para(
        doc,
        "No MVP dependency on undocumented scraping. Implement manual supplier catalogues + RFQ. "
        "Optionally assess ECOM AE Catalog/Price PRO or OEM partner feeds for fitment/analog lookup "
        "under contract. Local B2B portals (e.g. Parts Kenya) may be engaged for private API "
        "partnerships later.",
    )

    heading(doc, "14.5 KRA eTIMS", 2)
    para(
        doc,
        "Plan OSCU or VSCU integration after POS stabilises. Requires sandbox testing and KRA "
        "certification for self-integration or use of a certified vendor. Invoices must eventually "
        "carry legally required tax invoice fields and transmission to KRA.",
    )


def section_security(doc):
    heading(doc, "15. Security, Privacy and Compliance", 1)
    heading(doc, "15.1 Kenya Data Protection Act, 2019", 2)
    para(
        doc,
        "AutoBay and its garage customers will process personal data (names, phones, vehicle "
        "identifiers, payment metadata). Under the Data Protection Act, 2019 and ODPC guidance, "
        "organisations that meet registration thresholds (generally ≥10 employees or ≥KES 5M "
        "turnover, among other rules) must register as data controllers/processors. Even when "
        "exempt from registration, principles of lawful, fair, transparent, purpose-limited and "
        "secure processing still apply.",
    )
    for i in [
        "Capture privacy notice and consent where appropriate at customer registration and marketing opt-in.",
        "Minimise data: do not store M-Pesa PINs or full unnecessary identity documents by default.",
        "Enable access/correction workflows; define retention schedules for job media and logs.",
        "Prefer Kenya/Africa hosting (Host Africa) to support localisation expectations where applicable.",
        "Breach response process aiming for ODPC notification timelines (72 hours where required).",
    ]:
        bullet(doc, i)

    heading(doc, "15.2 Application Security Controls", 2)
    for i in [
        "Argon2/bcrypt password hashing; lockout/rate limits on auth endpoints",
        "RBAC on every mutating API; deny by default",
        "ORM parameterisation; strict Pydantic validation",
        "CSP/XSS protections on frontend; careful handling of HTML in notes",
        "CSRF strategy for cookie-based refresh if used",
        "Secure file uploads: type/size limits, randomised storage names, authz on download",
        "Secrets only in environment; rotate Daraja keys on suspected exposure",
        "HTTPS only; HSTS at reverse proxy",
        "Regular encrypted database backups and restore tests",
        "Comprehensive audit trail for financial and approval events",
    ]:
        bullet(doc, i)


def section_hosting(doc):
    heading(doc, "16. Hosting and Deployment Assessment (Host Africa)", 1)
    heading(doc, "16.1 Why Shared Hosting Is Insufficient", 2)
    para(
        doc,
        "Ordinary PHP shared hosting does not reliably support long-running ASGI processes "
        "(Uvicorn/FastAPI), background workers, or custom reverse-proxy callback URLs. AutoBay "
        "requires either managed application hosting or a VPS/VM with root access.",
    )

    heading(doc, "16.2 Verified Host Africa Options", 2)
    add_table(
        doc,
        ["Option", "Fit for AutoBay", "Indicative pricing (public)", "Notes"],
        [
            [
                "HCode Python hosting",
                "Strong for MVP SaaS-style deploy",
                "From KSh 400/mo (Solo); Developer KSh 1,600/mo; Pro KSh 4,000/mo",
                "Explicit FastAPI support, managed PostgreSQL, SSL, Git deploy, workers, Redis; Vue/Node also supported",
            ],
            [
                "Linux VPS (Kenya DC)",
                "Strong for full control",
                "From ~KSh 480–1,600/mo entry; C4 ~KSh 1,600–3,200/mo class for 2 vCPU/4GB",
                "Root/SSH, Nginx, systemd, Ubuntu; self-manage backups/patching",
            ],
            [
                "Managed VPS DirectAdmin",
                "Possible but heavier/costlier",
                "From ~KSh 11,300/mo",
                "Better when wanting panel-managed VPS; overkill for early MVP",
            ],
        ],
        col_widths=[1.5, 1.6, 1.8, 1.9],
    )

    heading(doc, "16.3 Recommendation", 2)
    para(
        doc,
        "Recommended path: Develop on SQLite locally for speed, but design SQLAlchemy models to "
        "be PostgreSQL-ready. For first production deployment on Host Africa, prefer HCode "
        "Developer or Pro (managed FastAPI + PostgreSQL + SSL + daily backups + workers) OR "
        "Linux Cloud C4 VPS if the team wants full control of Nginx/Uvicorn/systemd. "
        "Do not use SQLite as the long-term production database once concurrent staff and "
        "payment callbacks matter — migrate early to PostgreSQL (HCode includes it).",
    )
    para(doc, "Reference production topology (VPS variant):")
    for i in [
        "Ubuntu LTS + Nginx (TLS via Let’s Encrypt) as reverse proxy",
        "Uvicorn/Gunicorn-ASGI for FastAPI behind systemd",
        "Vue build artefacts served as static files (or separate HCode static/Node app)",
        "PostgreSQL with nightly encrypted backups off-box",
        "Environment variables for Daraja/SMTP secrets",
        "Uptime monitoring and log rotation",
        "Custom domain DNS A/AAAA records at Host Africa DNS or external DNS",
    ]:
        bullet(doc, i)

    heading(doc, "16.4 Cost realism", 2)
    para(
        doc,
        "Early monthly infra can sit roughly in the KSh 1,600–8,000 band depending on HCode tier "
        "or VPS size, excluding domain, transactional email, SMS and Safaricom charges. Budget "
        "separately for staging.",
    )


def section_roadmap(doc):
    heading(doc, "17. Implementation Roadmap", 1)
    add_table(
        doc,
        ["Phase", "Focus", "Exit criteria"],
        [
            ["0 Discovery (this document)", "Research, BRD, architecture, hosting", "Document approved by stakeholders"],
            ["1 Foundation", "Repo, auth, RBAC, customers, vehicles, base UI, DB/migrations", "Staff can log in; CRUD customer/vehicle secured"],
            ["2 Garage Operations", "Reception, job cards, inspections, quotations, workshop board", "Walk-in job completable to QA without payments"],
            ["3 Customer Experience", "Portal, appointments, tracking, email, digital approvals", "Customer approves quote via portal"],
            ["4 Inventory & Procurement", "Parts, stock ledger, suppliers, RFQ/PO/GRN", "Parts reserved and issued to jobs"],
            ["5 POS & Finance", "Invoices, POS, Daraja STK, reconciliation, basic financial reports", "Verified M-Pesa payment closes invoice"],
            ["6 Management Analytics", "Dashboards, advanced reports, audit UX, productivity", "Owner weekly KPI pack automated"],
            ["7 Production Readiness", "Host Africa deploy, DNS/SSL, backups, security test, runbooks", "Production garage live on HTTPS"],
        ],
        col_widths=[2.0, 2.6, 2.2],
    )
    para(
        doc,
        "Dependency note: Phase 5 should not start without Phase 2 quotation approval rules. "
        "eTIMS certification is intentionally after Phase 5 core payments. SMS/WhatsApp after "
        "email abstraction exists (Phase 3).",
    )


def section_risks(doc):
    heading(doc, "18. Risks, Assumptions and Dependencies", 1)
    heading(doc, "18.1 Risks", 2)
    add_table(
        doc,
        ["Risk", "Impact", "Mitigation"],
        [
            ["Scope overload vs local competitors’ feature lists", "High", "Strict MVP phasing; transparency + payment integrity first"],
            ["Daraja go-live delays", "High", "Build adapter + sandbox early; cash/bank paths always available"],
            ["No local parts APIs", "Medium", "RFQ comparison module; avoid scraping"],
            ["eTIMS certification complexity", "High", "Defer; design invoice schema with tax fields early"],
            ["SQLite concurrency in production", "High", "PostgreSQL on Host Africa for production"],
            ["Staff adoption / poor connectivity", "Medium", "Mobile-responsive UI; simple reception stepper; later offline"],
            ["Data protection non-compliance", "High", "Privacy UX, RBAC, ODPC registration guidance for garage clients"],
        ],
        col_widths=[2.3, 1.0, 3.5],
    )
    heading(doc, "18.2 Assumptions", 2)
    for i in [
        "Initial deployment serves one garage brand (single tenant) with multi-branch fields prepared.",
        "Stakeholders will approve phased delivery rather than big-bang feature parity.",
        "Garage will obtain Paybill/Till and Daraja production credentials.",
        "Email deliverability will be configured (SPF/DKIM) on the chosen domain.",
    ]:
        bullet(doc, i)
    heading(doc, "18.3 Dependencies", 2)
    for i in [
        "Host Africa account and domain DNS control",
        "Safaricom Daraja app credentials",
        "SMTP or transactional email provider",
        "Stakeholder availability for workflow validation on real garage processes",
    ]:
        bullet(doc, i)


def section_recommendations(doc):
    heading(doc, "19. Recommendations and Future Enhancements", 1)
    numbered(doc, "Approve this BRD as the Phase 0 gate before coding modules.")
    numbered(doc, "Keep modular monolith; resist premature microservices.")
    numbered(doc, "Use PostgreSQL in first production deploy despite SQLite for local/dev.")
    numbered(doc, "Prioritise reception → quotation approval → verified M-Pesa as the spine of MVP value.")
    numbered(doc, "Implement supplier RFQ comparison rather than promising live Kenyan parts APIs.")
    numbered(doc, "Treat eTIMS as a compliance project with certification time, not a toggle.")
    numbered(doc, "Invest in customer portal transparency as the primary differentiator.")
    numbered(doc, "Add SMS/WhatsApp only after notification abstraction and message templates mature.")
    numbered(doc, "Revisit multi-tenant SaaS packaging after one garage runs successfully for 90 days.")


def section_references(doc):
    heading(doc, "20. Research References", 1)
    refs = [
        "Host Africa Linux VPS Kenya — https://www.hostafrica.ke/servers/linux-vps-servers/",
        "Host Africa HCode Python / FastAPI hosting — https://www.hostafrica.ke/hcode/python-hosting/",
        "Host Africa: Deploy a Python app on a VPS — https://hostafrica.co.za/blog/servers/deploy-python-app-from-github/",
        "Safaricom Daraja portal — https://daraja.safaricom.co.ke/apis",
        "Daraja STK Push / M-Pesa Express documentation (community OpenAPI references) — https://github.com/ByteGigs-Labs/daraja-openapi",
        "Tekmetric: Modern auto repair shop software features — https://tours.tekmetric.com/answers/modern-auto-repair-shop-software-features-to-look-for",
        "RepairPal blog: Top tools for repair shop management 2024 — https://blog.repairpal-shops.com/top-tools-for-repair-shop-management-in-2024/",
        "Shopmonkey vs Mitchell 1 comparison — https://www.shopmonkey.io/shopmonkey-vs-Mitchell1",
        "Avena Garage (Kenya) — https://garage.avenasoftware.co.ke/",
        "JMSURF Garage (Kenya) — https://jmsurfgarage.co.ke/",
        "MotiAutoCare (Kenya) — https://motiautocare.com/",
        "iTach AutoGarage Pro — https://garage.itach.net/",
        "Mech Connect features — https://mechconnect.africa/features",
        "Parts Kenya B2B portal — https://partskenya.com/",
        "SokoForce auto spares software (Kenya) — https://sokoforce.com/industries/auto-spares",
        "ECOM AE Catalog & Price API — https://www.ecomae.com/platform/api-services",
        "Kenya Data Protection Act, 2019 — https://new.kenyalaw.org/akn/ke/act/2019/24/eng@2022-12-31",
        "ODPC FAQs — https://www.odpc.go.ke/faqs/",
        "KRA eTIMS system-to-system integration — https://www.kra.go.ke/business/etims-electronic-tax-invoice-management-system/learn-about-etims/etims-system-to-system-integration",
        "Tax Procedures (Electronic Tax Invoice) Regulations, 2024 — https://new.kenyalaw.org/akn/ke/act/ln/2024/64",
    ]
    for r in refs:
        bullet(doc, r)


def appendices(doc):
    heading(doc, "Appendix A — Glossary", 1)
    add_table(
        doc,
        ["Term", "Meaning"],
        [
            ["Job Card / Work Order", "Authoritative record of a vehicle service engagement"],
            ["Service Intake / Reception", "Process of receiving vehicle and opening a job card"],
            ["Estimate / Quotation", "Proposed charges pending customer approval"],
            ["Invoice", "Formal request for payment for approved/completed work"],
            ["STK Push", "M-Pesa prompt initiated by merchant to customer handset"],
            ["GRN", "Goods Received Note — records stock received against a PO"],
            ["DVI", "Digital Vehicle Inspection"],
            ["WIP", "Work in Progress"],
            ["eTIMS", "KRA Electronic Tax Invoice Management System"],
            ["RBAC", "Role-Based Access Control"],
        ],
        col_widths=[2.2, 4.6],
    )

    heading(doc, "Appendix B — Job Status State Machine", 1)
    para(
        doc,
        "Primary happy path: RECEIVED → INSPECTION_PENDING → DIAGNOSIS_IN_PROGRESS → "
        "AWAITING_CUSTOMER_APPROVAL → APPROVED → AWAITING_PARTS (optional) → IN_PROGRESS → "
        "QUALITY_CHECK → COMPLETED → READY_FOR_COLLECTION → COLLECTED.",
    )
    para(
        doc,
        "Alternate states: ON_HOLD, REJECTED (quotation), CANCELLED, REWORK (comeback). "
        "Every transition records actor, timestamp and reason where applicable.",
    )

    heading(doc, "Appendix C — Screen Inventory", 1)
    heading(doc, "Customer portal", 2)
    for s in [
        "Landing", "Registration/Login", "Dashboard", "Vehicle portfolio", "Appointment booking",
        "Appointment history", "Service tracking", "Job card details", "Inspection reports",
        "Quotations & approvals", "Invoices & payments", "Service history", "Profile & notifications", "Feedback",
    ]:
        bullet(doc, s)
    heading(doc, "Admin portal", 2)
    for s in [
        "Operations dashboard", "Customer management", "Vehicle management", "Vehicle reception",
        "Job card management", "Inspection & diagnostics", "Quotation management", "Workshop board",
        "Appointment calendar", "Technician management", "Parts inventory", "Supplier management",
        "Procurement", "POS & billing", "Payment reconciliation", "Reports & analytics",
        "User & role management", "System configuration", "Audit logs",
    ]:
        bullet(doc, s)

    doc.add_paragraph()
    closing = doc.add_paragraph()
    closing.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = closing.add_run("— End of Document —")
    set_run_font(r, size=11, bold=True, color=NAVY)
    note = doc.add_paragraph()
    note.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = note.add_run("Awaiting review and approval before Phase 1 implementation begins.")
    set_run_font(r, size=10, color=GRAY)
    r.italic = True


def main():
    doc = Document()
    configure_styles(doc)
    section = doc.sections[0]
    section.top_margin = Cm(2.0)
    section.bottom_margin = Cm(2.0)
    section.left_margin = Cm(2.2)
    section.right_margin = Cm(2.2)

    footer = section.footer
    fp = footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = fp.add_run("AutoBay — Business Requirements & System Design v1.0 | Confidential | Page ")
    set_run_font(run, size=8, color=GRAY)
    add_page_number(fp)

    add_cover(doc)
    add_toc(doc)
    section_executive(doc)
    section_objectives(doc)
    section_research(doc)
    section_users(doc)
    section_modules(doc)
    section_nfr(doc)
    section_workflows(doc)
    section_permissions(doc)
    section_additional(doc)
    section_uiux(doc)
    section_architecture(doc)
    section_database(doc)
    section_api(doc)
    section_integrations(doc)
    section_security(doc)
    section_hosting(doc)
    section_roadmap(doc)
    section_risks(doc)
    section_recommendations(doc)
    section_references(doc)
    appendices(doc)

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    doc.save(OUTPUT)
    print(f"Wrote {OUTPUT}")


if __name__ == "__main__":
    main()
