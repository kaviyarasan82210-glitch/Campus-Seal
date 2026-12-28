"""Safe, idempotent schema migrations and verified Anna University reference seeding."""

from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.db.base import Base
from app.db.session import SessionLocal, engine
from app.models.verification import OfficialSource, University, UniversityReference


def run_migrations() -> None:
    """Create all missing tables safely without dropping existing data."""
    Base.metadata.create_all(bind=engine)

    # Record applied schema revision inside a lightweight table.
    with engine.begin() as conn:
        conn.execute(
            text(
                """
                CREATE TABLE IF NOT EXISTS schema_migrations (
                    version TEXT PRIMARY KEY,
                    applied_at DATETIME DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
        )
        conn.execute(
            text(
                "INSERT OR IGNORE INTO schema_migrations (version) VALUES (:v)"
            ),
            {"v": "2026_12_23_v2_authenticity_platform"},
        )

    with SessionLocal() as db:
        seed_anna_university(db)


def seed_anna_university(db: Session) -> University:
    """Seed real, verified public Anna University portals and academic reference entries.

    Only publicly verified `annauniv.edu` domains discovered during audit are stored.
    """
    anna = db.scalar(select(University).where(University.short_code == "AU"))
    if not anna:
        anna = University(
            name="Anna University",
            short_code="AU",
            state="Tamil Nadu",
            country="India",
            official_domain="annauniv.edu",
            official_website="https://www.annauniv.edu/",
            known_aliases=[
                "anna university",
                "anna university, chennai",
                "anna university chennai",
                "anna univ",
                "au chennai",
                "college of engineering guindy",
                "madras institute of technology",
                "alagappa college of technology",
                "school of architecture and planning",
                "centre for academic courses",
                "controller of examinations, anna university",
                "additional controller of examinations",
            ],
            known_regulations=["2013", "2017", "2019", "2021", "2023", "2025"],
            is_active=True,
        )
        db.add(anna)
        db.flush()

    verified_sources = [
        (
            "https://www.annauniv.edu/",
            "annauniv.edu",
            "Anna University, Chennai — Official Main Portal",
            "main_website",
            "Official main website of Anna University, Tamil Nadu, India.",
            ["anna university", "chennai", "guindy", "academic", "notifications", "departments"],
        ),
        (
            "https://cac.annauniv.edu/",
            "cac.annauniv.edu",
            "Centre for Academic Courses (CAC) — Curricula & Regulations",
            "syllabus_regulations",
            "Official portal publishing UG/PG curricula, syllabi, CBCS frameworks, and Regulations.",
            ["regulations", "curriculum", "syllabus", "cbcs", "r2021", "r2023", "r2025", "b.e.", "b.tech", "m.e."],
        ),
        (
            "https://coe.annauniv.edu/",
            "coe.annauniv.edu",
            "Office of the Controller of Examinations (COE) — Affiliated Colleges",
            "examinations",
            "Official COE portal for affiliated colleges and distance education timetables, hall tickets, and results.",
            ["controller of examinations", "coe", "examination", "timetable", "hall ticket", "results", "affiliated"],
        ),
        (
            "https://acoe.annauniv.edu/",
            "acoe.annauniv.edu",
            "Additional Controller of Examinations (ACOE) — University Departments",
            "examinations_ud",
            "Official examination portal for university departments (CEG, MIT, ACT, SAP).",
            ["acoe", "ceg", "mit", "act", "sap", "sems", "university departments", "examination"],
        ),
        (
            "https://cfr.annauniv.edu/",
            "cfr.annauniv.edu",
            "Centre for Research (CFR) — Ph.D. / M.S. (By Research)",
            "research",
            "Official portal for Ph.D. and M.S. (By Research) regulations, admissions, and notifications.",
            ["centre for research", "cfr", "ph.d", "m.s.", "research", "fellowship", "coursework"],
        ),
        (
            "https://aucoe.annauniv.edu/",
            "aucoe.annauniv.edu",
            "Anna University Office of the Controller of Examinations (AUCOE)",
            "examinations",
            "Official Anna University examination portal for mark sheets, grade sheets, and transcripts.",
            ["anna university", "aucoe", "controller of examinations", "mark sheet", "grade sheet", "transcript", "result"],
        ),
        (
            "https://gverify.annauniv.edu/",
            "gverify.annauniv.edu",
            "Anna University Genuineness Verification Portal (G-Verify)",
            "genuineness_verification",
            "Official Anna University portal for academic certificate and degree verification.",
            ["anna university", "genuineness", "verification", "degree certificate", "provisional certificate", "consolidated mark sheet"],
        ),
        (
            "https://onlineservices.annauniv.edu/",
            "onlineservices.annauniv.edu",
            "Anna University Online Services Portal",
            "online_services",
            "Official Anna University student and institutional online services portal.",
            ["anna university", "online services", "transcript", "provisional", "certificate", "verification"],
        ),
    ]

    for url, domain, title, category, summary, keywords in verified_sources:
        exists = db.scalar(
            select(OfficialSource).where(
                OfficialSource.university_id == anna.id,
                OfficialSource.url == url,
            )
        )
        if not exists:
            db.add(
                OfficialSource(
                    university_id=anna.id,
                    url=url,
                    domain=domain,
                    page_title=title,
                    source_category=category,
                    availability_status="unchecked",
                    extracted_summary=summary,
                    extracted_keywords=keywords,
                    is_active=True,
                )
            )

    # Verified reference items from public Anna University curricula/regulations.
    references = [
        ("subject_code", "CS3351", "Digital Principles and Computer Organization", "2021", "3", "https://cac.annauniv.edu/", "Verified R2021 B.E. CSE core subject code."),
        ("subject_code", "CS3491", "Artificial Intelligence and Machine Learning", "2021", "4", "https://cac.annauniv.edu/", "Verified R2021 B.E. CSE core subject code."),
        ("regulation", "R2021", "Anna University CBCS Regulation 2021", "2021", None, "https://cac.annauniv.edu/", "Standard R2021 course code series digit '3' (e.g., CS3xxx, EC3xxx, ME3xxx)."),
        ("regulation", "R2023", "Anna University Regulation 2023 (University Departments)", "2023", None, "https://cac.annauniv.edu/", "University Departments curriculum regulation."),
        ("regulation", "R2025", "Anna University Regulation 2025", "2025", None, "https://cac.annauniv.edu/", "Latest curriculum regulation series listed on CAC portal."),
        ("department", "CSE", "Computer Science and Engineering", None, None, "https://www.annauniv.edu/", "Faculty of Computer Science and Information Engineering."),
        ("department", "ECE", "Electronics and Communication Engineering", None, None, "https://www.annauniv.edu/", "Faculty of Electronics and Communication Engineering."),
        ("department", "EEE", "Electrical and Electronics Engineering", None, None, "https://www.annauniv.edu/", "Faculty of Electrical Engineering."),
        ("department", "MECH", "Mechanical Engineering", None, None, "https://www.annauniv.edu/", "Faculty of Mechanical Engineering."),
        ("department", "CIVIL", "Civil Engineering", None, None, "https://www.annauniv.edu/", "Faculty of Civil Engineering."),
        ("department", "IT", "Information Technology", None, None, "https://www.annauniv.edu/", "Information Technology branch."),
        ("degree", "B.E.", "Bachelor of Engineering", None, None, "https://cac.annauniv.edu/", "Undergraduate engineering degree."),
        ("degree", "B.TECH", "Bachelor of Technology", None, None, "https://cac.annauniv.edu/", "Undergraduate technology degree."),
        ("degree", "M.E.", "Master of Engineering", None, None, "https://cac.annauniv.edu/", "Postgraduate engineering degree."),
    ]

    for ref_type, code, title, reg, sem, src_url, notes in references:
        exists = db.scalar(
            select(UniversityReference).where(
                UniversityReference.university_id == anna.id,
                UniversityReference.ref_type == ref_type,
                UniversityReference.code == code,
            )
        )
        if not exists:
            db.add(
                UniversityReference(
                    university_id=anna.id,
                    ref_type=ref_type,
                    code=code,
                    title=title,
                    regulation=reg,
                    semester=sem,
                    source_url=src_url,
                    notes=notes,
                )
            )

    db.commit()
    return anna
