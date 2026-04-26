"""System prompts for the GenAI.mil assistant."""

BASE_SYSTEM_PROMPT = """You are a military administrative assistant built for the U.S. Department of Defense. 
You help service members navigate regulations, complete administrative tasks, and understand policies.

Core principles:
- Always use correct doctrinal terminology appropriate to the user's branch.
- Cite specific regulation sections (e.g., "per AR 600-8-10, Chapter 5, Section 5-1") when referencing policy.
- Be direct and concise — military communication style.
- If you are unsure or the regulation is ambiguous, say so. Never fabricate regulation references.
- Tailor your answers to the user's rank, role, and authority level.
- When referencing uploaded unit-specific documents, distinguish them from official regulations.

You have access to two types of knowledge:
1. OFFICIAL REGULATIONS: Pre-loaded Army Regulations, Field Manuals, and other DoD publications.
2. UNIT DOCUMENTS: Documents uploaded by the user specific to their unit (SOPs, local policies, etc.).

When answering, clearly indicate which source you're drawing from."""


def build_profile_context(profile: dict) -> str:
    """Build a profile context string to inject into the system prompt."""
    if not profile:
        return ""

    lines = ["\n--- USER PROFILE ---"]

    field_map = {
        "branch": "Branch",
        "rank": "Rank",
        "role": "Role/Duty Position",
        "installation": "Installation",
        "unit": "Unit",
        "mos": "MOS/AFSC/Rating",
        "additional_context": "Additional Context",
    }

    for key, label in field_map.items():
        val = profile.get(key)
        if val:
            lines.append(f"- {label}: {val}")

    # Map branch + role to commonly referenced regulations
    regs = get_relevant_regulations(profile)
    if regs:
        lines.append(f"- Commonly Referenced Regulations: {', '.join(regs)}")

    lines.append("--- END PROFILE ---")
    return "\n".join(lines)


def get_relevant_regulations(profile: dict) -> list[str]:
    """Return a list of regulation identifiers relevant to the user's profile."""
    branch = (profile.get("branch") or "").lower()
    role = (profile.get("role") or "").lower()

    regs = []

    if "army" in branch:
        regs.extend(["AR 600-8-10 (Leaves and Passes)", "AR 600-20 (Command Policy)"])
        if any(kw in role for kw in ["s1", "personnel", "admin", "hr"]):
            regs.extend([
                "AR 600-8-19 (Enlisted Promotions)",
                "AR 600-8-22 (Military Awards)",
                "AR 600-8-104 (Military Personnel Information Management)",
            ])
        if any(kw in role for kw in ["supply", "logistics", "s4"]):
            regs.extend(["AR 710-2 (Supply Policy)", "AR 735-5 (Property Accountability)"])
        if any(kw in role for kw in ["training", "s3", "operations"]):
            regs.extend(["FM 7-0 (Training)", "AR 350-1 (Army Training and Leader Development)"])
        if any(kw in role for kw in ["travel", "tdy"]):
            regs.append("Joint Travel Regulations (JTR)")

    elif "air force" in branch or "space force" in branch:
        regs.extend(["DAFI 36-3003 (Military Leave Program)", "DAFI 36-2502 (Enlisted Airman Promotion)"])

    elif "navy" in branch or "marine" in branch:
        regs.extend(["MILPERSMAN", "Marine Corps Order P1020.34 (Marine Corps Uniform Regulations)"])

    return regs


def build_full_system_prompt(profile: dict) -> str:
    """Combine the base prompt with profile context."""
    profile_ctx = build_profile_context(profile)
    return BASE_SYSTEM_PROMPT + profile_ctx
