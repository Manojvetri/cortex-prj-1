import json
import os
from pathlib import Path

import streamlit as st
from PIL import Image, ImageOps, UnidentifiedImageError

from advice import estimate

Image.MAX_IMAGE_PIXELS = 12_000_000
st.set_page_config(page_title="AquaFarm", page_icon="🌱")
st.title("AquaFarm")
st.caption("Field planning prototype")

field, images = st.tabs(["Field planning", "Crop image screening"])
with field:
    st.subheader("Soil moisture and irrigation")
    area = st.number_input("Field area (m²)", min_value=1.0, value=1000.0)
    moisture = st.slider("Current volumetric soil moisture (%)", 0, 100, 20)
    target = st.slider("Target volumetric soil moisture (%)", 0, 100, 25)
    depth = st.number_input("Estimated root-zone depth (mm)", min_value=1.0, value=300.0)
    rain = st.number_input("Expected effective rainfall (mm)", min_value=0.0, value=2.0)
    st.subheader("Yield scenario")
    potential = st.number_input("Reference harvest (kg/ha)", min_value=0.0, value=4000.0)
    retained = st.slider("Expected harvest retained (%)", 0, 100, 85)
    result = estimate(area, moisture, target, depth, rain, potential, retained / 100)
    st.write(f"Soil moisture: {result.soil_status}")
    st.metric("Estimated water deficit", f"{result.water_mm:.1f} mm")
    st.metric("Estimated irrigation volume", f"{result.water_mm * area:,.0f} L")
    st.metric("Scenario harvest", f"{result.yield_kg:,.0f} kg")
    st.caption("The water estimate assumes uniform soil moisture and effective rainfall. The harvest figure uses your planning assumptions.")

with images:
    st.subheader("Screen a leaf photo")
    photo = st.file_uploader("Leaf photo (JPEG or PNG)", type=["jpg", "jpeg", "png"])
    model_file = os.environ.get("CROP_MODEL")
    labels_file = os.environ.get("CROP_LABELS")
    if not model_file or not labels_file:
        st.info("Set CROP_MODEL and CROP_LABELS to enable disease classification with a locally supplied model.")
    if photo is not None:
        try:
            if photo.size > 8 * 1024 * 1024:
                raise ValueError("Choose an image under 8 MB.")
            with Image.open(photo) as source:
                if source.width * source.height > Image.MAX_IMAGE_PIXELS:
                    raise ValueError("Choose an image under 12 megapixels.")
                image = ImageOps.exif_transpose(source).convert("RGB")
            st.image(image, caption="Leaf photo", width=320)
        except (ValueError, OSError, UnidentifiedImageError, Image.DecompressionBombError):
            st.error("Use a readable JPEG or PNG smaller than 8 MB and 12 megapixels.")
            st.stop()
        if model_file and labels_file and st.button("Run screening"):
            try:
                import torch

                labels = json.loads(Path(labels_file).read_text(encoding="utf-8"))
                if not isinstance(labels, list) or not labels or not all(isinstance(x, str) for x in labels):
                    raise ValueError("Expected a nonempty list of labels")
                model = torch.jit.load(model_file, map_location="cpu").eval()
                pixels = bytearray(ImageOps.fit(image, (224, 224)).tobytes())
                vector = torch.frombuffer(pixels, dtype=torch.uint8).reshape(224, 224, 3)
                vector = vector.permute(2, 0, 1).unsqueeze(0).float() / 255
                with torch.inference_mode():
                    logits = model(vector)
                    if logits.shape != (1, len(labels)) or not torch.isfinite(logits).all():
                        raise ValueError("Unexpected classifier output")
                    probability, index = logits.softmax(dim=1).max(dim=1)
                st.write(f"{labels[index.item()]} ({probability.item():.1%} model score)")
                st.caption("Confirm suspected disease with a qualified local source.")
            except (ImportError, OSError, RuntimeError, TypeError, ValueError):
                st.error("The classifier could not run. Check the model, labels, and optional dependencies.")
