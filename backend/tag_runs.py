from mlflow.tracking import MlflowClient
import mlflow

mlflow.set_tracking_uri('http://127.0.0.1:5001')
client = MlflowClient()
run_ids = [
    'fee6d2d3b3f14c3d8e8f976d19f33593',
    '8cf93426490b486bb601155c0bb5867b',
    '0b922af61e6444bbab8d151837ef8be5',
    'ee9681fe18cf4e2392a80a8640dd1415',
]
for rid in run_ids:
    try:
        client.set_tag(rid, 'training_run', 'true')
        print('Tagged', rid)
    except Exception as e:
        print('Error tagging', rid, e)
