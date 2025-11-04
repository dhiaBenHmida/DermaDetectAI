# SkinAI Backend API

This is the backend API for the SkinAI application, which analyzes skin conditions and provides personalized recommendations.

## Database Setup

The application uses PostgreSQL for data storage. Follow these steps to set up the database:

1. Make sure you have access to a PostgreSQL database. We're using DigitalOcean Managed Database.

2. Update the `.env` file with your database credentials:
   ```
   DB_USER=your_username
   DB_PASSWORD=your_password
   DB_HOST=your_host
   DB_PORT=your_port
   DB_NAME=skin_analysis_ai
   ```

3. Create the database:
   ```bash
   python init_db.py
   ```

4. The application will automatically create tables when it starts up.

## Running the API

1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

2. Start the API server:
   ```bash
   uvicorn main:app --host 0.0.0.0 --port 8000 --reload
   ```

3. Access the API documentation at http://localhost:8000/docs

## API Endpoints

- `GET /api/health`: Health check endpoint
- `POST /api/analyze`: Analyze skin image
- `GET /api/analysis-history`: Retrieve past analysis results
- `POST /api/upload-image`: Upload an image for analysis
- `GET /api/conditions`: Get list of possible skin conditions
- `GET /api/products`: Get list of recommended products

## Environment Variables

- `DB_USER`: Database username
- `DB_PASSWORD`: Database password
- `DB_HOST`: Database host
- `DB_PORT`: Database port
- `DB_NAME`: Database name
- `API_HOST`: API host (default: 0.0.0.0)
- `API_PORT`: API port (default: 8000)
- `DEBUG`: Debug mode (default: False)
- `SECRET_KEY`: Secret key for security
