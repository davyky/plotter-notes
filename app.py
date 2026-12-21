import html
import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(page_title="Plotter Notes", page_icon="✍️")

MM_PER_LINE = 8
LEFT_MARGIN = 18
TOP_MARGIN = 16

st.title("Plotter Notes")
st.caption("Макет разлинованной страницы и экспорт в SVG")

col1, col2 = st.columns(2)

with col1:
    paper = st.selectbox("Формат страницы", ["A5", "A4"])
    start_line = st.number_input(
        "Начать текст со строки",
        min_value=1,
        value=1,
        step=1,
    )

with col2:
    font_size = st.slider("Размер текста, мм", 2, 8, 4)

text = st.text_area(
    "Текст для страницы",
    height=180,
    placeholder="Введите текст — каждая новая строка начнётся на следующей строке листа.",
)

if paper == "A5":
    page_width, page_height = 148, 210
else:
    page_width, page_height = 210, 297

# SVG сохраняет миллиметровые размеры листа и показывает линии тетради.
lines = []
for y in range(TOP_MARGIN, page_height, MM_PER_LINE):
    lines.append(
        f'<line x1="0" y1="{y}" x2="{page_width}" y2="{y}" '
        'stroke="#b7d8f2" stroke-width="0.25"/>'
    )

escaped_text = html.escape(text)
text_rows = escaped_text.splitlines() if escaped_text else [
    "Предпросмотр текста появится здесь"
]

text_elements = []
first_baseline = TOP_MARGIN + start_line * MM_PER_LINE

for index, row in enumerate(text_rows):
    y = first_baseline + index * MM_PER_LINE
    if y < page_height - 3:
        text_elements.append(
            f'<text x="{LEFT_MARGIN + 2}" y="{y}" '
            f'font-family="Arial, sans-serif" font-size="{font_size}" '
            'fill="#222">'
            f'{row if row else "&#160;"}'
            "</text>"
        )

svg = f"""<svg xmlns="http://www.w3.org/2000/svg"
    width="{page_width}mm" height="{page_height}mm"
    viewBox="0 0 {page_width} {page_height}">
  <rect width="{page_width}" height="{page_height}" fill="white"/>
  {''.join(lines)}
  <line x1="{LEFT_MARGIN}" y1="0" x2="{LEFT_MARGIN}" y2="{page_height}"
    stroke="#e88" stroke-width="0.35"/>
  {''.join(text_elements)}
</svg>"""

st.subheader("Предпросмотр")
components.html(svg, height=650, scrolling=True)

st.download_button(
    label="Скачать страницу в SVG",
    data=svg.encode("utf-8"),
    file_name=f"plotter-notes-{paper.lower()}.svg",
    mime="image/svg+xml",
)

st.info(
    "Экспорт SVG готов для проверки макета. "
    "Файл пока не содержит проверенных команд движения принтера."
)
