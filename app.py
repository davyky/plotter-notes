import streamlit as st

st.set_page_config(page_title="Plotter Notes", page_icon="✍️")

st.title("Plotter Notes")
st.caption("Макет приложения для подготовки заметок к печати на плоттере")

col1, col2 = st.columns(2)

with col1:
    paper = st.selectbox("Формат страницы", ["A4", "A5"])
    start_line = st.number_input("Начальная строка", min_value=1, value=1, step=1)

with col2:
    font_size = st.slider("Размер текста", min_value=10, max_value=32, value=16)

text = st.text_area("Текст для страницы", height=180, placeholder="Введите текст…")

st.subheader("Предпросмотр")

width = "210mm" if paper == "A4" else "148mm"
height = "297mm" if paper == "A4" else "210mm"

preview_text = text if text else "Предпросмотр текста появится здесь"

st.markdown(
    f"""
    <div style="
        width: min({width}, 100%);
        min-height: {height};
        box-sizing: border-box;
        padding: 18mm;
        border: 1px solid #aaa;
        background: white;
        color: #222;
        font-size: {font_size}px;
        white-space: pre-wrap;
        overflow-wrap: anywhere;
    ">
        <div style="color: #777; font-size: 12px; margin-bottom: 12px;">
            Начальная строка: {start_line}
        </div>
        {preview_text}
    </div>
    """,
    unsafe_allow_html=True,
)

st.info("Это только макет. Экспорт траекторий и отправка на принтер пока не добавлены.")
