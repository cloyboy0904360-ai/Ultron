SKILL = "skills/lead-research-assistant/SKILL.md"


def test_lead_research_skill_has_required_sections_and_safety_gates():
    with open(SKILL, encoding="utf-8") as skill_file:
        text = skill_file.read()
    required_sections = [
        "## When to use",
        "## Procedure",
        "## Qualification and scoring",
        "## Required output",
        "## Safety and approval gates",
    ]
    for section in required_sections:
        assert section in text

    required_controls = [
        "£0 upfront",
        "UK GDPR",
        "PECR",
        "Do not send outreach",
        "source URL",
        "inference",
    ]
    for control in required_controls:
        assert control.lower() in text.lower()
