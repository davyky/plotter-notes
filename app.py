import base64
import html
import math
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components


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


def wrap_text(text: str, max_chars: int) -> list[str]:
    """Переносит текст по словам, сохраняя пустые строки."""
    result = []

    for paragraph in text.splitlines() or [""]:
        if not paragraph:
            result.append("")
            continue

        words = paragraph.split()
        current = ""

        for word in words:
            # Длинные слова переносим по символам.
            if len(word) > max_chars:
                if current:
                    result.append(current)
                    current = ""

                while len(word) > max_chars:
                    result.append(word[:max_chars])
                    word = word[max_chars:]

            candidate = f"{current} {word}".strip()

            if len(candidate) <= max_chars:
                current = candidate
            else:
                if current:
                    result.append(current)
                current = word

        if current:
            result.append(current)

    return result or [""]


def make_svg(
    page_name: str,
    text: str,
    font_size_pt: int,
    starting_line: int,
    font_data_uri: str | None,
) -> str:
    width_mm, height_mm = PAGES[page_name]

    available_width = width_mm - LEFT_MARGIN_MM - RIGHT_PADDING_MM
    estimated_char_width_mm = (font_size_pt * 25.4 / 72) * 0.58
    max_chars = max(1, int(available_width / estimated_char_width_mm))
    wrapped_lines = wrap_text(text, max_chars)

    line_count = math.floor((height_mm - TOP_MM - BOTTOM_PADDING_MM) / LINE_SPACING_MM) + 1
    first_y = TOP_MM + (starting_line - 1) * LINE_SPACING_MM

    font_css = ""
    font_family = "sans-serif"

    if font_data_uri:
        font_family = "PlotterFont"
        font_css = f"""
        @font-face {{
            font-family: 'PlotterFont';
            src: url('{font_data_uri}') format('truetype');
        }}
        """

    ruler_lines = []
    for i in range(line_count):
        y = TOP_MM + i * LINE_SPACING_MM
        ruler_lines.append(
            f'<line x1="0" y1="{y}" x2="{width_mm}" y2="{y}" '
            f'stroke="#8bb8e8" stroke-width="0.25"/>'
        )

    text_elements = []
    baseline_offset = 3.1

    for index, line in enumerate(wrapped_lines):
        y = first_y + baseline_offset + index * LINE_SPACING_MM

        if y > height_mm - BOTTOM_PADDING_MM:
            break

        escaped_line = html.escape(line)
        text_elements.append(
            f'<text x="{LEFT_MARGIN_MM + 2}" y="{y}" '
            f'font-family="{font_family}" font-size="{font_size_pt * 25.4 / 72:.3f}" '
            f'fill="#111111">{escaped_line}</text>'
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg"
        xmlns:xlink="http://www.w3.org/1999/xlink"
        width="{width_mm}mm" height="{height_mm}mm"
        viewBox="0 0 {width_mm} {height_mm}">
    <defs>
        <style>{font_css}</style>
    </defs>
    <rect x="0" y="0" width="{width_mm}" height="{height_mm}" fill="white"/>
    {''.join(ruler_lines)}
    <line x1="{LEFT_MARGIN_MM}" y1="0" x2="{LEFT_MARGIN_MM}" y2="{height_mm}"
        stroke="#df7777" stroke-width="0.4"/>
    {''.join(text_elements)}
    </svg>"""


st.title("Plotter Notes")
st.caption("Предпросмотр разлинованной страницы и экспорт SVG для проверки раскладки.")

with st.sidebar:
    page_name = st.selectbox("Формат страницы", list(PAGES.keys()))
    font_size_pt = st.slider("Размер шрифта (pt)", min_value=8, max_value=36, value=18)

    width_mm, height_mm = PAGES[page_name]
    max_lines = max(
        1,
        math.floor((height_mm - TOP_MM - BOTTOM_PADDING_MM) / LINE_SPACING_MM) + 1,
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

font_data_uri = None
if FONT_PATH.exists():
    font_b64 = base64.b64encode(FONT_PATH.read_bytes()).decode("ascii")
    font_data_uri = f"data:font/ttf;base64,{font_b64}"
else:
    st.warning(
        f"Файл шрифта не найден: `{FONT_PATH.name}`. "
        "Проверь, что он загружен в корень репозитория рядом с `app.py`."
    )

svg = make_svg(
    page_name=page_name,
    text=text,
    font_size_pt=font_size_pt,
    starting_line=int(starting_line),
    font_data_uri=font_data_uri,
)

st.subheader("Предпросмотр")
components.html(svg, height=760, scrolling=True)

st.download_button(
    label="Скачать SVG",
    data=svg.encode("utf-8"),
    file_name=f"plotter-notes-{page_name.lower()}.svg",
    mime="image/svg+xml",
)
