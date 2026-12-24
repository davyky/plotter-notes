import math
from pathlib import Path
from xml.sax.saxutils import escape

import streamlit as st
import streamlit.components.v1 as components
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont


st.set_page_config(page_title="Plotter Notes", page_icon="✍️", layout="wide")

FONT_PATH = Path(__file__).parent / "ofont.ru_a_ConceptoTitulNrCmGr.ttf"

PAGES = {
    "A4": (210, 297),
    "A5": (148, 210),
}

LINE_SPACING_MM = 8
TOP_MM = 15
LEFT_MARGIN_MM = 20
RIGHT_PADDING_MM = 8
BOTTOM_PADDING_MM = 12


def glyph_advance(glyph_name, font):
    """Ширина символа в единицах шрифта."""
    return font["hmtx"].metrics.get(
        glyph_name,
        (font["head"].unitsPerEm, 0),
    )[0]


def text_width_units(text, cmap, font):
    """Примерная ширина строки без учёта кернинга."""
    space_name = cmap.get(ord(" "))
    space_width = (
        glyph_advance(space_name, font)
        if space_name
        else font["head"].unitsPerEm // 3
    )
    width = 0

    for char in text:
        if char == "\t":
            width += space_width * 4
            continue

        glyph_name = cmap.get(ord(char))
        if glyph_name is None:
            glyph_name = cmap.get(ord("?"))

        if glyph_name is not None:
            width += glyph_advance(glyph_name, font)

    return width


def wrap_text(text, max_width_units, cmap, font):
    """Переносит строки по словам, длинные слова — по символам."""
    output = []
    paragraphs = text.replace("\t", "    ").splitlines() or [""]

    for paragraph in paragraphs:
        words = paragraph.split()

        if not words:
            output.append("")
            continue

        current = ""

        for word in words:
            candidate = f"{current} {word}".strip()

            if text_width_units(candidate, cmap, font) <= max_width_units:
                current = candidate
                continue

            if current:
                output.append(current)
                current = ""

            # Перенос длинного слова по символам.
            part = ""
            for char in word:
                candidate_part = part + char

                if (
                    part
                    and text_width_units(candidate_part, cmap, font)
                    > max_width_units
                ):
                    output.append(part)
                    part = char
                else:
                    part = candidate_part

            current = part

        if current:
            output.append(current)

    return output or [""]


def make_svg(page_name, text, font_size_pt, starting_line, font):
    width_mm, height_mm = PAGES[page_name]
    units_per_em = font["head"].unitsPerEm
    scale = (font_size_pt * 25.4 / 72) / units_per_em

    cmap = font.getBestCmap()
    glyph_set = font.getGlyphSet()

    available_width_mm = width_mm - LEFT_MARGIN_MM - RIGHT_PADDING_MM
    available_width_units = available_width_mm / scale
    lines = wrap_text(text, available_width_units, cmap, font)

    line_count = (
        math.floor(
            (height_mm - TOP_MM - BOTTOM_PADDING_MM) / LINE_SPACING_MM
        )
        + 1
    )

    first_y = TOP_MM + (starting_line - 1) * LINE_SPACING_MM

    available_text_lines = max(
        0,
        math.floor(
            (height_mm - BOTTOM_PADDING_MM - first_y) / LINE_SPACING_MM
        )
        + 1,
    )
    overflow_lines = max(0, len(lines) - available_text_lines)

    ruler_lines = []
    for index in range(line_count):
        y = TOP_MM + index * LINE_SPACING_MM
        ruler_lines.append(
            f'<line x1="0" y1="{y}" x2="{width_mm}" y2="{y}" '
            'stroke="#8bb8e8" stroke-width="0.25"/>'
        )

    path_elements = []
    baseline_offset_mm = 0

    for line_index, line in enumerate(lines):
        baseline_y = (
            first_y
            + baseline_offset_mm
            + line_index * LINE_SPACING_MM
        )

        if baseline_y > height_mm - BOTTOM_PADDING_MM:
            break

        cursor_x_units = 0

        for char in line:
            if char == " ":
                space_name = cmap.get(ord(" "))
                if space_name:
                    cursor_x_units += glyph_advance(space_name, font)
                else:
                    cursor_x_units += units_per_em // 3
                continue

            glyph_name = cmap.get(ord(char))
            if glyph_name is None:
                glyph_name = cmap.get(ord("?"))
            if glyph_name is None:
                continue

            glyph = glyph_set[glyph_name]
            pen = SVGPathPen(glyph_set)
            glyph.draw(pen)
            path_data = pen.getCommands()

            if path_data:
                x_mm = LEFT_MARGIN_MM + 2 + cursor_x_units * scale
                escaped_path_data = escape(
                    path_data,
                    {chr(34): "&quot;"},
                )
                path_elements.append(
                    f'<path d="{escaped_path_data}" '
                    f'transform="translate({x_mm:.3f},{baseline_y:.3f}) '
                    f'scale({scale:.8f},{-scale:.8f})" '
                    'fill="#111111" stroke="none"/>'
                )

            cursor_x_units += glyph_advance(glyph_name, font)

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg"
        width="{width_mm}mm" height="{height_mm}mm"
        viewBox="0 0 {width_mm} {height_mm}">
    <rect x="0" y="0" width="{width_mm}" height="{height_mm}" fill="white"/>
    {''.join(ruler_lines)}
    <line x1="{LEFT_MARGIN_MM}" y1="0" x2="{LEFT_MARGIN_MM}" y2="{height_mm}"
        stroke="#df7777" stroke-width="0.4"/>
    {''.join(path_elements)}
    </svg>"""

    return svg, overflow_lines


st.title("Plotter Notes")
st.caption("Текст преобразуется в контуры SVG. G-code пока не создаётся.")

if not FONT_PATH.exists():
    st.error(
        f"Не найден файл шрифта `{FONT_PATH.name}`. "
        "Загрузи его в репозиторий рядом с app.py."
    )
    st.stop()

try:
    font = TTFont(str(FONT_PATH))
except Exception as error:
    st.error(f"Не удалось открыть файл шрифта: {error}")
    st.stop()

with st.sidebar:
    page_name = st.selectbox("Формат страницы", list(PAGES.keys()))
    font_size_pt = st.slider("Размер шрифта (pt)", 8, 36, 18)

    width_mm, height_mm = PAGES[page_name]
    max_lines = max(
        1,
        math.floor(
            (height_mm - TOP_MM - BOTTOM_PADDING_MM) / LINE_SPACING_MM
        )
        + 1,
    )

    starting_line = st.number_input(
        "Начальная строка",
        min_value=1,
        max_value=max_lines,
        value=1,
        step=1,
    )

text = st.text_area(
    "Текст",
    value="Напишите текст для плоттера",
    height=160,
    placeholder="Введите текст…",
)

try:
    svg, overflow_lines = make_svg(
        page_name=page_name,
        text=text,
        font_size_pt=font_size_pt,
        starting_line=int(starting_line),
        font=font,
    )

    if overflow_lines:
        st.warning(
            f"Текст не помещается: примерно {overflow_lines} строк(и) "
            "выйдет за нижнюю границу страницы."
        )

    st.subheader("Предпросмотр")
    components.html(svg, height=760, scrolling=True)

    st.download_button(
        label="Скачать SVG с контурами",
        data=svg.encode("utf-8"),
        file_name=f"plotter-notes-{page_name.lower()}.svg",
        mime="image/svg+xml",
    )

except Exception as error:
    st.error(f"Не удалось создать SVG: {error}")
