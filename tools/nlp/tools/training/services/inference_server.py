#!/usr/bin/env python3
# FastAPI inference service with explanation stubs and Prometheus metrics.

import os, time
from typing import List, Dict, Any
import torch
from fastapi import FastAPI
from pydantic import BaseModel
from transformers import AutoTokenizer, AutoModelForSequenceClassification
from nlp.preprocess import preprocess
from starlette.middleware.cors import CORSMiddleware
from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST
from fastapi import Response

MODEL_DIR = os.getenv("MODEL_DIR", "artifacts/xlmr")
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"

app = FastAPI(title="Hate Detection Inference")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"]
)

tok = AutoTokenizer.from_pretrained(MODEL_DIR)
model = AutoModelForSequenceClassification.from_pretrained(MODEL_DIR).to(DEVICE)
model.eval()

REQS = Counter("infer_requests_total", "Total inference requests")
LAT = Histogram("infer_latency_seconds", "Inference latency seconds")
ERRORS = Counter("infer_errors_total", "Total inference errors")

class PredictIn(BaseModel):
    text: str
    user_id: str
    channel_id: str
    language_hint: str | None = None
    message_id: str | None = None

class PredictOut(BaseModel):
    language: str
    toxicity_score: float
    label: str
    explanation_tokens: List[str]
    confidence: float

@app.get("/healthz")
def healthz():
    return {"status": "ok"}

@app.get("/metrics")
def metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)

@app.post("/predict", response_model=PredictOut)
def predict(inp: PredictIn):
    REQS.inc()
    t0 = time.time()
    try:
        p = preprocess(inp.text, inp.language_hint)
        enc = tok(p["text"], return_tensors="pt", truncation=True, max_length=192)
        enc = {k: v.to(DEVICE) for k,v in enc.items()}
        with torch.no_grad():
            out = model(**enc)
            logits = out.logits.softmax(-1).cpu().numpy()[0]
        score = float(logits[1])
        label = "toxic" if score >= 0.5 else "non_toxic"
        # naive explanation stub: top tokens by attention proxy (token logit gradient optional)
        tokens = tok.convert_ids_to_tokens(enc["input_ids"][0].cpu().numpy().tolist())
        explanation = tokens[:10]
        return {
            "language": p["language"],
            "toxicity_score": score,
            "label": label,
            "explanation_tokens": explanation,
            "confidence": max(score, 1.0 - score)
        }
    except Exception as e:
        ERRORS.inc()
        raise e
    finally:
        LAT.observe(time.time() - t0)