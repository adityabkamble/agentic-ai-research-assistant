import streamlit as st
from agent import run_research
from llm import DEFAULT_MODEL, get_llm
from quality import make_pdf, validate_citations
st.set_page_config(page_title='Agentic AI Research Assistant', page_icon='🔎')
st.title('🔎 Agentic AI Research Assistant')
st.caption('LangGraph planner → researcher → writer, with retries, citation validation and PDF export.')
with st.sidebar:
    st.header('Settings')
    user_key = st.text_input('Groq API key (optional)', type='password', help='Leave empty to use server key or extractive fallback.')
    model = st.text_input('Groq model', value=DEFAULT_MODEL)
    st.markdown('**How it works**\n1. Planner breaks the question into 3 searches.\n2. Researcher gathers web/arXiv sources (with retries).\n3. Writer reports with [n] citations; invalid citations are stripped and reported.')
try:
    server_key = st.secrets.get('GROQ_API_KEY')
except Exception:
    server_key = None
question = st.text_area('Research question', placeholder='e.g. How do LangGraph agents differ from simple RAG chatbots?')
if st.button('Research', type='primary') and question.strip():
    with st.spinner('Planning, searching and writing…'):
        llm = get_llm(api_key=user_key or server_key, model=model)
        st.session_state['result'] = run_research(question.strip(), llm=llm)
        st.session_state['question'] = question.strip()
result = st.session_state.get('result')
if result:
    st.subheader('Plan'); st.write(result.get('plan', []))
    cleaned, cr = (result.get('report', ''), result['citation_report']) if result.get('citation_report') and result['citation_report'].get('source_count') == len(result.get('sources', [])) else validate_citations(result.get('report', ''), result.get('sources', [])); result['report'] = cleaned; result['citation_report'] = cr; st.subheader('Report'); st.markdown(cleaned)
    
    st.subheader('Report'); st.markdown(cleaned); st.caption(f"Citation check: {len(cr.get('valid', []))} valid, {len(cr.get('invalid', []))} invalid removed, {cr.get('source_count', 0)} sources.")
    st.subheader('Sources')
    for i, s in enumerate(result.get('sources', []), 1):
        st.markdown(f"{i}. [{s.get('title','Source')}]({s.get('url','')})")
    st.download_button('Download report as PDF', data=make_pdf(st.session_state.get('question', 'Research report'), result.get('report', '')), file_name='research-report.pdf', mime='application/pdf')
    st.download_button('Download report as Markdown', data=result.get('report', ''), file_name='research-report.md')
