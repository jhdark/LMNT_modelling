"""
Builds the slide deck slides/LMNT_helium_TDS.pptx from the figures in
results/. Run it from the main folder, after the plots have been made:

    python slides/make_slides.py

It needs python-pptx (pip install python-pptx), which is not in the conda
environment of the model.

The look follows the PathSim-Fusion design guide, with the FESTIM colours:
headings that state the finding, ruled rows in place of boxes, everything
aligned on the left.
"""

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import MSO_ANCHOR
from pptx.util import Inches, Pt

teal = RGBColor(0x1A, 0x48, 0x48)  # FESTIM primary colour
amber = RGBColor(0xF7, 0xB0, 0x00)
orange = RGBColor(0xF4, 0x60, 0x36)
ink = RGBColor(0x1C, 0x1C, 0x26)
muted = RGBColor(0x5E, 0x5E, 0x6E)
rule = RGBColor(0xD5, 0xD5, 0xDC)
well = RGBColor(0xF0, 0xF0, 0xF4)
white = RGBColor(0xFF, 0xFF, 0xFF)

font = "Gill Sans MT"

# slide size (inches) and margins
width = 13.333
height = 7.5
margin = 0.75
content_width = width - 2 * margin

# ----------------------------------------------------------------------------
# Content of the deck. Each slide is a dictionary:
#   title:   the finding, as a sentence
#   rows:    list of (key, text), shown as ruled rows
#   table:   list of rows, the first one is the header
#   figure:  path of an image
#   note:    a caution note, shown in a grey band
#   caption: small grey text under the content
# ----------------------------------------------------------------------------

