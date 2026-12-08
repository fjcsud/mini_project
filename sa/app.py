import streamlit as st
from quiz_page import render_quiz
st.set_page_config(page_title='오늘의 OX 퀴즈',page_icon='♻️',layout='centered')
render_quiz()
