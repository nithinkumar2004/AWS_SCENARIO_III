import os
import boto3
import pandas as pd
import joblib
from flask import Flask, request, jsonify, render_template, redirect, url_for
from sklearn.linear_model import LinearRegression

# --- Configuration ---
app = Flask(__name__)

# *** IMPORTANT: Change this to your bucket name ***
BUCKET_NAME = 'ai-dynamic-pricing-lake-yourname'

# Define S3 paths
S3_RAW_KEY = 'raw-transactions/transactions.csv'
S3_MODEL_KEY = 'models/pricing_model.pkl'

# Define local paths (within the EC2 instance's container/VM)
LOCAL_TEMP_FOLDER = '/tmp'
LOCAL_MODEL_PATH = os.path.join(LOCAL_TEMP_FOLDER, 'pricing_model.pkl')
LOCAL_CSV_PATH = os.path.join(LOCAL_TEMP_FOLDER, 'transactions.csv')

# Initialize S3 client
s3_client = boto3.client('s3')

# Global variable for the loaded model
model = None

# --- Data Pipeline & Model Training ---
def run_data_pipeline_and_train_model():
    """
    1. Downloads the raw CSV from S3.
    2. Processes data (simple feature engineering).
    3. Trains a LinearRegression model.
    4. Saves the model as a .pkl file.
    5. Uploads the trained model back to S3.
    """
    try:
        # 1. Download raw data
        print(f"Downloading data from s3://{BUCKET_NAME}/{S3_RAW_KEY}")
        s3_client.download_file(BUCKET_NAME, S3_RAW_KEY, LOCAL_CSV_PATH)
        
        # 2. Process data
        df = pd.read_csv(LOCAL_CSV_PATH)
        
        # Simple data cleaning/validation
        if 'competitor_price' not in df.columns or 'actual_sale_price' not in df.columns:
            raise ValueError("CSV must contain 'competitor_price' and 'actual_sale_price' columns.")
        
        df = df.dropna(subset=['competitor_price', 'actual_sale_price'])
        
        # 3. Train model
        print("Training model...")
        X = df[['competitor_price']]
        y = df['actual_sale_price']
        
        training_model = LinearRegression()
        training_model.fit(X, y)
        print("Model training complete.")
        
        # 4. Save model locally
        joblib.dump(training_model, LOCAL_MODEL_PATH)
        
        # 5. Upload model to S3
        print(f"Uploading model to s3://{BUCKET_NAME}/{S3_MODEL_KEY}")
        s3_client.upload_file(LOCAL_MODEL_PATH, BUCKET_NAME, S3_MODEL_KEY)
        
        # Load the newly trained model into the global variable
        global model
        model = training_model
        
        return True, "Model trained and uploaded successfully."

    except Exception as e:
        print(f"Error in training pipeline: {e}")
        return False, str(e)

# --- Model Loading ---
def load_model_from_s3():
    """
    Loads the pricing model from S3 into memory.
    If it doesn't exist in S3, it logs an error.
    """
    global model
    try:
        # Download the model from S3 to the local EC2 path
        print(f"Downloading model from s3://{BUCKET_NAME}/{S3_MODEL_KEY}...")
        s3_client.download_file(BUCKET_NAME, S3_MODEL_KEY, LOCAL_MODEL_PATH)
        
        # Load the model from the local path into the 'model' variable
        model = joblib.load(LOCAL_MODEL_PATH)
        print("Model loaded successfully.")
        
    except Exception as e:
        print(f"Warning: Could not load model from S3. {e}")
        print("Please upload data and train the model via the UI.")
        model = None # Ensure model is None if loading fails

# --- Flask API Endpoints ---

@app.route('/')
def index():
    """Serves the main HTML front-end."""
    return render_template('index.html', model_status=model is not None)

@app.route('/upload', methods=['POST'])
def upload_and_train():
    """
    Handles file upload, saves to S3 raw, and triggers the training pipeline.
    """
    if 'file' not in request.files:
        return "No file part", 400
    
    file = request.files['file']
    if file.filename == '':
        return "No selected file", 400
    
    if file and file.filename.endswith('.csv'):
        try:
            # Save the file to S3 (overwriting the old one)
            print(f"Uploading {file.filename} to s3://{BUCKET_NAME}/{S3_RAW_KEY}")
            s3_client.upload_fileobj(file, BUCKET_NAME, S3_RAW_KEY)
            
            # Now, run the training pipeline
            # In production, this should be a background job (e.g., Celery)
            # For this simple app, we run it synchronously.
            success, message = run_data_pipeline_and_train_model()
            
            if not success:
                return f"Training failed: {message}", 500
                
            return redirect(url_for('index'))
            
        except Exception as e:
            return f"An error occurred: {e}", 500
            
    return "Invalid file type. Please upload a .csv", 400

@app.route('/predict', methods=['POST'])
def predict():
    """Receives JSON data and returns a price prediction."""
    if model is None:
        return jsonify({'error': 'Model is not trained. Please upload data first.'}), 500
        
    try:
        data = request.get_json()
        competitor_price = float(data['competitor_price'])
        
        # Create a 2D array for sklearn's predict method
        price_input = [[competitor_price]]
        
        # Get prediction
        suggested_price = model.predict(price_input)[0]
        
        # Add a simple business rule (e.g., price is at least 0.3% > competitor)
        suggested_price = max(suggested_price, competitor_price * 1.003)
        
        # Create the response
        response = {
            'suggested_price': round(suggested_price, 2),
            'reasoning': f"Model predicted a base price based on historicals. Applied business rule to ensure margin over competitor price of ${competitor_price}."
        }
        return jsonify(response)
        
    except Exception as e:
        return jsonify({'error': str(e)}), 400

# --- Main Execution Block ---
if __name__ == '__main__':
    # Try to load an existing model from S3 on startup
    load_model_from_s3()
    
    # Start the Flask web server
    # '0.0.0.0' makes it accessible externally (not just on localhost)
    app.run(host='0.0.0.0', port=5000)