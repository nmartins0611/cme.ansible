"""Generate a PowerPoint slide for CME Mitigations with AAP."""

from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pathlib import Path

OUTPUT_PATH = Path(__file__).parent.parent / "CME_Mitigations_AAP.pptx"

RED_HAT_RED = RGBColor(0xEE, 0x00, 0x00)
DARK_BG = RGBColor(0x1A, 0x1A, 0x2E)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
LIGHT_GRAY = RGBColor(0xCC, 0xCC, 0xCC)
ACCENT_BLUE = RGBColor(0x00, 0x66, 0xCC)
SECTION_BG = RGBColor(0x22, 0x22, 0x3A)
MUTED = RGBColor(0x99, 0x99, 0xAA)


def set_slide_bg(slide, color: RGBColor) -> None:
    background = slide.background
    fill = background.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_text_box(slide, left, top, width, height, text: str,
                 font_size: int = 14, bold: bool = False,
                 color: RGBColor = WHITE, alignment=PP_ALIGN.LEFT) -> None:
    txBox = slide.shapes.add_textbox(left, top, width, height)
    tf = txBox.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.TOP
    p = tf.paragraphs[0]
    p.text = text
    p.font.size = Pt(font_size)
    p.font.bold = bold
    p.font.color.rgb = color
    p.alignment = alignment


def add_bullet_list(slide, left, top, width, height,
                    items: list[str], font_size: int = 11,
                    color: RGBColor = LIGHT_GRAY) -> None:
    txBox = slide.shapes.add_textbox(left, top, width, height)
    tf = txBox.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.TOP

    for i, item in enumerate(items):
        if i == 0:
            p = tf.paragraphs[0]
        else:
            p = tf.add_paragraph()
        p.text = item
        p.font.size = Pt(font_size)
        p.font.color.rgb = color
        p.space_after = Pt(4)
        p.level = 0


def add_workflow_box(slide, left, top, width, height,
                     steps: list[tuple[str, str]]) -> None:
    txBox = slide.shapes.add_textbox(left, top, width, height)
    tf = txBox.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.TOP

    for i, (step, desc) in enumerate(steps):
        if i == 0:
            p = tf.paragraphs[0]
        else:
            p = tf.add_paragraph()
        p.space_after = Pt(6)

        run_num = p.add_run()
        run_num.text = step
        run_num.font.size = Pt(11)
        run_num.font.bold = True
        run_num.font.color.rgb = RED_HAT_RED

        run_desc = p.add_run()
        run_desc.text = f"  {desc}"
        run_desc.font.size = Pt(11)
        run_desc.font.color.rgb = WHITE


def add_stat_box(slide, left, top, width, height,
                 number: str, label: str) -> None:
    txBox = slide.shapes.add_textbox(left, top, width, height)
    tf = txBox.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE

    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    run = p.add_run()
    run.text = number
    run.font.size = Pt(24)
    run.font.bold = True
    run.font.color.rgb = RED_HAT_RED

    p2 = tf.add_paragraph()
    p2.alignment = PP_ALIGN.CENTER
    run2 = p2.add_run()
    run2.text = label
    run2.font.size = Pt(9)
    run2.font.color.rgb = MUTED


