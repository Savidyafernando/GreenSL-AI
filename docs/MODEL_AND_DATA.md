# Local model and data policy

## Deployed model

Only DistilBERT V1 is loaded by the application. Its default runtime folder is backend/green_assessment/models/uda_distilbert. V2 weights were not copied and are not loaded. The V1 model.safetensors file is 267,964,844 bytes (about 256 MiB), above GitHub's ordinary 100 MiB per-file limit.

The local weights were copied so the separated application can be tested without either original repository. They are excluded from Git along with the runtime tokenizer/config folder. The separate research/model_config folder is also excluded pending publication/licensing approval. The label mapping, config and tokenizer are not included in the initial commit.

A new user must obtain an authorized copy of the complete fine-tuned V1 model bundle, including the matching config, tokenizer files, label mapping and model.safetensors, and place it in the documented runtime model folder (or set GREENSL_MODEL_DIR). The unfine-tuned base model alone is not a substitute for this trained classifier. No authorized public bundle URL has been established. Training CSVs are not required for ordinary inference, but an authorized original test CSV is needed for the optional accuracy evaluator.

If publication is approved later, options include an appropriately licensed Hugging Face model repository, an authorized release/download process with a checksum, or Git LFS. None has been configured or uploaded. Git LFS is not a substitute for permission and has storage/bandwidth limits. No public model download URL is claimed.

The application uses local_files_only=True. It reports a missing-model error instead of downloading a new model or treating a dummy OTHER prediction as a real inference result. The health route reports whether weights are present, not proof that neural inference has completed; a real analysis request tests loading/inference.

## Research datasets

Original CSVs and text-containing predictions have been preserved only under the ignored research/private folder. They are not copied into the runtime annotation database and are not public sample data. No original uploaded client/project files or databases were transferred.

Private V1 CSVs: uda_train.csv, uda_validation.csv, uda_test.csv and uda_balanced_dataset.csv. Private V2 CSVs are candidate/experiment files, not the deployed model's training data. Saved metrics and matrices under research/results are archival evidence and should be cited with their original test subsets.

The dataset contains substantial synthetic/guideline-derived language and provisional rule-assisted public labels. The V1 public holdout accuracy was only 30.65%; its full-test accuracy does not establish strong real-document generalization. Controlled functionality examples must not be reported as unseen-model accuracy.

## Portable evaluation

From the project root, set PYTHONPATH=backend, then run python -m green_assessment.evaluate_accuracy. It reads research/private/datasets/uda_test.csv by default or GREENSL_TEST_CSV if set. The evaluator calculates only accuracy; it does not train or regenerate data.

Optional research commands require the same backend import path. Training scripts write to research/models and research/ml_outputs, not to deployed weights. Do not execute training as part of installation or the demo. Preparation scripts need separately authorized source material and a populated local research annotation database.
