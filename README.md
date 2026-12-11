# AI-Powered Multilingual Content Moderation System

An AI-powered multilingual content moderation system designed to detect toxic, abusive, and hateful comments in online communities and live-streaming environments.

The project combines Natural Language Processing (NLP), transformer-based deep learning, language identification, configurable moderation policies, and automated moderation actions to help create safer online communities.

## Overview

Online platforms receive comments in multiple languages, making content moderation challenging. This project explores an automated approach to identifying harmful comments across English and South Indian languages.

The system uses an XLM-RoBERTa-based text classification pipeline, language identification, preprocessing, and policy-based moderation to support multilingual content analysis.

It also includes components for YouTube Live moderation workflows, user-based moderation policies, and moderation action handling.

## Key Features

- **Multilingual Toxicity Detection:** Supports a multilingual text classification workflow for identifying toxic content.
- **Transformer-Based Classification:** Uses XLM-RoBERTa for multilingual toxicity classification.
- **Text Preprocessing:** Includes Unicode normalization, emoji handling, punctuation processing, and language identification.
- **Language Support:** Includes English, Tamil, Telugu, Malayalam, and Kannada in the synthetic data augmentation workflow.
- **Automated Moderation:** Supports configurable moderation actions such as warnings, timeouts, and bans.
- **User-Based Policies:** Supports different moderation thresholds for friends and unknown users.
- **YouTube Integration:** Includes a YouTube API client for live-chat moderation workflows.
- **Inference API:** Provides a FastAPI service for model-based predictions.
- **Moderation Reliability:** Includes action-dispatching logic, idempotency handling, and audit-related components.

## System Architecture

```mermaid
flowchart TD
    A[Incoming Comment] --> B[Text Preprocessing]
    B --> C[Language Identification]
    C --> D[XLM-RoBERTa Classification]
    D --> E[Prediction]
    E --> F[Moderation Policy Engine]
    F --> G{Moderation Decision}
    G -->|Allowed| H[Continue]
    G -->|Warning| I[Send Warning]
    G -->|Timeout| J[Apply Timeout]
    G -->|Ban| K[Apply Ban]
    I --> L[Audit and Action Handling]
    J --> L
    K --> L
```

*This diagram illustrates the intended moderation workflow represented by the project's components.*

## Technology Stack

| Category | Technologies |
|---|---|
| Programming Language | Python |
| NLP | Hugging Face Transformers |
| Deep Learning | XLM-RoBERTa, PyTorch |
| Dataset Processing | Hugging Face Datasets |
| Language Identification | langid |
| API Development | FastAPI |
| Model Evaluation | Accuracy, Precision, Recall, F1-score |
| Moderation Integration | YouTube Data API |
| Supporting Components | Redis, PostgreSQL |

## Model Training

The project includes a model-training pipeline based on XLM-RoBERTa.

### Training Workflow

1. Prepare multilingual text data with toxicity labels.
2. Preprocess the input text.
3. Convert text into model-compatible token representations.
4. Split the dataset into training, validation, and testing sets.
5. Fine-tune the XLM-RoBERTa model.
6. Evaluate the model using classification metrics.
7. Save the trained model for inference.

### Evaluation Metrics

The training workflow includes:

- Accuracy
- Precision
- Recall
- F1-score

Actual evaluation results should be reported separately for each language once validated on the test dataset.

## Supported Languages

The synthetic data augmentation component includes examples for:

- English
- Tamil
- Telugu
- Malayalam
- Kannada

Language coverage and model performance should be validated independently. Synthetic examples are used for data augmentation and should not be treated as a substitute for representative real-world evaluation data.

## Project Structure

```text
ai-content-moderation-system/
│
├── tools/
│   └── nlp/
│       ├── preprocess.py
│       ├── swear_scraper.py
│       └── tools/
│           ├── augment_synthetic.py
│           └── training/
│               ├── train_toxicity.py
│               └── services/
│                   └── inference_server.py
│
├── configs/
│   └── policy.yaml
│
├── friend_service.py
├── action_dispatcher.py
├── youtube_client.py
├── package.json
├── package-lock.json
├── .gitignore
└── README.md
```

## Running the Project

### 1. Clone the Repository

```bash
git clone https://github.com/pavitraa0625/ai-content-moderation-system.git
cd ai-content-moderation-system
```

### 2. Create a Python Virtual Environment

```bash
python -m venv venv
```

Activate it:

**Windows**
```bash
venv\Scripts\activate
```

**Linux/macOS**
```bash
source venv/bin/activate
```

### 3. Install Dependencies

The repository currently does not include a root-level `requirements.txt`. Install the Python dependencies required by the individual components before running them.

The training pipeline uses packages including:

```bash
pip install torch transformers datasets scikit-learn
```

The preprocessing and inference components have additional dependencies. Install those according to their imports and configuration.

### 4. Train the Model

The training script is located at:

```text
tools/nlp/tools/training/train_toxicity.py
```

Run it from the repository root:

```bash
python tools/nlp/tools/training/train_toxicity.py
```

Ensure the expected training dataset and model configuration are available before execution.

### 5. Run the Inference API

The FastAPI inference service is located at:

```text
tools/nlp/tools/training/services/inference_server.py
```

Run it using Uvicorn after installing its dependencies:

```bash
uvicorn tools.nlp.tools.training.services.inference_server:app --reload
```

The service provides prediction and health-check endpoints.

### 6. Configure YouTube Integration

The YouTube moderation client requires OAuth configuration.

Set the required environment variables, including the YouTube OAuth refresh token and client credentials, before using live moderation functionality.

Never commit actual API credentials or tokens to GitHub.

## Moderation Policy

The project includes a configurable policy file:

```text
configs/policy.yaml
```

It defines moderation-related settings such as:

- Different thresholds for friends and unknown users
- Warning, timeout, and ban actions
- Timeout duration
- Rule-based overrides
- Idempotency configuration

These settings allow moderation decisions to be adjusted through configuration rather than relying entirely on model predictions.

## Future Enhancements

- Improve toxicity detection for code-mixed and regional-language comments.
- Evaluate model performance independently for each supported language.
- Expand and improve real-world multilingual training datasets.
- Add explainable AI methods for more meaningful prediction explanations.
- Improve confidence calibration and class-imbalance handling.
- Add comprehensive unit and integration tests.
- Strengthen API authentication, input validation, and error handling.
- Improve moderation analytics and reporting.
- Add a reproducible dependency and deployment configuration.

## Security and Responsible Moderation

- Store API credentials and OAuth tokens securely.
- Avoid exposing sensitive information in source files.
- Validate incoming text and API requests.
- Maintain moderation audit records.
- Provide appropriate safeguards against incorrect automated moderation decisions.
- Use human review for uncertain or high-impact moderation decisions.

## Project Information

**Project:** AI-Powered Multilingual Content Moderation System

**Domain:** Artificial Intelligence, Machine Learning, Natural Language Processing

**Repository:** [AI Content Moderation System](https://github.com/pavitraa0625/ai-content-moderation-system)

**Author:** Pavitra Kumari

B.Tech Computer Science and Engineering  
Amrita Vishwa Vidyapeetham

---

*This project is intended for research and development in multilingual automated content moderation. Model predictions should be evaluated carefully before deployment in real-world moderation environments.*
