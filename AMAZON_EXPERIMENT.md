# Amazon Product Classification — ACE Experiment

## Overview

This experiment extends the ACE (Agentic Context Engineering) framework to an Amazon product classification task, using the Amazon Product Dataset 2020 from Kaggle. The goal is to validate whether ACE's evolving playbook can improve classification performance on a general e-commerce task, complementing the existing FiNER financial NER experiments.

## Task

Given a product name and short description, classify the product into one of the following six categories:

- Toys & Games
- Home & Kitchen
- Clothing, Shoes & Jewelry
- Sports & Outdoors
- Baby Products
- Arts, Crafts & Sewing

## Dataset

- **Source:** [Amazon Product Dataset 2020](https://www.kaggle.com/datasets/promptcloud/amazon-product-dataset-2020) (PromptCloud)
- **Original size:** 10,002 records
- **Filtered size:** 8,878 records (top 6 categories, ≥10 samples each)
- **Split used:**
  - Train: 100 samples
  - Validation: 50 samples
  - Test: 100 samples

## Setup

### Dependencies

```bash
uv pip install openai tiktoken python-dotenv pandas kagglehub
```

### Environment

Create a `.env` file in the project root:

```
OPENAI_API_KEY=your_deepseek_api_key
OPENAI_BASE_URL=https://api.deepseek.com
```

Note: ACE uses the OpenAI Python client. DeepSeek's API is OpenAI-compatible, so we point `base_url` to DeepSeek and set `api_provider=openai`. The `base_url` in `utils.py` under the `openai` provider branch must be set to `https://api.deepseek.com`.

### Data Preparation

Download the dataset and prepare splits:

```bash
python3 download_amazon.py
python3 prepare_amazon.py
```

This produces `data/amazon/train.jsonl`, `val.jsonl`, and `test.jsonl`, along with `categories.json`.

## Running Experiments

### Baseline (eval_only)

```bash
python3 -m eval.amazon.run \
  --mode eval_only \
  --task_name amazon \
  --api_provider openai \
  --generator_model deepseek-chat \
  --reflector_model deepseek-chat \
  --curator_model deepseek-chat \
  --save_path results/amazon_baseline
```

### Offline Training

```bash
python3 -m eval.amazon.run \
  --mode offline \
  --task_name amazon \
  --api_provider openai \
  --generator_model deepseek-chat \
  --reflector_model deepseek-chat \
  --curator_model deepseek-chat \
  --save_path results/amazon_offline
```

### Online Training

```bash
python3 -m eval.amazon.run \
  --mode online \
  --task_name amazon \
  --api_provider openai \
  --generator_model deepseek-chat \
  --reflector_model deepseek-chat \
  --curator_model deepseek-chat \
  --save_path results/amazon_online
```

## Results

| Mode | Initial Accuracy | Final Accuracy | Absolute Improvement |
|------|-----------------|----------------|----------------------|
| eval_only (baseline) | — | 0.730 | — |
| offline | 0.740 | 0.800 | +6.0 pp |
| online | 0.700 | 0.740 | +4.0 pp |

## Interpretation

- The eval_only baseline of 73.0% reflects DeepSeek's strong prior knowledge of general product categories, which is expected for a general-domain task.
- Offline ACE achieves the largest improvement (+6.0 percentage points), reaching 80.0% accuracy. The Generator–Reflector–Curator loop successfully distills classification heuristics into the playbook before evaluation.
- Online ACE improves by +4.0 percentage points, reaching 74.0% accuracy. The smaller gain compared to offline is consistent with the FiNER findings: online mode adapts in real time but is susceptible to early errors propagating through the playbook.
- Both modes outperform the no-ACE baseline, confirming that ACE's context evolution generalizes beyond specialized financial tasks to general e-commerce classification.

## Comparison with FiNER

| Task | Domain | Baseline | Offline Final | Online Final |
|------|--------|----------|---------------|--------------|
| FiNER | Financial NER (specialized) | 0.482 | 0.560 | 0.533 |
| Amazon | Product classification (general) | 0.730 | 0.800 | 0.740 |

The Amazon task starts with a much higher baseline, suggesting that ACE provides more absolute headroom when the task is harder and the model has less prior knowledge. Nevertheless, ACE delivers consistent improvements in both settings.

## File Structure

```
eval/amazon/
├── __init__.py
├── run.py                  # Main entry point
├── data_processor.py       # Data loading, prompt formatting, evaluation
└── data/
    └── sample_config.json  # Data path configuration

data/amazon/
├── train.jsonl
├── val.jsonl
├── test.jsonl
└── categories.json

results/
├── amazon_baseline/
├── amazon_offline/
└── amazon_online/
```
