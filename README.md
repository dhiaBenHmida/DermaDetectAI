# DermaDetectAI - AI-Powered Skin Condition Analysis

A sophisticated, multi-stage AI diagnostic tool for skin condition analysis. The application leverages a Vision Transformer (ViT) for feature extraction and a custom-trained MLP classifier to provide accurate predictions. The backend is built with Python and FastAPI, featuring a real-time MedGemma-based conversational AI for interactive diagnosis.

## Features

- **Multi-Stage AI Pipeline**: Vision Transformer (ViT) + MLP Classifier
- **Conversational AI Diagnosis**: MedGemma-powered interactive analysis
- **Role-Based Access Control**: Admin, Doctor, and Super Admin roles
- **Comprehensive Dashboards**: Patient & session management
- **Real-time Analysis**: Fast, GPU-accelerated inference
- **PWA Support**: Installable progressive web application

## Tech Stack

### Frontend
- React 18 with TypeScript
- Material-UI (MUI) for components
- Three.js for 3D visualizations
- PWA with service workers

### Backend
- Python 3.9+
- FastAPI for REST API
- PostgreSQL database
- PyTorch & TensorFlow for ML models
- Hugging Face Transformers (MedGemma)
- Docker for containerization

## Setup Instructions

### Prerequisites
- Node.js 16+ and npm
- Python 3.9+
- PostgreSQL database
- (Optional) CUDA-capable GPU for faster inference

### Backend Setup

1. Navigate to the backend directory:
\\\ash
cd backend
\\\

2. Create a virtual environment:
\\\ash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
\\\

3. Install dependencies:
\\\ash
pip install -r requirements.txt
\\\

4. Create a \.env\ file based on \.env.example\:
\\\ash
cp .env.example .env
\\\

5. Update the \.env\ file with your credentials:
   - Database connection details
   - Hugging Face API token
   - Other configuration values

6. Initialize the database:
\\\ash
python init_db.py
\\\

7. Run the backend server:
\\\ash
python main.py
\\\

The API will be available at \http://localhost:8000\.

### Frontend Setup

1. Navigate to the frontend directory:
\\\ash
cd frontend
\\\

2. Install dependencies:
\\\ash
npm install
\\\

3. Create a \.env\ file based on \.env.example\:
\\\ash
cp .env.example .env
\\\

4. Update the \.env\ file with your API URL.

5. Start the development server:
\\\ash
npm start
\\\

The application will be available at \http://localhost:3000\.

## AI Training Pipeline

The AI training code has been separated into a dedicated repository for better organization and to manage large model files with Git LFS.

Repository: **DermaDetectAI-Training**

This includes:
- Vision Transformer (ViT) training scripts
- MLP classifier training
- Transformer-based end-to-end models
- Data preprocessing pipelines
- Model evaluation and analysis tools

## Assets Requiring Replacement

The following files in \rontend/assets/\ contain client-specific content and should be replaced with your own branding:

- \Capture d'écran 2025-07-24 142137.png\
- \MacBook Air - 1.pdf\
- \New Image bitmap.bmp\
- \WhatsApp Image 2025-07-20 à 20.58.50_e2a7c9ea.jpg\

The \eact.svg\ file can remain as it's a generic React logo.

## Docker Deployment

A \docker-compose.yml\ file is included for easy deployment:

\\\ash
docker-compose up -d
\\\

## License

This project is for portfolio demonstration purposes.

## Contact

For questions or collaboration opportunities, please reach out via the portfolio website.
