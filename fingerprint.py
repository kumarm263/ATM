import cv2
import numpy as np


def extract_features(image_path):
    image = cv2.imread(image_path)

    if image is None:
        return None

    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    resized = cv2.resize(gray, (128, 128))

    return resized.flatten()



def match_fingerprints(saved_path, login_path):
    saved_features = extract_features(saved_path)
    login_features = extract_features(login_path)

    if saved_features is None or login_features is None:
        return False

    difference = np.linalg.norm(saved_features - login_features)

    if difference < 3000:
        return True

    return False