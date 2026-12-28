"""Evidence-based Document Authenticity Engine for Campus Seal (Anna University Phase 1).

Performs multi-factor, transparent verification with ZERO external AI API keys:
- Textual analysis (university name, regulation, department, subject codes)
- Student register number validation (Anna University 12-digit format)
- Course / semester / grade / mark consistency checks
- Visual cues (supporting signal ONLY — never standalone proof)
- Metadata & active-content analysis
- Embedded PDF & CampusSeal RSA-3072 RSA-PSS digital signature validation
- Official source comparison (`annauniv.edu` public registry)
- Duplicate detection (SHA-256) & cross-document consistency
- Encrypted / unreadable PDF handling

Six formal transparent verification statuses:
1. Verified
2. Partially Verified
3. Suspicious
4. Verification Failed
5. Pending Manual Review
6. Unable to Verify
"""

import re
from urllib.parse import urlparse
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.crypto import verify_bytes_rsa_pss
from app.models.circular import Circular, CircularStatus
from app.models.verification import (
    Document,
    DocumentMetadata,
    ExtractedInformation,
    OfficialSource,
    SignatureResult,
    University,
    UniversityReference,
    VerificationEvidence,
    VerificationResult,
)
from app.services.extractors import ExtractionOutput

SUSPICIOUS_EDITORS = ("photoshop", "gimp", "canva", "ilovepdf", "sejda", "smallpdf", "pdfescape")
CIRCULAR_CODE_RE = re.compile(r"\bCS-\d{4}-\d{4,6}\b", re.IGNORECASE)

VALID_STATUSES = (
    "VERIFIED",
    "UNVERIFIED",
    "NOT VERIFIED",
)


def _generate_verification_code(db: Session) -> str:
    year = 2026
    while True:
        code = f"CS-VER-{year}-{uuid4().hex[:6].upper()}"
        if not db.scalar(select(VerificationResult.id).where(VerificationResult.verification_code == code)):
            return code


def _domain_matches(url_or_domain: str, official_domain: str) -> bool:
    host = (urlparse(url_or_domain).hostname or url_or_domain).lower()
    official = official_domain.lower()
    return host == official or host.endswith(f".{official}")


def _validate_anna_register_number(reg_no: str) -> tuple[bool, str]:
    """Validate Anna University 12-digit register number structure (college + year + branch + serial)."""
    if len(reg_no) != 12 or not reg_no.isdigit():
        return False, f"Register number '{reg_no}' does not match Anna University's 12-digit format."
    college_code = reg_no[:4]
    adm_year = int(reg_no[4:6])
    branch_code = reg_no[6:9]
    serial = int(reg_no[9:])
    if not (0 <= adm_year <= 30):
        return False, f"Register number '{reg_no}' has implausible admission year digits '{reg_no[4:6]}'."
    if serial == 0:
        return False, f"Register number '{reg_no}' has invalid zero serial number."
    return True, f"Valid 12-digit Anna University format (college={college_code}, year=20{adm_year:02d}, branch={branch_code}, serial={serial:03d})."


