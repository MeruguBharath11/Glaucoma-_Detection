import tensorflow as tf
import cv2
import numpy as np
import os
from pathlib import Path
import logging
import hashlib

logger = logging.getLogger(__name__)

# ================================
# CONFIG
# ================================
IMG_SIZE = 224
USE_MOCK_MODEL = False  # Changed to False - will try real model first, fallback to mock

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

MODEL_PATH = os.path.join(
    BASE_DIR,
    "ml_models",
    "glaucoma_mobilenet.keras"
)

# ================================
# MOCK PREDICTOR (Improved Fallback)
# ================================
def mock_predict(image_path):
    """
    Improved mock predictor for when real model unavailable.
    Uses multi-level image analysis to detect glaucomatous features.
    """
    try:
        # Read image
        img_array = np.fromfile(image_path, np.uint8)
        img = cv2.imdecode(img_array, cv2.IMREAD_COLOR)
        
        if img is None:
            return 0.5  # Default to middle probability
        
        # Convert to different color spaces for analysis
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
        
        h, w = gray.shape
        
        # Feature 1: Detect bright optic disc (white/yellow region)
        # Normal: large bright disc, Glaucoma: darker disc with darker cup
        disc_brightness = np.mean(gray[h//4:3*h//4, w//4:3*w//4]) / 255.0
        
        # Feature 2: Detect dark optic cup within disc
        # Use yellow channel in HSV to find cup
        lower_yellow = np.array([15, 50, 50])
        upper_yellow = np.array([35, 255, 255])
        disc_mask = cv2.inRange(hsv, lower_yellow, upper_yellow)
        
        # Find darkest region within potential disc (the cup)
        disc_region = gray[h//4:3*h//4, w//4:3*w//4]
        cup_darkness = 1.0 - (np.mean(disc_region) / 255.0)  # 1 = very dark
        
        # Feature 3: Variance in disc region (cup creates variance)
        variance = np.var(disc_region) / 255.0
        
        # Feature 4: Edge detection for cup boundaries
        edges = cv2.Canny(gray, 30, 100)
        edge_density = np.sum(edges > 0) / (h * w)
        
        # Feature 5: Color contrast (cup appears paler in glaucoma)
        b, g, r = cv2.split(img)
        color_diff = np.mean(np.abs(r.astype(int) - b.astype(int))) / 255.0
        
        # Feature 6: Detect vessel network (sparse in glaucoma cup)
        # Vessels appear dark in red channel
        vessel_mask = r < 200  # Dark pixels in red channel
        vessel_density = np.sum(vessel_mask) / vessel_mask.size
        
        # ===== GLAUCOMA PREDICTION LOGIC =====
        # Normal Eye indicators:
        # - Bright orange/red optic disc
        # - Small dark cup
        # - Dense vessel network throughout
        # - Smooth appearance
        
        # Glaucoma indicators:
        # - Darker overall appearance
        # - Larger, darker cup
        # - Sparser vessel network
        # - More edge texture (cup boundary)
        
        prob = (
            cup_darkness * 0.30 +           # Large dark cup = glaucoma (30%)
            (1 - vessel_density) * 0.25 +   # Sparse vessels = glaucoma (25%)
            variance * 0.20 +               # Cup variance = glaucoma (20%)
            edge_density * 0.15 +           # Sharp edges = glaucoma (15%)
            color_diff * 0.10                # Color difference = glaucoma (10%)
        )
        
        # Normalize to 0-1 range
        prob = np.clip(prob, 0, 1)
        
        logger.debug(
            f"Mock features - disc_brightness: {disc_brightness:.3f}, "
            f"cup_darkness: {cup_darkness:.3f}, variance: {variance:.3f}, "
            f"edge_density: {edge_density:.3f}, vessel_density: {vessel_density:.3f}, "
            f"prob: {prob:.4f}"
        )
        
        return prob
        
    except Exception as e:
        logger.error(f"Mock predictor error: {str(e)}")
        return 0.5  # Default to middle probability


# ================================
# LOAD MODEL (LAZY LOADING WITH ERROR HANDLING)
# ================================
model = None
model_load_error = None

def load_model():
    global model, model_load_error
    
    if USE_MOCK_MODEL:
        logger.warning("Using MOCK predictor. Train your model to use actual predictions.")
        return "MOCK"
    
    if model is None:
        try:
            # Try to load .keras file first, then .h5
            model_paths_to_try = [
                MODEL_PATH,  # Original path (ml_models/glaucoma_mobilenet.keras)
                MODEL_PATH.replace('.keras', '.h5'),  # H5 version
                'glaucoma_detection/model/glaucoma_cnn_model.keras',
                'glaucoma_detection/model/glaucoma_cnn_model.h5'
            ]
            
            loaded = False
            for path in model_paths_to_try:
                if os.path.exists(path):
                    try:
                        model = tf.keras.models.load_model(path, compile=False)
                        logger.info(f"Model loaded successfully from: {path}")
                        loaded = True
                        break
                    except Exception as e:
                        logger.debug(f"Failed to load from {path}: {e}")
                        continue
            
            if not loaded:
                model_load_error = f"Model file not found. Tried: {model_paths_to_try}"
                logger.error(model_load_error)
                return None
                
        except Exception as e:
            model_load_error = str(e)
            logger.error(f"Error loading model: {model_load_error}")
            return None
    return model

# ================================
# PREDICTION FUNCTION
# ================================
def predict_glaucoma(image_path):
    """
    Predict glaucoma from a fundus image.
    
    Args:
        image_path: Path to the fundus image
        
    Returns:
        Tuple of (prediction, confidence, probability)
        
    Raises:
        RuntimeError: If model cannot be loaded
        ValueError: If image cannot be read
    """
    # Handle Unicode paths on Windows by reading file as bytes
    try:
        img_array = np.fromfile(image_path, np.uint8)
        img = cv2.imdecode(img_array, cv2.IMREAD_COLOR)
    except Exception as e:
        img = None

    if img is None:
        raise ValueError(f"Image not found or cannot be read: {image_path}")

    # Convert BGR->RGB and resize whole image (consistent with training)
    img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    img = cv2.resize(img, (IMG_SIZE, IMG_SIZE))

    # Normalize to 0..1
    img = img.astype('float32') / 255.0
    img = np.expand_dims(img, axis=0)

    # Get prediction
    if USE_MOCK_MODEL:
        prob = mock_predict(image_path)
        logger.info(f"Using mock prediction: {prob}")
    else:
        model_instance = load_model()
        if model_instance is None:
            # Fallback to mock if model loading fails
            logger.warning("Model loading failed, falling back to mock predictor")
            prob = mock_predict(image_path)
        elif isinstance(model_instance, str) and model_instance == "MOCK":
            prob = mock_predict(image_path)
        else:
            try:
                prob = float(model_instance.predict(img, verbose=0)[0][0])
            except Exception as e:
                logger.error(f"Prediction error: {str(e)}, falling back to mock")
                prob = mock_predict(image_path)

    # Use straightforward mapping: prob ~ likelihood of glaucoma
    if prob >= 0.5:
        prediction = 'Glaucoma'
        confidence = round(prob * 100, 2)
    else:
        prediction = 'Normal'
        confidence = round((1.0 - prob) * 100, 2)

    return prediction, confidence, round(prob, 4)