slides = [
    {
        "cover": True,
        "title": "Helium in proton-irradiated tungsten: how much, how to get it"
        " out, and what the TDS will show",
        "lead": "A FESTIM model of an LMNT sample: 30 MeV protons, 100 µm of"
        " tungsten, 0.1 dpa",
        "byline": "James Dark · 14 December 2026 · First pass: several inputs"
        " are rough",
    },
    {
        "title": "About 0.4 appm of helium stays in the sample, and it comes out"
        " near 2200 K",
        "rows": [
            (
                "How much helium?",
                "0.7 appm is produced at 0.1 dpa. 0.4 appm stops in the foil,"
                " which is 2.7 × 10¹⁴ atoms per cm² of sample.",
            ),
            (
                "How do we get it out?",
                "Ramp to 2500 K. In the model 99 % is out at 2200 K. Plan a 30"
                " minute hold at the top as margin.",
            ),
            (
                "What does the TDS show?",
                "H, D and T in one broad peak near 1230 K, gone by 1340 K."
                " Helium in a sharp peak near 2180 K.",
            ),
        ],
        "note": "The amount of gas scales with the damage rate, which is assumed"
        " (0.1 dpa per day).",
    },
    {
        "title": "The model follows the sample from the beam to the TDS",
        "rows": [
            ("1. Gas production", "Proton flux × TENDL-2025 cross sections."),
            (
                "2. What stays",
                "Emission spectra and ranges give the fraction of each gas that"
                " stops in the foil.",
            ),
            (
                "3. Traps",
                "Our damage trap model gives the density of each defect during"
                " the irradiation and the TDS.",
            ),
            (
                "4. FESTIM",
                "Diffusion and trapping of H, D, T, ³He and ⁴He through 24 h of"
                " irradiation, 1 h of rest, a 1 K/s ramp to 2500 K and a 1 h"
                " hold.",
            ),
            ("5. TDS", "Desorption flux of each gas against temperature."),
        ],
    },
    {
        "title": "Most of the gas flies out of the foil as it is produced",
        "table": [
            ["Gas", "Cross section (mb)", "Produced (appm)", "Stops in foil", "In sample (appm)"],
            ["H", "273", "14.7", "13 %", "1.87"],
            ["D", "37", "2.0", "19 %", "0.39"],
            ["T", "6.2", "0.34", "30 %", "0.10"],
            ["³He", "0.42", "0.023", "67 %", "0.015"],
            ["⁴He", "12", "0.66", "61 %", "0.41"],
        ],
        "caption": "TENDL-2025, 30 MeV protons on natural tungsten, at 0.1 dpa."
        " The particles are emitted at 15 to 25 MeV, so most travel further"
        " than 100 µm. The beam protons themselves pass through (range 1 mm).",
    },
    {
        "title": "The beam makes several hundred traps for every gas atom",
        "figure": "results/irradiation.png",
        "rows": [
            (
                "Trap model",
                "Creation by damage up to a saturation, minus annealing. Fitted"
                " on TDS of self-damaged tungsten.",
            ),
            ("D1, D2", "1.15 and 1.35 eV: single vacancies."),
            ("D3, D4", "1.65 and 1.85 eV: small vacancy clusters."),
            ("D5", "2.05 eV: large clusters or voids."),
            ("At 0.1 dpa", "2200 appm of traps, 2.8 appm of gas."),
        ],
    },
    {
        "title": "All the traps are taken to anneal near 2000 K",
        "rows": [
            (
                "Published annealing",
                "Fitted on anneals up to 800 K. Extrapolated, it leaves most"
                " traps in place at 2500 K, which is not credible.",
            ),
            (
                "Evidence",
                "Self-damaged single crystals: clusters still there after 15"
                " minutes at 1900 K, full recovery at 2000 K (Zibrov 2020)."
                " Two minutes at 2000 K leave fewer than 10 appm of defects"
                " (IPP).",
            ),
            (
                "What we add",
                "A second annealing term on every trap, chosen to match: in a"
                " 1 K/s ramp the traps disappear between 2000 and 2150 K.",
            ),
        ],
        "note": "The added term is picked to match these observations. It is"
        " not a fit.",
    },
    {
        "title": "Helium sits in single vacancies and needs 4.7 eV to leave",
        "rows": [
            (
                "Trap",
                "One helium atom in a single vacancy. Binding 4.63 eV plus"
                " 0.07 eV to move (calculated; experiment gives 4.6 eV).",
            ),
            (
                "Re-trapping",
                "An escaped atom is caught again by an empty vacancy. Release"
                " waits until the empty vacancies have annealed.",
            ),
            (
                "Open question",
                "Does a helium atom stabilise its vacancy? Two scenarios:"
                " the vacancy stays until the helium detraps, or it anneals"
                " like an empty one and frees the helium.",
            ),
        ],
        "note": "The number of vacancies is a stand-in: copied from hydrogen"
        " trap D1.",
    },
    {
        "title": "On the TDS: hydrogen near 1230 K, helium near 2180 K",
        "figure": "results/tds.png",
        "rows": [
            (
                "H, D, T",
                "One peak, not five: the traps are nearly empty, so the gas is"
                " re-trapped many times on its way out.",
            ),
            (
                "Helium",
                "Comes out as the empty vacancies disappear. The peak position"
                " follows the annealing more than the 4.7 eV.",
            ),
            (
                "Mass 4",
                "D₂ and ⁴He share mass 4, but the deuterium is gone 800 K"
                " before the helium appears.",
            ),
        ],
    },
    {
        "title": "Stabilisation by helium barely moves the helium peak",
        "figure": "results/helium_release.png",
        "caption": "The helium peak is at 2176 K if helium stabilises its vacancy"
        " and 2166 K if not. What holds the helium back is the empty vacancies"
        " around it, which re-trap it. It leaves when they have annealed, and"
        " 0.4 appm of helium cannot stabilise enough vacancies to change that.",
    },
    {
        "title": "Inside the sample: helium stays trapped until the vacancies go",
        "figure": "results/He4_helium_stabilises.gif",
        "caption": "Mobile and trapped ⁴He through the thickness, during the"
        " irradiation, the rest, the ramp and the hold.",
    },
    {
        "title": "Helium TDS at IPP reached these temperatures, and needed a hold",
        "rows": [
            (
                "Furnaces",
                "Induction furnace to 3200 K and an electron-beam TDS to"
                " 3000 K, built to release helium from tungsten.",
            ),
            (
                "keV helium",
                "High-temperature peak starting at 2250 K at 1 K/s, put down to"
                " helium leaving vacancies. Close to the model.",
            ),
            (
                "MeV ³He",
                "A ramp to 2473 K released almost nothing; 30 more minutes at"
                " 2473 K released everything.",
            ),
            (
                "Why later than the model?",
                "Those samples hold up to percents of helium, in clusters and"
                " bubbles. Ours holds 0.4 appm. The model has no clustering.",
            ),
        ],
        "note": "Plan the hold at the top temperature even though the model does"
        " not need it.",
    },
    {
        "title": "What is rough, and what comes next",
        "rows": [
            (
                "Damage rate",
                "Assumed 0.1 dpa per day. Sets how much helium is made. Needs a"
                " displacement cross section for 30 MeV protons.",
            ),
            (
                "Vacancies seen by helium",
                "Amount copied from hydrogen trap D1. Sets when the helium"
                " comes out, with the annealing near 2000 K.",
            ),
            (
                "Residual traps",
                "A few appm of defects left above 2000 K would re-trap helium"
                " and delay it towards 2400 K (hand estimate).",
            ),
            (
                "Clustering",
                "Not in the model. Next step: vacancies holding several helium"
                " atoms, with the energies from the IPP work.",
            ),
        ],
    },
]

# ----------------------------------------------------------------------------
# Helper functions to draw the parts of a slide
# ----------------------------------------------------------------------------


def add_text(slide, text, left, top, box_width, box_height, size, colour=ink, bold=False):
    """Adds a text box (positions in inches, size in points)"""
    box = slide.shapes.add_textbox(
        Inches(left), Inches(top), Inches(box_width), Inches(box_height)
    )
    frame = box.text_frame
    frame.word_wrap = True
    frame.margin_left = frame.margin_right = 0
    frame.margin_top = frame.margin_bottom = 0
    frame.vertical_anchor = MSO_ANCHOR.TOP

    run = frame.paragraphs[0].add_run()
    run.text = text
    run.font.name = font
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = colour
    return box


