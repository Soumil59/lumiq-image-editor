Lumiq – Image Enhancement Web App

Lumiq is a lightweight image editing web application built using Python (Flask) and HTML/CSS/JavaScript. It allows users to apply intelligent presets and custom enhancements including brightness, contrast, saturation, shadow lifting, clarity, and sharpness adjustments.

🚀 Features

Preset-based enhancement (Natural, Vivid, Film, Crisp, Dark)

Custom shadow lifting using luminance masking

Midtone clarity enhancement using Gaussian blur differential

Sky detection and highlight control in Dark preset

Real-time image rendering using Base64 encoding

Lightweight Flask backend

🛠 Tech Stack

Backend:

Python

Flask

Pillow

NumPy

Frontend:

HTML

CSS

JavaScript (embedded inside index.html)

🧠 Technical Highlights

Built a custom image processing pipeline with ordered transformations

Implemented luminance-based masking for shadow enhancement

Designed preset override system with dynamic slider adjustments

Used NumPy array manipulation for pixel-level image processing

📸 Screenshots
🖥️ User Interface

🎨 Preset Comparison
Original	Film Preset	Vivid Preset
▶️ Run Locally

Clone the repository

Install dependencies:

pip install -r requirements.txt

Run:

python app.py

Open browser at:

http://localhost:5050