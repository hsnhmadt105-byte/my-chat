import streamlit as st
st.title("💬 شاتي")
if "messages" not in st.session_state:
    st.session_state.messages = []
for m in st.session_state.messages:
    st.chat_message(m["role"]).write(m["content"])
p = st.chat_input("اكتب رسالتك...")
if p:
    st.session_state.messages.append({"role":"user","content":p})
    st.session_state.messages.append({"role":"assistant","content":"وصلتني: "+p})
    st.rerun()
