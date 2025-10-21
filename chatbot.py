import json
import os
import pickle
import random
import string
import re
import nltk
from difflib import get_close_matches
from nltk.stem import WordNetLemmatizer
from nltk.tokenize import TreebankWordTokenizer
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression

# Download WordNet if missing
try:
    nltk.data.find('corpora/wordnet')
except LookupError:
    nltk.download('wordnet')

# Paths
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
INTENTS_PATH = os.path.join(BASE_DIR, "intents.json")
MODEL_PATH = os.path.join(BASE_DIR, "model.pkl")
VECTORIZER_PATH = os.path.join(BASE_DIR, "vectorizer.pkl")
VOCAB_PATH = os.path.join(BASE_DIR, "vocab.pkl")

# Lemmatizer and tokenizer
LEMMATIZER = WordNetLemmatizer()
tokenizer = TreebankWordTokenizer()

# --- Preprocessing Functions ---

def clean_sentence(sentence):
    sentence = sentence.lower().strip()
    sentence = sentence.translate(str.maketrans("", "", string.punctuation))
    tokens = tokenizer.tokenize(sentence)
    return [LEMMATIZER.lemmatize(tok) for tok in tokens]

def build_vocabulary(intents_list):
    vocab = set()
    for intent in intents_list:
        for pattern in intent["patterns"]:
            tokens = clean_sentence(pattern)
            vocab.update(tokens)
    return sorted(vocab)

def correct_misspellings(tokens, vocab, cutoff=0.85):
    corrected = []
    for tok in tokens:
        if tok in vocab:
            corrected.append(tok)
        else:
            matches = get_close_matches(tok, vocab, n=1, cutoff=cutoff)
            corrected.append(matches[0] if matches else tok)
    return corrected

def preprocess_for_vectorizer(raw_sentence, vocab):
    tokens = clean_sentence(raw_sentence)
    corrected_tokens = correct_misspellings(tokens, vocab)
    return " ".join(corrected_tokens)

# --- Model Training and Loading ---

def train_model():
    with open(INTENTS_PATH, 'r', encoding='utf-8') as f:
        data = json.load(f)

    responses_map = {}
    corpus = []
    labels = []
    vocab = build_vocabulary(data)

    for intent in data:
        tag = intent["intent"]
        responses_map[tag] = intent["responses"]
        for pattern in intent["patterns"]:
            cleaned = preprocess_for_vectorizer(pattern, vocab)
            corpus.append(cleaned)
            labels.append(tag)

    vectorizer = TfidfVectorizer()
    X_vectors = vectorizer.fit_transform(corpus)
    clf = LogisticRegression(max_iter=200)
    clf.fit(X_vectors, labels)

    pickle.dump(clf, open(MODEL_PATH, 'wb'))
    pickle.dump(vectorizer, open(VECTORIZER_PATH, 'wb'))
    pickle.dump(vocab, open(VOCAB_PATH, 'wb'))

    return clf, vectorizer, responses_map, vocab, {}, {}

def load_model():
    if not (os.path.exists(MODEL_PATH) and os.path.exists(VECTORIZER_PATH) and os.path.exists(VOCAB_PATH)):
        return train_model()

    clf = pickle.load(open(MODEL_PATH, 'rb'))
    vectorizer = pickle.load(open(VECTORIZER_PATH, 'rb'))
    vocab = pickle.load(open(VOCAB_PATH, 'rb'))

    with open(INTENTS_PATH, 'r', encoding='utf-8') as f:
        data = json.load(f)
    responses_map = {intent["intent"]: intent["responses"] for intent in data}
    intents_context_filter = {intent["intent"]: intent.get("context_filter", "") for intent in data}
    intents_context_set = {intent["intent"]: intent.get("context_set", "") for intent in data}

    return clf, vectorizer, responses_map, vocab, intents_context_filter, intents_context_set

clf, vectorizer, RESPONSES, VOCAB, CONTEXT_FILTERS, CONTEXT_SETS = load_model()

# --- Response Logic ---

def get_response(user_input, context):
    cleaned_input = preprocess_for_vectorizer(user_input, VOCAB)
    vect = vectorizer.transform([cleaned_input])
    pred_tag = clf.predict(vect)[0]

    context_filter = CONTEXT_FILTERS.get(pred_tag, "")
    if context_filter and context_filter not in context:
        pred_tag = "Greeting"

    if pred_tag == "Order_Status_ProvideNumber":
        m = re.search(r'\b(\d{4,})\b', user_input)
        if m:
            context["order_number"] = m.group(1)
    elif pred_tag == "Order_Status_ProvideEmail":
        m = re.search(r'[\w\.-]+@[\w\.-]+', user_input)
        if m:
            context["order_email"] = m.group(0)

    possible_responses = RESPONSES.get(pred_tag, ["Sorry, I didn’t understand."])
    response = random.choice(possible_responses)

    placeholders = {
        "{order_number}": context.get("order_number", ""),
        "{order_email}": context.get("order_email", "")
    }
    for ph, val in placeholders.items():
        if ph in response and val:
            response = response.replace(ph, val)

    context_set = CONTEXT_SETS.get(pred_tag, "")
    if context_set:
        context[context_set] = True

    return response, context
