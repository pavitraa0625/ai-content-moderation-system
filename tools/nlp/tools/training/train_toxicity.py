#!/usr/bin/env python3
# Train multilingual toxicity classifier with Hugging Face Transformers.
# Computes per-language metrics and saves artifacts.

import os, json, random
from dataclasses import dataclass
from typing import List, Dict
import numpy as np
from datasets import load_dataset, Dataset, DatasetDict
from transformers import (
    AutoTokenizer, AutoModelForSequenceClassification,
    DataCollatorWithPadding, TrainingArguments, Trainer
)
from sklearn.metrics import precision_recall_fscore_support, accuracy_score
import torch

LABEL2ID = {"non_toxic":0, "toxic":1}
ID2LABEL = {v:k for k,v in LABEL2ID.items()}

@dataclass
class Config:
    model_name: str = "xlm-roberta-base"  # alt: 'distilbert-base-multilingual-cased'
    train_files: List[str] = None  # JSONL with fields: text, language, label
    output_dir: str = "artifacts/xlmr"
    batch_size: int = 16
    lr: float = 3e-5
    epochs: int = 3
    fp16: bool = True
    max_length: int = 192

def read_jsonl(files: List[str]) -> List[Dict]:
    data = []
    for fp in files:
        with open(fp, encoding="utf-8") as f:
            for line in f:
                try:
                    obj = json.loads(line)
                    if "text" in obj and "label" in obj:
                        data.append(obj)
                except Exception:
                    pass
    return data

def split_by_language(items: List[Dict], seed=42):
    random.seed(seed)
    by_lang = {}
    for x in items:
        lang = x.get("language","en")
        by_lang.setdefault(lang, []).append(x)
    train, val, test = [], [], []
    for lang, arr in by_lang.items():
        random.shuffle(arr)
        n = len(arr)
        t = int(n*0.6); v = int(n*0.2)
        train += arr[:t]; val += arr[t:t+v]; test += arr[t+v:]
    return train, val, test

def make_dataset(items: List[Dict]) -> Dataset:
    return Dataset.from_list(items)

def compute_metrics(eval_pred):
    logits, labels = eval_pred
    preds = np.argmax(logits, axis=-1)
    pr, rc, f1, _ = precision_recall_fscore_support(labels, preds, average="binary", zero_division=0)
    acc = accuracy_score(labels, preds)
    return {"precision": pr, "recall": rc, "f1": f1, "accuracy": acc}

def main(cfg: Config):
    os.makedirs(cfg.output_dir, exist_ok=True)
    all_items = read_jsonl(cfg.train_files)
    for x in all_items:
        x["label_id"] = LABEL2ID.get(x["label"], 0)

    train, val, test = split_by_language(all_items)
    ds = DatasetDict({
        "train": make_dataset(train),
        "validation": make_dataset(val),
        "test": make_dataset(test),
    })

    tok = AutoTokenizer.from_pretrained(cfg.model_name, use_fast=True)
    def preprocess(ex):
        enc = tok(ex["text"], truncation=True, max_length=cfg.max_length)
        enc["labels"] = ex["label_id"]
        enc["language"] = ex.get("language","en")
        return enc
    ds_tok = ds.map(preprocess, batched=True, remove_columns=ds["train"].column_names)
    collator = DataCollatorWithPadding(tokenizer=tok)

    model = AutoModelForSequenceClassification.from_pretrained(
        cfg.model_name, num_labels=len(LABEL2ID), id2label=ID2LABEL, label2id=LABEL2ID
    )

    args = TrainingArguments(
        output_dir=cfg.output_dir,
        learning_rate=cfg.lr,
        per_device_train_batch_size=cfg.batch_size,
        per_device_eval_batch_size=cfg.batch_size,
        num_train_epochs=cfg.epochs,
        evaluation_strategy="epoch",
        save_strategy="epoch",
        load_best_model_at_end=True,
        metric_for_best_model="f1",
        fp16=cfg.fp16 and torch.cuda.is_available(),
        logging_steps=50,
        report_to=["none"]
    )

    trainer = Trainer(
        model=model,
        args=args,
        train_dataset=ds_tok["train"],
        eval_dataset=ds_tok["validation"],
        tokenizer=tok,
        data_collator=collator,
        compute_metrics=compute_metrics
    )
    trainer.train()
    eval_res = trainer.evaluate(ds_tok["test"])
    with open(os.path.join(cfg.output_dir, "test_metrics.json"), "w") as f:
        json.dump(eval_res, f, indent=2)

    trainer.save_model(cfg.output_dir)
    tok.save_pretrained(cfg.output_dir)
    print("Saved model to", cfg.output_dir)

if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--model_name", default="xlm-roberta-base")
    ap.add_argument("--train_files", nargs="+", required=True)
    ap.add_argument("--output_dir", default="artifacts/xlmr")
    ap.add_argument("--epochs", type=int, default=3)
    ap.add_argument("--batch_size", type=int, default=16)
    ap.add_argument("--lr", type=float, default=3e-5)
    ap.add_argument("--no_fp16", action="store_true")
    args = ap.parse_args()
    cfg = Config(
        model_name=args.model_name,
        train_files=args.train_files,
        output_dir=args.output_dir,
        epochs=args.epochs,
        batch_size=args.batch_size,
        lr=args.lr,
        fp16=not args.no_fp16
    )
    main(cfg)