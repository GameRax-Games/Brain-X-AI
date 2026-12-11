# Instruction training data

Create train.jsonl with one JSON object per line:

{"prompt":"Explain photosynthesis in simple language.","answer":"Photosynthesis is the process by which green plants use light energy to turn water and carbon dioxide into sugars and oxygen."}

Use original examples, public-domain material, or datasets with a licence
that permits model training. Do not use private chats or personal data.

After the base model has been trained from random initialization, run:

    python -m brainx.sft --base-checkpoint checkpoints/brainx-small.pt --data data/instructions/train.jsonl

The script learns only from your prompt/answer pairs and masks the prompt tokens
from the loss. A minimum of 100 examples is only a validation gate, not enough
to create a capable assistant; use a large, diverse, reviewed dataset.