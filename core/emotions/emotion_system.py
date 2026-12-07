# core/emotions/emotion_system.py
import os
import json
import pickle
import numpy as np
import torch
import psycopg2
from psycopg2.extras import RealDictCursor
from sentence_transformers import SentenceTransformer
from .emotion_base import EmotionalResponse, EmotionType
from typing import List, Dict, Optional
import difflib

DB_CONFIG = {
    'host': 'localhost',
    'database': 'postgres',
    'user': 'postgres',
    'password': 'postgres'
}

class EmotionMLP(torch.nn.Module):
    def __init__(self, input_dim=384, hidden_dim=256, num_classes=10):
        super().__init__()
        self.net = torch.nn.Sequential(
            torch.nn.Linear(input_dim, hidden_dim),
            torch.nn.ReLU(),
            torch.nn.Dropout(0.3),
            torch.nn.Linear(hidden_dim, hidden_dim // 2),
            torch.nn.ReLU(),
            torch.nn.Dropout(0.3),
            torch.nn.Linear(hidden_dim // 2, num_classes)
        )

    def forward(self, x):
        return self.net(x)

class EmotionSystem:
    def __init__(self):
        self.current_emotions = []
        self.emotion_history = []
        self.insight_history = []
        self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        self.embedder = SentenceTransformer('all-MiniLM-L6-v2')

        # Загружаем MLP-классификатор
        self.classifier = None
        self.label_encoder = None
        self._load_classifier()

        # Загружаем эмбеддинги эмоций для fallback (если MLP не загрузится)
        self._load_emotion_embeddings()
        self._load_event_embeddings()

    def _load_classifier(self):
        model_path = os.path.join(os.path.dirname(__file__), "emotion_mlp.pth")
        encoder_path = os.path.join(os.path.dirname(__file__), "emotion_label_encoder.pkl")

        if not os.path.exists(model_path) or not os.path.exists(encoder_path):
            print("⚠️ MLP-классификатор не найден, используем fallback.")
            return

        try:
            with open(encoder_path, "rb") as f:
                self.label_encoder = pickle.load(f)
            num_classes = len(self.label_encoder.classes_)
            self.classifier = EmotionMLP(num_classes=num_classes).to(self.device)
            self.classifier.load_state_dict(torch.load(model_path, map_location=self.device))
            self.classifier.eval()
            print(f"✅ MLP-классификатор загружен, {num_classes} классов.")
        except Exception as e:
            print(f"⚠️ Ошибка загрузки MLP-классификатора: {e}")
            self.classifier = None
            self.label_encoder = None

    def _load_emotion_embeddings(self):
        try:
            conn = psycopg2.connect(**DB_CONFIG)
            cur = conn.cursor(cursor_factory=RealDictCursor)
            cur.execute("SELECT type, embedding FROM agi_evolution.emotion_respons WHERE embedding IS NOT NULL")
            self.emotion_embeddings = {}
            for row in cur.fetchall():
                emb = np.array(row['embedding']) if isinstance(row['embedding'], list) else np.array(json.loads(row['embedding']))
                self.emotion_embeddings[row['type']] = emb
            cur.close()
            conn.close()
            print(f"✅ Загружено {len(self.emotion_embeddings)} эмоций с эмбеддингами.")
        except Exception as e:
            print(f"⚠️ Ошибка загрузки эмбеддингов эмоций: {e}")
            self.emotion_embeddings = {}

    def _load_event_embeddings(self):
        try:
            conn = psycopg2.connect(**DB_CONFIG)
            cur = conn.cursor(cursor_factory=RealDictCursor)
            cur.execute("SELECT description, embedding FROM agi_evolution.trigger_event WHERE embedding IS NOT NULL")
            self.event_embeddings = {}
            for row in cur.fetchall():
                emb = np.array(row['embedding']) if isinstance(row['embedding'], list) else np.array(json.loads(row['embedding']))
                self.event_embeddings[row['description']] = emb
            cur.close()
            conn.close()
            print(f"✅ Загружено {len(self.event_embeddings)} событий с эмбеддингами.")
        except Exception as e:
            print(f"⚠️ Ошибка загрузки эмбеддингов событий: {e}")
            self.event_embeddings = {}

    def get_event_embedding_from_db(self, description: str) -> Optional[np.ndarray]:
        if not self.event_embeddings:
            return None
        if description in self.event_embeddings:
            return self.event_embeddings[description]
        # Частичное совпадение
        for key, emb in self.event_embeddings.items():
            if description in key or key in description:
                return emb
        return None

    def predict_emotion(self, event_embedding: np.ndarray) -> Dict:
        # Используем MLP, если он загружен
        if self.classifier is not None and self.label_encoder is not None:
            with torch.no_grad():
                input_tensor = torch.FloatTensor(event_embedding).unsqueeze(0).to(self.device)
                logits = self.classifier(input_tensor)
                probs = torch.softmax(logits, dim=1)
                pred_idx = torch.argmax(probs, dim=1).item()
                emotion_type = self.label_encoder.inverse_transform([pred_idx])[0]
                probability = probs[0, pred_idx].item()
                return {
                    'type': emotion_type,
                    'intensity': probability,
                    'probability': probability,
                    'embedding': None  # не используем эмбеддинг для MLP
                }

        # Fallback: косинусное сходство с эмбеддингами эмоций
        if self.emotion_embeddings:
            best_emotion = None
            best_sim = -1.0
            for em_type, emb in self.emotion_embeddings.items():
                sim = np.dot(event_embedding, emb) / (np.linalg.norm(event_embedding) * np.linalg.norm(emb) + 1e-8)
                if sim > best_sim:
                    best_sim = sim
                    best_emotion = em_type
            if best_emotion:
                return {
                    'type': best_emotion,
                    'intensity': min(1.0, best_sim * 1.2),
                    'probability': best_sim
                }

        return {'type': 'neutral', 'intensity': 0.1, 'probability': 0.5}

    def process_sensory_input(self, sensory_data: Dict) -> List[EmotionalResponse]:
        context = sensory_data.get('context', {})
        event_description = context.get('event_description', '')

        # Пытаемся получить готовый эмбеддинг события из БД
        event_embedding = self.get_event_embedding_from_db(event_description)

        if event_embedding is None:
            # Если не нашли — генерируем из текста
            event_embedding = self._sensory_to_embedding(sensory_data)

        prediction = self.predict_emotion(event_embedding)

        # Маппинг типа эмоции
        emotion_type_str = prediction.get('type', 'neutral')
        try:
            emotion_type = EmotionType[emotion_type_str.upper()]
        except KeyError:
            emotion_type = EmotionType.NEUTRAL

        response = EmotionalResponse(
            emotion_type=emotion_type,
            intensity=prediction.get('intensity', 0.5),
            valence=0.0,
            arousal=0.0,
            embedding=prediction.get('embedding', np.zeros(64))
        )
        self.current_emotions = [response]
        return [response]

    def _sensory_to_embedding(self, sensory_data: Dict) -> np.ndarray:
        # fallback — если не удалось найти в БД
        context = sensory_data.get('context', {})
        nearby = context.get('nearby_object', {})
        other_bots = context.get('other_bots', [])
        bots_info = ", ".join([f"бот на расстоянии {b['distance']:.1f} со здоровьем {b['health']}" for b in other_bots[:3]])
        text = f"Сенсорные данные: рядом объект {nearby}. Другие боты: {bots_info}."
        return self.embedder.encode(text)