def generate() -> None:
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)

    slide_layout = prs.slide_layouts[6]
    slide = prs.slides.add_slide(slide_layout)
    set_slide_bg(slide, DARK_BG)

    # Title
    add_text_box(slide,
                 Inches(0.6), Inches(0.3), Inches(9), Inches(0.6),
                 "Automated Risk Mitigation with CME + Ansible Automation Platform",
                 font_size=22, bold=True, color=WHITE)

    # Subtitle
    add_text_box(slide,
                 Inches(0.6), Inches(0.85), Inches(10), Inches(0.4),
                 "From CVE disclosure to verified, scored remediation — automated end to end",
                 font_size=12, color=MUTED)

    # Left column header
    add_text_box(slide,
                 Inches(0.6), Inches(1.5), Inches(4), Inches(0.4),
                 "THE PROBLEM",
                 font_size=10, bold=True, color=RED_HAT_RED)

    # Left column bullets
    problems = [
        "CVSS Environmental Scoring requires manual, subjective judgment",
        "Security teams manually map CVEs to defensive controls",
        "No standard way to verify controls are active at scale",
        "Cannot quantify how defenses reduce effective risk",
        "Compliance evidence assembled ad-hoc with no audit trail",
    ]
    add_bullet_list(slide,
                    Inches(0.6), Inches(1.9), Inches(5.2), Inches(2.5),
                    items=problems, font_size=11, color=LIGHT_GRAY)

    # Right column header
    add_text_box(slide,
                 Inches(6.4), Inches(1.5), Inches(6), Inches(0.4),
                 "THE SOLUTION — CME + AAP WORKFLOW",
                 font_size=10, bold=True, color=RED_HAT_RED)

    # Workflow steps
    steps = [
        ("1.", "Query CME Taxonomy → Map CVE to mitigating controls"),
        ("2.", "Verify posture (read-only) → Audit fleet without changes"),
        ("3.", "Remediate gaps → Converge hosts to desired state"),
        ("4.", "Re-verify + Score → Deterministic CVSS attenuation"),
        ("5.", "Report → Audit-ready evidence per host with risk delta"),
    ]
    add_workflow_box(slide,
                     Inches(6.4), Inches(1.9), Inches(6.2), Inches(2.5),
                     steps)

    # Middle section — What CME Provides
    add_text_box(slide,
                 Inches(0.6), Inches(4.2), Inches(5), Inches(0.4),
                 "WHAT CME PROVIDES",
                 font_size=10, bold=True, color=RED_HAT_RED)

    cme_items = [
        "118 defensive controls with deterministic CVSS vector impacts",
        "CWE weakness mappings + D3FEND tactic alignment",
        "Machine-executable verification commands per control",
        "Product applicability via CPE/PURL matching",
        "MCP server for AI agent and scanner integration",
    ]
    add_bullet_list(slide,
                    Inches(0.6), Inches(4.55), Inches(5.5), Inches(2.2),
                    items=cme_items, font_size=11, color=LIGHT_GRAY)

    # Right middle — What AAP Provides
    add_text_box(slide,
                 Inches(6.4), Inches(4.2), Inches(6), Inches(0.4),
                 "WHAT AAP PROVIDES",
                 font_size=10, bold=True, color=RED_HAT_RED)

    aap_items = [
        "cme.controls collection — 118 verify/remediate roles",
        "Profile-driven execution (minimal, baseline, container, full)",
        "Event-Driven Ansible triggers from scanner webhooks",
        "RBAC, approval gates, and audit logging",
        "Scored HTML posture reports with CVSS attenuation",
    ]
    add_bullet_list(slide,
                    Inches(6.4), Inches(4.55), Inches(6.2), Inches(2.2),
                    items=aap_items, font_size=11, color=LIGHT_GRAY)

    # Bottom stats bar
    stats = [
        ("118", "Controls"),
        ("5", "Tactics"),
        ("16", "Categories"),
        ("9.8 → 4.2", "CVSS Example"),
        ("0", "Manual Steps"),
    ]
    stat_width = Inches(2.2)
    stat_start_x = Inches(0.8)
    stat_y = Inches(6.5)

    for i, (num, label) in enumerate(stats):
        x = stat_start_x + (stat_width * i)
        add_stat_box(slide, x, stat_y, stat_width, Inches(0.85), num, label)

    # Footer
    add_text_box(slide,
                 Inches(0.6), Inches(7.1), Inches(12), Inches(0.3),
                 "CME Taxonomy  •  Ansible Automation Platform  •  Event-Driven Ansible  •  cme.controls Collection",
                 font_size=9, color=MUTED, alignment=PP_ALIGN.CENTER)

    prs.save(str(OUTPUT_PATH))
    print(f"Slide saved to: {OUTPUT_PATH}")


if __name__ == "__main__":
    generate()
