# AquaFarm

New portfolio implementation inspired by the agriculture hackathon project. Run `pip install -r requirements.txt` and `python -m streamlit run app.py`. It includes a soil-moisture comparison, an irrigation water-balance calculator, a yield scenario and a leaf-photo workflow. Field and yield estimates are based on explicit input assumptions. No field trial, trained yield model or original hackathon assets are included.

For optional image screening, install `requirements-image-model.txt`. Set `CROP_MODEL` to a trusted local TorchScript classifier and `CROP_LABELS` to a UTF-8 JSON array of labels in the model's output order. The model must accept a batch of RGB float images of shape `(1, 3, 224, 224)` scaled to 0–1 and return logits of shape `(1, class_count)`. Use a checkpoint trained with this preprocessing contract. No classifier checkpoint is distributed here.

Run `python -m unittest -v` to check the irrigation and harvest calculations.