def add_band(slide, left, top, band_width, band_height, colour):
    """Adds a filled rectangle with no outline"""
    band = slide.shapes.add_shape(
        1, Inches(left), Inches(top), Inches(band_width), Inches(band_height)
    )
    band.fill.solid()
    band.fill.fore_color.rgb = colour
    band.line.fill.background()
    band.shadow.inherit = False
    return band


def add_rows(slide, rows, left, top, rows_width, key_width, size=16):
    """Adds ruled rows: a bold key on the left, text on the right.
    Returns the position of the bottom of the last row"""
    characters_per_line = (rows_width - key_width) * 150 / size

    for key, text in rows:
        number_of_lines = int(len(text) / characters_per_line) + 1
        row_height = 0.3 + number_of_lines * size * 1.25 / 72

        add_band(slide, left, top, rows_width, 0.01, rule)
        add_text(slide, key, left, top + 0.14, key_width - 0.2, row_height, size, bold=True)
        add_text(
            slide, text, left + key_width, top + 0.14, rows_width - key_width, row_height, size
        )
        top += row_height

    return top


def add_note(slide, text, left, top, note_width):
    """Adds a caution note: grey band with an orange rule above"""
    add_band(slide, left, top, note_width, 0.6, well)
    add_band(slide, left, top, note_width, 0.03, orange)
    add_text(slide, text, left + 0.2, top + 0.18, note_width - 0.4, 0.4, 14)


def add_figure(slide, path, left, top, max_width, max_height):
    """Adds an image, as large as fits in the given box. Returns its size"""
    with Image.open(path) as image:
        ratio = image.width / image.height

    figure_width = min(max_width, max_height * ratio)
    figure_height = figure_width / ratio
    slide.shapes.add_picture(path, Inches(left), Inches(top), width=Inches(figure_width))
    return figure_width, figure_height


def add_table(slide, rows, left, top, table_width, size=16):
    """Adds a table drawn with text and rules, numbers aligned in columns"""
    column_width = table_width / len(rows[0])

    for row_number, row in enumerate(rows):
        add_band(slide, left, top, table_width, 0.01, rule)
        for column_number, cell in enumerate(row):
            add_text(
                slide,
                cell,
                left + column_number * column_width,
                top + 0.14,
                column_width,
                0.4,
                size,
                colour=muted if row_number == 0 else ink,
                bold=row_number == 0 or column_number == 0,
            )
        top += 0.58

    return top


# ----------------------------------------------------------------------------
# Build the deck
# ----------------------------------------------------------------------------

if __name__ == "__main__":
    deck = Presentation()
    deck.slide_width = Inches(width)
    deck.slide_height = Inches(height)
    blank_layout = deck.slide_layouts[6]

    for number, content in enumerate(slides, start=1):
        slide = deck.slides.add_slide(blank_layout)

        if content.get("cover"):
            add_band(slide, 0, 0, width, height, teal)
            add_band(slide, margin, 1.6, 1.1, 0.05, amber)
            add_text(slide, content["title"], margin, 1.9, 11, 2.4, 40, white, bold=True)
            add_text(slide, content["lead"], margin, 4.6, 11, 0.6, 20, white)
            add_text(slide, content["byline"], margin, 5.3, 11, 0.5, 16, RGBColor(0xC9, 0xDC, 0xDC))
            continue

        add_text(slide, content["title"], margin, 0.55, content_width, 1.2, 28, bold=True)
        add_text(slide, str(number), width - margin - 1, height - 0.6, 1, 0.3, 12, muted)
        top = 1.75

        if "figure" in content and "rows" in content:
            # figure on the right, rows on the left
            figure_left = 6.9
            add_figure(
                slide, content["figure"], figure_left, top, width - margin - figure_left, 5.0
            )
            top = add_rows(slide, content["rows"], margin, top, 5.8, 1.6, size=14)
            text_width = 5.8
        else:
            text_width = content_width

            if "figure" in content:
                _, figure_height = add_figure(
                    slide, content["figure"], margin, top, content_width, 4.4
                )
                top += figure_height + 0.15
            if "rows" in content:
                top = add_rows(slide, content["rows"], margin, top, content_width, 3.2)
            if "table" in content:
                top = add_table(slide, content["table"], margin, top, content_width)

        if "caption" in content:
            add_text(slide, content["caption"], margin, top + 0.15, text_width, 0.9, 13, muted)
            top += 0.9
        if "note" in content:
            add_note(slide, content["note"], margin, top + 0.25, text_width)

    deck.save("slides/LMNT_helium_TDS.pptx")
    print("saved slides/LMNT_helium_TDS.pptx")
