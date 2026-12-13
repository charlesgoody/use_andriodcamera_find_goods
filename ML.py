import os


def AutoMlFunc(file_path):

    # Credentials are read by the Google client from the
    # GOOGLE_APPLICATION_CREDENTIALS environment variable. Set it (and
    # AUTOML_PROJECT_ID) outside the code; never commit the key file or path.
    project_id = os.environ.get("AUTOML_PROJECT_ID", "")
    if not project_id:
        raise RuntimeError("Set the AUTOML_PROJECT_ID environment variable.")
    compute_region = 'us-central1'
    model_id = 'ICN1060821442219325010'
    score_threshold = '0'
    
    from google.cloud import automl_v1beta1 as automl
    
    automl_client = automl.AutoMlClient()
    
    # Get the full path of the model.
    model_full_id = automl_client.model_path(project_id, compute_region, model_id)
    
    # Create client for prediction service.
    prediction_client = automl.PredictionServiceClient()
    
    # Read the image and assign to payload.
    with open(file_path, "rb") as image_file:
        content = image_file.read()
    payload = {"image": {"image_bytes": content}}
    
    # params is additional domain-specific parameters.
    # score_threshold is used to filter the result
    # Initialize params
    params = {}
    if score_threshold:
        params = {"score_threshold": score_threshold}
    
    response = prediction_client.predict(model_full_id, payload, params)
#    print("Prediction results:")
#    for result in response.payload:
#        print("Predicted class name: {}".format(result.display_name))
#        print("Predicted class score: {}".format(result.classification.score))
    
    return response.payload
    
