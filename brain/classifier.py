import json, os, pickle
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.svm import LinearSVC
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import LabelEncoder

INTENTS_PATH = os.path.join(os.path.dirname(__file__), '..', 'data', 'intents.json')
MODEL_PATH   = os.path.join(os.path.dirname(__file__), '..', 'data', 'classifier.pkl')

class Classifier:
    def __init__(self):
        self.pipeline = None
        self.encoder  = LabelEncoder()
        if os.path.exists(MODEL_PATH):
            self._load()
            print("[ADVENT] Classifier loaded.")
        else:
            print("[ADVENT] Training classifier...")
            self.train()

    def _load_data(self):
        with open(INTENTS_PATH, 'r') as f:
            data = json.load(f)
        texts, labels = [], []
        for intent in data['intents']:
            for pattern in intent['patterns']:
                texts.append(pattern.lower())
                labels.append(intent['tag'])
        return texts, labels

    def train(self):
        texts, labels = self._load_data()
        encoded = self.encoder.fit_transform(labels)
        self.pipeline = Pipeline([
            ('tfidf', TfidfVectorizer(ngram_range=(1,2),
                                      max_features=5000,
                                      sublinear_tf=True)),
            ('clf', LinearSVC(max_iter=1000, C=1.0))
        ])
        self.pipeline.fit(texts, encoded)
        self._save()
        print(f"[ADVENT] Trained on {len(texts)} examples, {len(set(labels))} intents.")

    def predict(self, text: str) -> str:
        if not self.pipeline:
            return "unknown"
        text = text.lower().strip()
        pred = self.pipeline.predict([text])[0]
        intent = self.encoder.inverse_transform([pred])[0]
        scores = self.pipeline.decision_function([text])[0]
        if float(np.max(scores)) < 0.2:
            return "unknown"
        return intent

    def add_example(self, text: str, intent: str):
        """Teach ADVENT a new example — called from correction flow."""
        with open(INTENTS_PATH, 'r') as f:
            data = json.load(f)

        matched = False
        for item in data['intents']:
            if item['tag'] == intent:
                if text.lower() not in [p.lower() for p in item['patterns']]:
                    item['patterns'].append(text.lower())
                matched = True
                break

        if not matched:
            data['intents'].append({'tag': intent, 'patterns': [text.lower()]})

        with open(INTENTS_PATH, 'w') as f:
            json.dump(data, f, indent=2)

        print(f"[ADVENT] Learned: '{text}' -> '{intent}'. Retraining...")
        self.train()

    def all_intents(self) -> list:
        with open(INTENTS_PATH, 'r') as f:
            data = json.load(f)
        return [i['tag'] for i in data['intents']]

    def _save(self):
        with open(MODEL_PATH, 'wb') as f:
            pickle.dump({'pipeline': self.pipeline, 'encoder': self.encoder}, f)

    def _load(self):
        with open(MODEL_PATH, 'rb') as f:
            saved = pickle.load(f)
        self.pipeline = saved['pipeline']
        self.encoder  = saved['encoder']