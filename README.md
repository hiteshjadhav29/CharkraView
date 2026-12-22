# Chakraview 🌪️
### AI-Powered Cyclone Tracking and Prediction System Using Satellite Data

![Python](https://img.shields.io/badge/Python-3.10+-blue)
![Django](https://img.shields.io/badge/Backend-Django-green)
![AI%2FML](https://img.shields.io/badge/AI%2FML-TensorFlow-orange)
![Status](https://img.shields.io/badge/Status-In%20Development-yellow)
![Project](https://img.shields.io/badge/Project-Final%20Year%20Capstone-purple)

## 1. Introduction

Chakraview is an AI-powered cyclone monitoring, tracking, and prediction platform that uses satellite imagery, historical meteorological data, and Machine Learning techniques to identify and analyze tropical cyclones.

The system processes satellite images to identify cyclone formations, classify their characteristics, estimate their intensity, and predict their possible movement.

It provides an interactive web-based dashboard where users can visualize cyclone activity, examine historical cyclone information, monitor current observations, and explore AI-generated predictions.

The primary goal of Chakraview is to make satellite-based cyclone analysis more accessible through intelligent automation and interactive data visualization.

## 2. Problem Statement

Traditional cyclone monitoring and analysis involve processing large volumes of satellite imagery and meteorological information. Identifying cyclone formations, examining their development, and analyzing their movement can require considerable time and specialized expertise.

There is a need for an intelligent software platform that can process multi-source satellite data, identify and classify tropical cyclone patterns, and provide predictions using Artificial Intelligence and Machine Learning.

Chakraview aims to address this requirement by developing an integrated AI/ML-based cyclone monitoring and prediction system.

## 3. Objectives

- Collect and process satellite imagery from available meteorological data sources.
- Identify potential tropical cyclone formations using image-processing and deep-learning techniques.
- Classify cyclone patterns based on visual and meteorological characteristics.
- Estimate cyclone intensity using available satellite and historical observations.
- Predict the possible movement and development of cyclones using historical data and machine learning.
- Display cyclone information through an interactive dashboard.
- Visualize cyclone locations, movement paths, and predicted trajectories on a geographical map.
- Maintain historical cyclone records for comparison and analysis.
- Provide an accessible platform for exploring cyclone-related information.

## 4. Key Features

### 4.1 Satellite Data Acquisition
- Retrieve satellite imagery from supported data sources.
- Import historical satellite images and datasets.
- Store image metadata, timestamps, geographical coordinates, and source information.
- Support manual dataset uploads for model training and testing.

### 4.2 Cyclone Detection
- Analyze satellite images to identify potential cyclone formations.
- Detect cloud structures and cyclone-like patterns.
- Use trained CNN-based deep-learning models for image analysis.
- Display detection results and confidence scores.

### 4.3 Cyclone Classification
- Classify cyclone observations into supported categories.
- Analyze the visual characteristics of detected formations.
- Display classification results with associated confidence scores.

Classification categories will depend on the labels available in the training dataset.

### 4.4 Cyclone Intensity Estimation
- Estimate cyclone intensity using satellite-derived features.
- Analyze cloud patterns and other available meteorological parameters.
- Display estimated intensity and its corresponding category.

### 4.5 Cyclone Tracking
- Display available cyclone positions on an interactive map.
- Show historical movement paths.
- Represent the cyclone's observed movement using geographical coordinates.
- Display available timestamp-based observations.

### 4.6 Cyclone Prediction
- Predict the possible future movement of a cyclone.
- Analyze historical cyclone trajectories.
- Estimate future cyclone positions using time-series or sequence-based ML models.
- Estimate possible intensity changes when sufficient training data is available.
- Display predicted trajectories on the map.

### 4.7 Interactive Dashboard
- Display the latest available cyclone observations.
- Show cyclone classification and intensity information.
- Display historical and predicted movement paths.
- Provide visual summaries and statistical charts.
- Allow users to explore individual cyclone records.

### 4.8 Historical Cyclone Analysis
- Maintain historical cyclone information.
- Search and filter cyclone records.
- Compare historical cyclone trajectories.
- Analyze cyclone frequency and intensity patterns.

### 4.9 User Management
- Secure user registration and authentication.
- User login and logout.
- Role-based access where required.
- Manage user profile information.

## 5. System Architecture

Chakraview follows a modular architecture consisting of five major layers:

1. **Presentation Layer:** Provides the user interface and interactive dashboard.
2. **Backend Layer:** Handles authentication, application logic, APIs, and database communication.
3. **Data Acquisition Layer:** Retrieves and manages satellite imagery and historical cyclone datasets.
4. **AI/ML Processing Layer:** Performs cyclone detection, classification, intensity estimation, and prediction.
5. **Database Layer:** Stores cyclone records, image metadata, user information, and prediction results.

### Processing Workflow

```text
        Satellite Data Sources
                 |
                 v
        Data Acquisition Module
                 |
                 v
       Satellite Image Processing
                 |
                 v
         Preprocessing Module
                 |
                 v
           AI/ML Engine
                 |
        +--------+---------+
        |        |         |
        v        v         v
     Detection Classification Prediction
        |        |         |
        +--------+---------+
                 |
                 v
          Results Processing
                 |
                 v
          Django Backend
                 |
                 v
            Database
                 |
                 v
        Interactive Dashboard
                 |
                 v
       Cyclone Map & Analytics
```

## 6. Technology Stack

| Technology | Purpose |
|---|---|
| Python | Core programming language |
| Django | Backend web framework |
| Django REST Framework | API development |
| HTML5 | Frontend structure |
| CSS3 | Styling |
| JavaScript | Frontend interactions |
| Bootstrap | Responsive interface |
| TensorFlow / Keras | Deep-learning models |
| OpenCV | Satellite image processing |
| NumPy | Numerical operations |
| Pandas | Dataset manipulation |
| Xarray | Multidimensional satellite data |
| Scikit-learn | Machine-learning algorithms |
| Plotly | Interactive charts |
| Leaflet.js | Interactive geographical maps |
| PostgreSQL | Database |
| Git / GitHub | Version control |

## 7. Satellite and Historical Data Sources

Chakraview can use the following data sources, depending on dataset availability and access requirements.

| Data Source | Purpose |
|---|---|
| NASA Earthdata | Satellite observations and imagery |
| NOAA | Meteorological and satellite datasets |
| NOAA IBTrACS | Historical tropical cyclone records |
| EUMETSAT | Meteorological satellite observations |
| IMD | Indian regional cyclone information |

Official resources:

- NASA Earthdata: https://www.earthdata.nasa.gov/
- NOAA: https://www.noaa.gov/
- NOAA IBTrACS: https://www.ncei.noaa.gov/products/international-best-track-archive
- EUMETSAT: https://www.eumetsat.int/
- India Meteorological Department: https://mausam.imd.gov.in/

## 8. AI/ML Implementation

### 8.1 Image Preprocessing

Satellite images may require preprocessing before being passed to the machine-learning model.

Operations include:

- Image resizing.
- Pixel normalization.
- Noise reduction where appropriate.
- Image format conversion.
- Missing-data handling.
- Dataset augmentation.
- Image sequence preparation.

### 8.2 Cyclone Detection and Classification

A Convolutional Neural Network (CNN) can be trained to identify cyclone-related patterns in satellite imagery.

Possible model approaches:

- Custom CNN.
- ResNet.
- EfficientNet.

The model will process satellite images and produce classification results with confidence scores.

### 8.3 Cyclone Movement Prediction

A sequence-based model can be used to predict future cyclone movement.

Possible approaches:

- LSTM (Long Short-Term Memory).
- GRU (Gated Recurrent Unit).
- CNN-LSTM.

Historical cyclone coordinates, timestamps, movement information, and other available meteorological features can be used to train the prediction model.

### 8.4 Intensity Prediction

A regression-based or deep-learning model can estimate cyclone intensity using historical observations and satellite-derived features.

Possible approaches:

- Random Forest Regression.
- XGBoost.
- CNN-based regression.
- LSTM-based sequence prediction.

Actual model selection will depend on the available dataset, prediction target, and experimental performance.

## 9. Expected Output

The system is expected to provide:

- Satellite image visualization.
- Potential cyclone detection results.
- Cyclone classification.
- Estimated cyclone intensity.
- Historical cyclone movement.
- Predicted cyclone trajectory.
- Prediction confidence or uncertainty information.
- Interactive geographical maps.
- Historical cyclone analytics.

## 10. Future Scope

- Integration with additional real-time satellite data providers.
- Improved cyclone detection using advanced deep-learning architectures.
- Integration of multiple meteorological parameters.
- Improved track and intensity prediction.
- Regional cyclone monitoring.
- Historical cyclone comparison and advanced analytics.
- Multisource satellite data fusion.
- Automated data acquisition and scheduled model inference.

## 11. Limitations

- Prediction quality depends on the availability and quality of satellite and historical datasets.
- Satellite imagery may have missing observations or different spatial and temporal resolutions.
- Model performance depends on training data coverage and generalization.
- Predictions may contain uncertainty and should not be considered guaranteed outcomes.
- The system is an academic research and demonstration prototype, not an official meteorological forecasting or emergency-warning service.

## 12. Installation and Setup

### Prerequisites

- Python 3.10 or above.
- Git.
- pip.
- Virtual environment.
- PostgreSQL (optional during initial development).

### Step 1: Clone the repository

```bash
git clone https://github.com/your-username/Chakraview.git

cd Chakraview
```

### Step 2: Create a virtual environment

```bash
python -m venv venv
```

Activate it on Windows:

```bash
venv\Scripts\activate
```

### Step 3: Install dependencies

```bash
pip install -r requirements.txt
```

### Step 4: Configure environment variables

Create a `.env` file in the project root.

```env
SECRET_KEY=your-django-secret-key
DEBUG=True

DB_NAME=chakraview
DB_USER=postgres
DB_PASSWORD=your-password
DB_HOST=localhost
DB_PORT=5432
```

Keep API credentials and secret keys out of GitHub.

### Step 5: Apply database migrations

```bash
python manage.py makemigrations

python manage.py migrate
```

### Step 6: Create an administrator

```bash
python manage.py createsuperuser
```

### Step 7: Run the development server

```bash
python manage.py runserver
```

Open the following address:

```text
http://127.0.0.1:8000/
```

## 13. Project Structure

Refer to the repository's directory structure for the organization of frontend, backend, AI/ML, data processing, and configuration files.

## 14. Contributors

Developed as a Final Year Engineering Capstone Project.

**Project Name:** Chakraview

**Domain:** Artificial Intelligence, Machine Learning, Satellite Image Processing and Meteorological Data Analysis.

## 15. Disclaimer

Chakraview is an academic project developed for educational and research purposes. Its AI-generated detections and predictions are experimental and must not be used as substitutes for official cyclone forecasts, warnings, or emergency instructions issued by authorized meteorological agencies.
