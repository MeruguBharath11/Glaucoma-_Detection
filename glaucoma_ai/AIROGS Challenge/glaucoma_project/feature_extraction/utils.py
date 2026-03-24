import numpy as np
import cv2

def extract_features(image):
    """
    Input  : preprocessed image (224x224x3)
    Output : feature vector (numpy array)
    """

    if image is None:
        return None

    # Convert to grayscale
    gray = cv2.cvtColor((image * 255).astype("uint8"), cv2.COLOR_RGB2GRAY)

    # Basic statistical features
    mean_intensity = np.mean(gray)
    std_intensity = np.std(gray)

    # Edge information (helps optic disc boundary)
    edges = cv2.Canny(gray, 50, 150)
    edge_density = np.sum(edges > 0) / edges.size

    # Feature vector
    features = np.array([
        mean_intensity,
        std_intensity,
        edge_density
    ], dtype="float32")

    return features
