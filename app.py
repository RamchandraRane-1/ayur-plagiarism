# app.py
# Main Streamlit application for the Ayurvedic Plagiarism Detection Tool

import streamlit as st
import requests
from bs4 import BeautifulSoup
from detector import analyze_text

# --- Page Config ---
st.set_page_config(
    page_title="AyurCheck",
    layout="wide"
)

# --- Header ---
st.title("AyurCheck")
st.subheader("Plagiarism Detection Tool for Ayurvedic Research Articles")

# --- Input Section ---
input_mode = st.radio("Choose input method:", ["Paste Text", "Enter URL"], horizontal=True)

input_text = ""

if input_mode == "Paste Text":
    input_text = st.text_area(
        "Paste your Ayurvedic research article or excerpt here:",
        height=200,
        placeholder="Paste article text here..."
    )

elif input_mode == "Enter URL":
    url = st.text_input("Enter the URL of the Ayurvedic article:")
    st.caption("Best results with PubMed Central articles (pmc.ncbi.nlm.nih.gov). Most other journal sites block automated access. Use Paste Text mode for other sources.")
    if url:
        with st.spinner("Extracting text from URL..."):
            try:
                jina_url = f"https://r.jina.ai/{url}"
                headers = {"Accept": "text/plain"}
                response = requests.get(jina_url, headers=headers, timeout=20)
                raw_text = response.text

                # Clean the extracted text
                lines = raw_text.split("\n")
                clean_lines = []
                for line in lines:
                    line = line.strip()
                    # Skip empty lines
                    if not line:
                        continue
                    # Skip image references
                    if line.startswith("!") or "[Image" in line:
                        continue
                    # Skip bare URLs
                    if line.startswith("http") and " " not in line:
                        continue
                    # Skip very short lines under 15 chars
                    if len(line) < 15:
                        continue
                    # Skip reference list lines
                    if line.startswith("[") and "]" in line[:10]:
                        continue
                    # Skip DOI and reference lines
                    if line.startswith("doi:") or line.startswith("10.") or line.startswith("* "):
                        continue
                    # Skip navigation words
                    nav_words = ["log in", "log out", "skip to main",
                                "official website", "secure website", "click here"]
                    if any(word in line.lower() for word in nav_words):
                        continue
                    clean_lines.append(line)

                input_text = " ".join(clean_lines)

                if not input_text.strip():
                    st.error("Could not extract readable text. Please paste the article text manually.")
                else:
                    st.success(f"Text extracted ({len(input_text)} characters).")
                    st.text_area("Preview:", value=input_text[:500] + "...",
                               height=150, disabled=True)

            except Exception as e:
                st.error(f"Could not extract text: {e}")

# --- Threshold Slider ---
threshold = st.slider(
    "Similarity threshold (sentences above this score are flagged):",
    min_value=0.40,
    max_value=0.95,
    value=0.60,
    step=0.05,
    help="Lower threshold = more sensitive. Higher threshold = stricter."
)

# --- Run Analysis ---
if st.button("Analyze for Plagiarism", type="primary"):
    if not input_text.strip():
        st.warning("Please provide some text or a valid URL before analyzing.")
    else:
        with st.spinner("Analyzing full article... this may take up to 60 seconds."):
            result = analyze_text(input_text, threshold=threshold)
        # Store result in session state so it persists when checkbox is toggled
        st.session_state["result"] = result

# --- Display Results (outside button block so checkbox works) ---
if "result" in st.session_state:
    result = st.session_state["result"]

    if "error" in result:
        st.error(result["error"])
    else:
        st.divider()

        # --- Document-Level Summary ---
        st.subheader("Document Summary")

        col1, col2, col3 = st.columns(3)
        col1.metric("Total Sentences", result["total_sentences"])
        col2.metric("Flagged Sentences", result["flagged_count"])
        col3.metric("Flagged Ratio", f"{int(result['flagged_ratio'] * 100)}%")

        st.markdown(f"### Overall Risk: **{result['risk_label']}**")

        st.divider()

        # --- Sentence-Level Results ---
        st.subheader("Sentence-Level Analysis")

        # Checkbox is now outside button block, so toggling it works correctly
        flagged_only = st.checkbox("Show flagged sentences only", value=True)

        for item in result["sentences"]:
            if flagged_only and not item["flagged"]:
                continue

            if item["score"] >= 0.75:
                border_color = "#FF4B4B"
            elif item["score"] >= 0.60:
                border_color = "#FFA500"
            else:
                border_color = "#21C55D"

            st.markdown(
                f"""
                <div style="border-left: 4px solid {border_color}; padding: 10px; margin-bottom: 10px; background-color: #1E1E1E; border-radius: 4px;">
                    <p style="color: #FFFFFF; margin: 0 0 6px 0;"><b>Sentence:</b> {item['sentence']}</p>
                    <p style="color: #AAAAAA; margin: 0 0 4px 0;"><b>Similarity Score:</b> {item['score']}</p>
                    <p style="color: #AAAAAA; margin: 0 0 4px 0;"><b>Closest Match:</b> <i>{item['best_match']}</i></p>
                    <p style="color: #CCCCCC; margin: 0;"><b>Explanation:</b> {item['explanation']}</p>
                </div>
                """,
                unsafe_allow_html=True
            )
        