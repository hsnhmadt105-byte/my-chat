import streamlit as st
st.set_page_config(page_title="شاتي", page_icon="💬")
st.title("💬 شاتي")
if "messages" not in st.session_state:
    st.session_state.messages = []
uploaded = st.file_uploader("ارفع ملف", type=["pdf", "txt", "png", "jpg", "jpeg"])
if uploaded:
    st.success(f"تم رفع: {uploaded.name}")
for m in st.session_state.messages:
    with st.chat_message(m["role"]):
        st.write(m["content"])
prompt = st.chat_input("اكتب رسالتك...")
if prompt:
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.write(prompt)
    reply = f"وصلتني رسالتك: {prompt}"
    st.session_state.messages.append({"role": "assistant", "content": reply})
    with st.chat_message("assistant"):
        st.write(reply)
