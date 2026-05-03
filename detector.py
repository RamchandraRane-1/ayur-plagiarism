# detector.py
# This module handles the actual plagiarism detection logic.
# It uses sentence embeddings to compute semantic similarity
# between the input text and the reference corpus.

import nltk
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity
from keywords import keyword_boost, AYURVEDIC_KEYWORDS
from corpus import REFERENCE_CORPUS

# Download punkt tokenizer for sentence splitting (only needed once)
nltk.download('punkt', quiet=True)
nltk.download('punkt_tab', quiet=True)

# Load the embedding model once at module level
# all-MiniLM-L6-v2 is small, fast, and free
model = SentenceTransformer('all-MiniLM-L6-v2')

# Pre-compute embeddings for the reference corpus
# We do this once so we don't recompute on every request
CORPUS_EMBEDDINGS = model.encode(REFERENCE_CORPUS)


def split_sentences(text: str) -> list:
    """Split input text into individual sentences."""
    return nltk.sent_tokenize(text)


def explain_score(score: float, sentence: str) -> str:
    """
    Generate a plain-language explanation for a similarity score.
    This is what makes the tool feel like a product, not just code.
    """
    has_keywords = any(kw in sentence.lower() for kw in AYURVEDIC_KEYWORDS)

    if score >= 0.90:
        base = "Very high semantic similarity detected. This sentence closely matches existing content."
    elif score >= 0.75:
        base = "High similarity detected. This sentence may be a paraphrase of existing Ayurvedic content."
    elif score >= 0.60:
        base = "Moderate similarity detected. The sentence shares conceptual overlap with reference material."
    else:
        base = "Low similarity. This sentence appears to be original or sufficiently distinct."

    if has_keywords and score >= 0.60:
        base += " The presence of Ayurvedic terminology suggests domain-specific conceptual overlap."

    return base


def get_risk_label(flagged_ratio: float) -> tuple:
    """
    Return a document-level risk label and color
    based on the proportion of flagged sentences.
    """
    if flagged_ratio >= 0.5:
        return "High Similarity Risk", "red"
    elif flagged_ratio >= 0.25:
        return "Moderate Similarity Risk", "orange"
    else:
        return "Low Similarity Risk", "green"


def analyze_text(input_text: str, threshold: float = 0.60) -> dict:
    """
    Main analysis function.
    Takes input text, returns a structured result dict.
    """
    sentences = split_sentences(input_text)

    if not sentences:
        return {"error": "No sentences detected in input."}

    # Compute embeddings for input sentences
    input_embeddings = model.encode(sentences)

    results = []

    for i, (sentence, embedding) in enumerate(zip(sentences, input_embeddings)):
        # Compute cosine similarity against all corpus sentences
        similarities = cosine_similarity([embedding], CORPUS_EMBEDDINGS)[0]

        # Get the highest similarity score
        max_score = float(max(similarities))
        best_match_idx = int(similarities.argmax())
        best_match = REFERENCE_CORPUS[best_match_idx]

        # Apply Ayurvedic keyword boost
        boost = keyword_boost(sentence)
        adjusted_score = min(max_score + boost, 1.0)

        # Flag if adjusted score exceeds threshold
        is_flagged = adjusted_score >= threshold

        results.append({
            "sentence": sentence,
            "score": round(adjusted_score, 3),
            "best_match": best_match,
            "flagged": is_flagged,
            "explanation": explain_score(adjusted_score, sentence)
        })

    # Compute document-level stats
    flagged = [r for r in results if r["flagged"]]
    flagged_ratio = len(flagged) / len(results)
    risk_label, risk_color = get_risk_label(flagged_ratio)

    return {
        "total_sentences": len(results),
        "flagged_count": len(flagged),
        "flagged_ratio": round(flagged_ratio, 2),
        "risk_label": risk_label,
        "risk_color": risk_color,
        "sentences": results
    }