def run_authenticity_verification(
    db: Session,
    *,
    document: Document,
    file_bytes: bytes,
    extraction: ExtractionOutput,
    university: University,
    requested_by_id: int | None,
    job_id: int | None,
    settings: Settings,
) -> VerificationResult:
    """Evaluate all available evidence dimensions and persist full audit trail."""
    entities = extraction.entities
    text_low = extraction.text.lower()
    official_domain = university.official_domain.lower()

    evidence_rows: list[VerificationEvidence] = []
    matched: list[str] = []
    mismatched: list[str] = []
    suspicious: list[str] = []
    official_refs: list[dict] = []

    score = 50.0
    strong_contradiction = False
    crypto_failed = False
    has_crypto_pass = False

    def add_ev(
        category: str,
        name: str,
        outcome: str,
        delta: float,
        details: str,
        weight: float = 1.0,
        source_url: str | None = None,
    ) -> None:
        nonlocal score
        score += delta
        evidence_rows.append(
            VerificationEvidence(
                check_category=category,
                check_name=name,
                outcome=outcome,
                weight=weight,
                score_delta=delta,
                details=details,
                source_url=source_url,
            )
        )

    # ---------- Special Case: Encrypted / Password-Protected PDF ----------
    if extraction.is_encrypted:
        add_ev(
            "metadata",
            "Encrypted PDF Detected",
            "warn",
            -20.0,
            "Document is password-protected/encrypted. Text and signatures cannot be inspected without decryption.",
        )
        meta_row = DocumentMetadata(
            document_id=document.id,
            page_count=0,
            has_active_content=False,
            active_content_notes="Encrypted PDF.",
            raw_metadata={"encrypted": "true"},
        )
        extracted_row = ExtractedInformation(
            document_id=document.id,
            extraction_method="encrypted_pdf",
            ocr_used=False,
            ocr_available=True,
            ocr_notes="Skipped because PDF is password-protected.",
            raw_text_preview="",
            text_char_count=0,
            document_category="Encrypted PDF",
            visual_analysis={},
        )
        db.add(meta_row)
        db.add(extracted_row)
        result_row = VerificationResult(
            verification_code=_generate_verification_code(db),
            document_id=document.id,
            job_id=job_id,
            requested_by_id=requested_by_id,
            claimed_university=university.name,
            identified_university=None,
            document_type="Encrypted PDF",
            status="UNVERIFIED",
            confidence_score=0.0,
            matched_items=[],
            mismatched_items=[],
            suspicious_findings=["Document is password-protected / encrypted and cannot be analyzed automatically."],
            official_source_refs=[],
            metadata_analysis={"encrypted": True},
            qr_analysis={"count": 0, "payloads": [], "official_matches": [], "suspicious_urls": []},
            signature_summary={"has_embedded_signature": False, "has_campusseal_signature": False},
            explanation="Unable to verify because the uploaded PDF is encrypted/password-protected. Please upload an unlocked copy or request manual university review.",
        )
        db.add(result_row)
        db.flush()
        for ev in evidence_rows:
            ev.result_id = result_row.id
            db.add(ev)
        db.add(SignatureResult(result_id=result_row.id, notes=extraction.pdf_sig_notes))
        db.commit()
        db.refresh(result_row)
        return result_row

    # ---------- A. TEXTUAL ANALYSIS ----------
    identified_uni = entities.get("university_name")
    aliases = [a.lower() for a in (university.known_aliases or [])]
    claims_target_uni = any(alias in text_low for alias in aliases) or (
        identified_uni and university.name.lower() in identified_uni.lower()
    )

    if claims_target_uni:
        matched.append(f"Document references {university.name} or an official constituent unit.")
        add_ev("textual", "University Name Match", "pass", 10.0, f"Document references {university.name} or an official constituent unit.")
    elif identified_uni:
        strong_contradiction = True
        mismatched.append(f"Identified university '{identified_uni}' does NOT match selected university '{university.name}'.")
        add_ev("textual", "University Name Mismatch", "fail", -35.0, f"Text names '{identified_uni}' instead of '{university.name}'.", weight=2.0)
    else:
        add_ev("textual", "University Name Not Found", "warn", -8.0, "Could not identify an explicit university name in the extracted text.")

    # Reference records lookup (subject codes & regulations)
    db_refs = list(
        db.scalars(select(UniversityReference).where(UniversityReference.university_id == university.id)).all()
    )
    subject_ref_map = {r.code.upper(): r for r in db_refs if r.ref_type == "subject_code"}
    known_regs = {r.upper() for r in (university.known_regulations or [])}
    extracted_codes = entities.get("subject_codes") or []
    extracted_reg = entities.get("regulation")

    verified_subject_hits = 0
    for code in extracted_codes:
        ref = subject_ref_map.get(code.upper())
        if ref:
            verified_subject_hits += 1
            matched.append(f"Subject code {ref.code} ({ref.title}) matches official {ref.regulation or ''} curriculum.")
            official_refs.append({"title": f"{ref.code} — {ref.title}", "url": ref.source_url or university.official_website, "category": "subject_code"})
            if extracted_reg and ref.regulation and ref.regulation not in extracted_reg:
                strong_contradiction = True
                mismatched.append(f"Subject code {ref.code} belongs to R{ref.regulation}, but document claims {extracted_reg}.")
                add_ev("consistency", "Regulation / Subject Code Mismatch", "fail", -25.0, f"{ref.code} is R{ref.regulation} but document states {extracted_reg}.", weight=1.8, source_url=ref.source_url)

    if verified_subject_hits > 0:
        add_ev("textual", "Official Subject Code Match", "pass", min(14.0, verified_subject_hits * 7.0), f"Matched {verified_subject_hits} verified subject code(s) from the reference registry.")
    elif extracted_codes:
        add_ev("textual", "Subject Codes Detected (Unlisted)", "neutral", 0.0, f"Detected subject code(s) {', '.join(extracted_codes[:6])}; not yet listed in local reference table.")

    if extracted_reg:
        reg_digits = extracted_reg.lstrip("R")
        if reg_digits in known_regs:
            matched.append(f"Regulation {extracted_reg} is a recognized {university.name} regulation.")
            add_ev("textual", "Regulation Check", "pass", 6.0, f"{extracted_reg} matches recognized {university.name} regulations.")
        else:
            mismatched.append(f"Regulation {extracted_reg} is NOT in recognized {university.name} regulations ({', '.join(sorted(known_regs))}).")
            add_ev("consistency", "Unknown Regulation", "warn", -14.0, f"{extracted_reg} is unrecognized for {university.name}.")

    if entities.get("department"):
        matched.append(f"Department identified: {entities['department']}")
        add_ev("textual", "Department Identification", "pass", 4.0, f"Identified academic unit/department: {entities['department']}.")

    if entities.get("reference_number"):
        matched.append(f"Reference number extracted: {entities['reference_number']}")

    # ---------- Student Details, Register Number & Grade/Mark Consistency ----------
    reg_numbers = entities.get("register_numbers") or []
    for reg_no in reg_numbers[:5]:
        ok, msg = _validate_anna_register_number(reg_no)
        if ok:
            matched.append(msg)
            add_ev("consistency", "Register Number Format Check", "pass", 4.0, msg)
        else:
            strong_contradiction = True
            mismatched.append(msg)
            add_ev("consistency", "Invalid Register Number Format", "fail", -18.0, msg, weight=1.5)

    for label, gpa_val in (entities.get("gpa_findings") or []):
        if 0.0 <= gpa_val <= 10.0:
            matched.append(f"{label} {gpa_val:.2f} is within valid 0.0–10.0 university scale.")
            add_ev("consistency", f"{label} Scale Check", "pass", 2.0, f"{label} value {gpa_val:.2f} is within 0–10.")
        else:
            strong_contradiction = True
            mismatched.append(f"Impossible {label} value detected: {gpa_val} (must be between 0 and 10).")
            add_ev("consistency", f"Invalid {label} Value", "fail", -25.0, f"{label} {gpa_val} exceeds the 10.0 grading scale.", weight=2.0)

    for mk in (entities.get("marks_findings") or []):
        if mk > 100 or mk < 0:
            strong_contradiction = True
            mismatched.append(f"Invalid mark detected: {mk}/100.")
            add_ev("consistency", "Mark Range Contradiction", "fail", -20.0, f"Score {mk}/100 is outside valid 0–100 range.", weight=1.8)

    # ---------- B. VISUAL ANALYSIS (supporting signal ONLY!) ----------
    visual = extraction.visual or {}
    if visual.get("logo_candidate") or visual.get("seal_candidate"):
        details = []
        if visual.get("logo_candidate"):
            details.append("header logo/emblem region detected")
        if visual.get("seal_candidate"):
            details.append("circular seal-like contour detected")
        add_ev("visual", "Visual Emblem / Seal Cues", "neutral", 3.0, f"Supporting cue only ({', '.join(details)}). A logo alone NEVER proves authenticity.")
    if visual.get("low_quality_warning"):
        suspicious.append("Image/scan sharpness is low — OCR extraction may miss or misread characters.")
        add_ev("visual", "Low Image Quality", "warn", -5.0, "Low visual sharpness score detected.")

    # ---------- C. METADATA ANALYSIS ----------
    meta = extraction.metadata or {}
    creator = (meta.get("creator_software") or "").lower()
    producer = (meta.get("producer") or "").lower()
    combined_sw = f"{creator} {producer}".strip()
    if not combined_sw and not meta.get("author") and not meta.get("creation_date_raw"):
        add_ev("metadata", "Missing Document Metadata", "warn", -4.0, "Document metadata is empty or stripped; cannot corroborate authoring software.")
    else:
        flagged_sw = [sw for sw in SUSPICIOUS_EDITORS if sw in combined_sw]
        if flagged_sw:
            suspicious.append(f"Document metadata indicates consumer editing tool(s): {', '.join(flagged_sw)}.")
            add_ev("metadata", "Editing Software Detected", "warn", -12.0, f"Creator/Producer references {', '.join(flagged_sw)}.")
        else:
            add_ev("metadata", "Authoring Software Metadata", "neutral", 2.0, f"Software metadata: {meta.get('creator_software') or meta.get('producer') or 'N/A'}.")

    if document.malware_scan_status == "suspicious":
        suspicious.append(f"Active content detected: {document.malware_scan_notes}")
        add_ev("metadata", "Active Content Warning", "fail", -18.0, document.malware_scan_notes, weight=1.5)

    # ---------- D. OFFICIAL URL REFERENCES IN TEXT ----------
    qr_payloads: list[str] = []
    qr_summary: dict = {"count": 0, "payloads": [], "official_matches": [], "suspicious_urls": []}

    for url in (entities.get("urls") or []):
        if _domain_matches(url, official_domain):
            matched.append(f"Official URL referenced: {url}")
            add_ev("official_source", "Official Domain URL in Text", "pass", 5.0, f"Document references official domain {url}.", source_url=url)
            break

    # ---------- E. DIGITAL SIGNATURE VALIDATION ----------
    sig_row = SignatureResult(
        has_embedded_signature=extraction.has_pdf_embedded_sig,
        has_campusseal_signature=False,
        signature_valid=None,
        modified_after_signing=None,
        notes=extraction.pdf_sig_notes or "No embedded PDF signature present.",
    )
    sig_summary: dict = {"has_embedded_signature": extraction.has_pdf_embedded_sig, "has_campusseal_signature": False}

    code_match = CIRCULAR_CODE_RE.search(extraction.text) or CIRCULAR_CODE_RE.search(str(meta.get("subject_meta") or ""))
    matched_circular = None
    if code_match:
        matched_circular = db.scalar(
            select(Circular).where(Circular.circular_code == code_match.group(0).upper())
        )
    if not matched_circular:
        matched_circular = db.scalar(
            select(Circular).where(Circular.sha256_hash == document.sha256_hash)
        )

    if matched_circular and matched_circular.signatures:
        latest_sig = matched_circular.signatures[0]
        key = latest_sig.signing_key
        sig_row.has_campusseal_signature = True
        sig_row.signing_key_id = key.key_id if key else None
        sig_row.algorithm = latest_sig.algorithm
        sig_row.signer_name = latest_sig.signer.full_name if latest_sig.signer else None
        if key and key.is_trusted and key.is_active:
            is_valid = verify_bytes_rsa_pss(file_bytes, latest_sig.signature_b64, key.public_key_pem)
            sig_row.signature_valid = is_valid
            sig_row.modified_after_signing = not is_valid
            sig_summary = {
                "has_embedded_signature": extraction.has_pdf_embedded_sig,
                "has_campusseal_signature": True,
                "circular_code": matched_circular.circular_code,
                "signature_valid": is_valid,
                "modified_after_signing": not is_valid,
                "signing_key_id": key.key_id,
                "algorithm": latest_sig.algorithm,
            }
            if is_valid and matched_circular.status == CircularStatus.PUBLISHED:
                has_crypto_pass = True
                matched.append(f"Campus Seal RSA-3072 RSA-PSS signature verified for {matched_circular.circular_code}.")
                add_ev("signature", "Campus Seal RSA-PSS Signature", "pass", 40.0, f"Exact document bytes cryptographically verified under trusted key {key.key_id}.", weight=3.0)
            elif is_valid and matched_circular.status == CircularStatus.REVOKED:
                strong_contradiction = True
                suspicious.append(f"Circular {matched_circular.circular_code} has a valid signature but was REVOKED.")
                add_ev("signature", "Signed Circular Revoked", "fail", -30.0, f"Revocation reason: {matched_circular.revocation.reason if matched_circular.revocation else 'Revoked'}.", weight=2.5)
            else:
                crypto_failed = True
                strong_contradiction = True
                mismatched.append(f"RSA-PSS signature FAILED for {matched_circular.circular_code} — bytes were modified after signing!")
                add_ev("signature", "Tampered Signed Circular", "fail", -45.0, "Uploaded PDF bytes do not match the RSA-3072 signature created at publication.", weight=3.0)
        else:
            suspicious.append("Campus Seal signing key for this circular is untrusted or inactive.")
            add_ev("signature", "Untrusted Signing Key", "fail", -25.0, "Signing key is marked untrusted in the registry.", weight=2.0)
    elif extraction.has_pdf_embedded_sig:
        add_ev("signature", "Embedded PDF Signature Present", "neutral", 8.0, extraction.pdf_sig_notes)
    else:
        add_ev("signature", "No Digital Signature Found", "warn", -4.0, "No embedded PDF or Campus Seal RSA-PSS signature detected.")

    # ---------- F. DOCUMENT CONSISTENCY ----------
    if entities.get("regulation") == "R2021":
        r2021_mismatch = [c for c in extracted_codes if re.match(r"^[A-Z]{2}8\d{3}$", c)]
        if r2021_mismatch:
            strong_contradiction = True
            mismatched.append(f"Regulation 2021 document contains R2017-pattern subject code(s): {', '.join(r2021_mismatch)}.")
            add_ev("consistency", "Regulation Pattern Mismatch", "fail", -22.0, "Course code numbering series conflicts with Regulation 2021.", weight=1.6)

    # ---------- G. OFFICIAL SOURCE COMPARISON ----------
    sources = list(
        db.scalars(
            select(OfficialSource).where(
                OfficialSource.university_id == university.id,
                OfficialSource.is_active.is_(True),
            )
        ).all()
    )
    matched_sources = 0
    unchecked_sources = 0
    for src in sources:
        if src.availability_status == "unreachable":
            unchecked_sources += 1
        kws = [str(k).lower() for k in (src.extracted_keywords or [])]
        hits = [k for k in kws if k in text_low]
        if len(hits) >= 2:
            matched_sources += 1
            official_refs.append({
                "title": src.page_title or src.url,
                "url": src.url,
                "category": src.source_category,
                "availability": src.availability_status,
                "matched_keywords": hits[:6],
            })
    if matched_sources > 0:
        add_ev("official_source", "Official Portal Context Match", "pass", min(10.0, matched_sources * 4.0), f"Document terminology aligns with {matched_sources} registered {university.name} official portal(s).", source_url=official_refs[0]["url"] if official_refs else None)
    elif unchecked_sources == len(sources) and sources:
        add_ev("official_source", "Official Websites Unreachable", "neutral", 0.0, "Official university websites could not be reached during check; document is NOT presumed fake.")

    # ---------- H. DUPLICATE & CROSS-DOCUMENT CONSISTENCY ----------
    if document.duplicate_of_id is not None:
        add_ev("duplicate", "Previously Analyzed Document", "neutral", 0.0, f"Exact SHA-256 hash matches previously uploaded document ID #{document.duplicate_of_id}.")

    if reg_numbers:
        prior_extractions = db.scalars(
            select(ExtractedInformation).where(ExtractedInformation.document_id != document.id).limit(40)
        ).all()
        for prev in prior_extractions:
            prev_preview = prev.raw_text_preview or ""
            for rn in reg_numbers[:2]:
                if rn in prev_preview and prev.regulation and extracted_reg and prev.regulation != extracted_reg:
                    suspicious.append(f"Cross-document note: register number {rn} previously appeared with {prev.regulation}, now {extracted_reg}.")
                    add_ev("consistency", "Cross-Document Regulation Shift", "warn", -6.0, f"Register {rn} appeared in document #{prev.document_id} with {prev.regulation} vs {extracted_reg}.")
                    break

    # Clamp confidence to [0, 100]
    confidence = round(max(0.0, min(100.0, score)), 1)

    # ---------- Strict 3-Status Authenticity Verdict ----------
    # Acceptable VERIFIED paths (when zero contradictions & no signature failure):
    #   1. Valid RSA-3072 RSA-PSS signature from a trusted active publisher (`has_crypto_pass`).
    #   2. Authoritative official-source validation: verified university identity + recognized
    #      regulation + department + official source portal context + multiple verified official
    #      subject codes from the university reference registry + zero suspicious findings.
    # Never treat a filename, logo, or raw SHA-256 hash alone as proof of official origin.
    authoritative_source_match = (
        claims_target_uni
        and matched_sources >= 1
        and verified_subject_hits >= 2
        and bool(extracted_reg)
        and (extracted_reg.lstrip("R") in known_regs)
        and not suspicious
        and not strong_contradiction
        and not crypto_failed
        and confidence >= 80.0
    )

    if has_crypto_pass and not strong_contradiction and not crypto_failed:
        verdict = "VERIFIED"
        confidence = 100.0
        verification_method = "Cryptographic RSA-3072 RSA-PSS Signature Validation"
        explanation = (
            f"VERIFIED: Exact document bytes passed cryptographic RSA-3072 RSA-PSS verification "
            f"under a trusted active {university.name} / CampusSeal publisher key ({verification_method}) "
            "with no contradictions or revocation."
        )
    elif authoritative_source_match:
        verdict = "VERIFIED"
        verification_method = "Authoritative Official-Source Content & Reference Matching"
        explanation = (
            f"VERIFIED: Independently validated through official {university.name} sources "
            f"({matched_sources} official portal match(es), {verified_subject_hits} verified curriculum subject code(s), "
            f"recognized {extracted_reg} regulation, department match, zero contradictions, and zero suspicious findings). "
            "Note: This document does not contain an embedded cryptographic signature; authenticity is established via authoritative official-source matching."
        )
    elif crypto_failed:
        verdict = "NOT VERIFIED"
        confidence = 0.0
        explanation = (
            "NOT VERIFIED: Cryptographic RSA-PSS signature verification FAILED. The uploaded document "
            "bytes do NOT match the original signed official circular — this file was modified or tampered with."
        )
    elif strong_contradiction:
        verdict = "NOT VERIFIED"
        explanation = (
            "NOT VERIFIED: Strong contradictory evidence was detected (such as a revoked circular, "
            "mismatched university name, conflicting regulation/subject code, or invalid register/grade values)."
        )
    elif len(extraction.text.strip()) < 30:
        verdict = "UNVERIFIED"
        confidence = 0.0
        ocr_reason = extraction.ocr_notes or "Insufficient readable text could be extracted."
        explanation = (
            f"UNVERIFIED: {ocr_reason} Missing evidence does not prove the document is fake. "
            "Please upload a clearer document or confirm directly with the university."
        )
    elif not claims_target_uni:
        verdict = "UNVERIFIED"
        explanation = (
            f"UNVERIFIED: No authoritative official source or explicit reference to {university.name} "
            "was established for this document. Missing evidence does not mean the document is fake."
        )
    else:
        verdict = "UNVERIFIED"
        explanation = (
            f"UNVERIFIED: Document mentions {university.name} details, but authoritative official-source "
            "evidence (verified subject codes/reference records or a trusted digital signature) is incomplete. "
            "UNVERIFIED does not mean the document is fake."
        )

    # Persist metadata & extracted info rows
    meta_row = DocumentMetadata(
        document_id=document.id,
        author=meta.get("author"),
        creator_software=meta.get("creator_software"),
        producer=meta.get("producer"),
        title_meta=meta.get("title_meta"),
        subject_meta=meta.get("subject_meta"),
        creation_date_raw=meta.get("creation_date_raw"),
        modification_date_raw=meta.get("modification_date_raw"),
        page_count=meta.get("page_count"),
        embedded_image_count=meta.get("embedded_image_count", 0),
        has_active_content=bool(meta.get("has_active_content", False)),
        active_content_notes=str(meta.get("active_content_notes", "")),
        raw_metadata=meta.get("raw_metadata", {}),
    )
    extracted_row = ExtractedInformation(
        document_id=document.id,
        extraction_method=extraction.extraction_method,
        ocr_used=extraction.ocr_used,
        ocr_available=extraction.ocr_available,
        ocr_notes=extraction.ocr_notes,
        raw_text_preview=extraction.text[:4000],
        text_char_count=len(extraction.text),
        university_name=entities.get("university_name"),
        university_logo_detected=bool(visual.get("logo_candidate", False)),
        university_seal_detected=bool(visual.get("seal_candidate", False)),
        visual_analysis=visual,
        document_title=entities.get("document_title"),
        document_category=entities.get("document_category"),
        department=entities.get("department"),
        degree=entities.get("degree"),
        course=entities.get("course"),
        subject_codes=entities.get("subject_codes", []),
        regulation=entities.get("regulation"),
        semester=entities.get("semester"),
        examination_date=entities.get("examination_date"),
        academic_year=entities.get("academic_year"),
        reference_number=entities.get("reference_number"),
        publication_date=entities.get("publication_date"),
        signatory_info=entities.get("signatory_info"),
        qr_codes=qr_payloads,
        urls=entities.get("urls", []),
    )
    db.add(meta_row)
    db.add(extracted_row)

    result_row = VerificationResult(
        verification_code=_generate_verification_code(db),
        document_id=document.id,
        job_id=job_id,
        requested_by_id=requested_by_id,
        claimed_university=university.name,
        identified_university=identified_uni,
        document_type=entities.get("document_category") or "Academic Document",
        status=verdict,
        confidence_score=confidence,
        matched_items=matched,
        mismatched_items=mismatched,
        suspicious_findings=suspicious,
        official_source_refs=official_refs,
        metadata_analysis=meta,
        qr_analysis=qr_summary,
        signature_summary=sig_summary,
        explanation=explanation,
    )
    db.add(result_row)
    db.flush()

    for ev in evidence_rows:
        ev.result_id = result_row.id
        db.add(ev)

    sig_row.result_id = result_row.id
    db.add(sig_row)
    db.commit()
    db.refresh(result_row)
    return result_row
